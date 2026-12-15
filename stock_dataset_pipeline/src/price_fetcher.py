import yfinance as yf
import pandas as pd
from datetime import datetime

def get_market_data(ticker: str, target_date_str: str):
    start_fetch = pd.to_datetime(target_date_str) - pd.Timedelta(days=25)
    end_fetch = pd.to_datetime(target_date_str) + pd.Timedelta(days=2)
    
    # yfinance download
    df = yf.download(ticker, start=start_fetch.strftime('%Y-%m-%d'), 
                     end=end_fetch.strftime('%Y-%m-%d'), progress=False)
    
    if df.empty:
        return None
    
    # Xử lý MultiIndex nếu có ở phiên bản yfinance mới
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
        
    df.index = pd.to_datetime(df.index).strftime('%Y-%m-%d')
    
    if target_date_str not in df.index:
        return None
    
    target_idx = df.index.get_loc(target_date_str)
    if target_idx < 5:
        return None
    
    history_slice = df.iloc[target_idx - 5 : target_idx]
    price_sequence_5d = []
    
    for i, (date, row) in enumerate(history_slice.iterrows()):
        close_p = float(row['Close'])
        open_p = float(row['Open'])
        price_sequence_5d.append({
            "step": f"T-{5 - i}",
            "date": str(date),
            "close": round(close_p, 2),
            "direction": "up" if close_p >= open_p else "down"
        })
        
    p_t_minus_1 = float(history_slice.iloc[-1]['Close'])
    p_t = float(df.iloc[target_idx]['Close'])
    return_pct = (p_t - p_t_minus_1) / p_t_minus_1
    label = "rise" if return_pct > 0 else "fall"
    
    date_t_minus_1 = history_slice.index[-1]
    window_start = f"{date_t_minus_1} 16:30:00"
    window_end = f"{target_date_str} 09:00:00"
    
    return {
        "price_sequence_5d": price_sequence_5d,
        "ground_truth": {
            "target_date_close": round(p_t, 2),
            "return_pct": round(return_pct, 4),
            "label": label
        },
        "time_window": {
            "start": window_start,
            "end": window_end
        }
    }