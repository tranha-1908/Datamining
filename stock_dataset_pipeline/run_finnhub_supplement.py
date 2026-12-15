import json
import glob
import os
import time
import pandas as pd
from datetime import datetime
from tqdm import tqdm
from src.price_fetcher import get_market_data
from src.finnhub_scraper import fetch_finnhub_news

def get_existing_pairs():
    existing_files = glob.glob("dataset/*.json")
    existing_pairs = set()
    
    for fpath in existing_files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
                ticker = data.get("metadata", {}).get("ticker")
                target_date = data.get("metadata", {}).get("target_date")
                if ticker and target_date:
                    existing_pairs.add((ticker, target_date))
        except Exception:
            continue
            
    return existing_pairs, len(existing_files)

def run():
    print("=== KHỞI CHẠY TIẾN TRÌNH FINNHUB SUPPLEMENT ===")
    
    if not os.path.exists("configs/universe.json"):
        print("Lỗi: Không tìm thấy file configs/universe.json")
        return

    with open("configs/universe.json", "r", encoding="utf-8") as f:
        universe = json.load(f)
        
    os.makedirs("dataset", exist_ok=True)
    existing_pairs, total_existing = get_existing_pairs()
    print(f"-> Đã phát hiện {total_existing} file cũ trong dataset/. Sẽ giữ nguyên các file này.")
    
    sample_counter = total_existing + 1
    
    # Duyệt 30 ngày giao dịch gần nhất
    end_date = pd.Timestamp.now()
    start_date = end_date - pd.Timedelta(days=45)
    trading_days = pd.bdate_range(start=start_date, end=end_date - pd.Timedelta(days=1))
    trading_days_str = [d.strftime('%Y-%m-%d') for d in trading_days][::-1]
    
    print(f"-> Tổng số ngày giao dịch duyệt: {len(trading_days_str)} ngày")
    new_collected = 0
    
    for sector, tickers in universe.items():
        print(f"\n[Nhóm ngành: {sector}]")
        for ticker in tickers:
            pbar = tqdm(trading_days_str[:30], desc=f"Finnhub - {ticker}")
            for date_str in pbar:
                if (ticker, date_str) in existing_pairs:
                    continue
                    
                market_info = get_market_data(ticker, date_str)
                if not market_info:
                    continue
                    
                window = market_info["time_window"]
                
                # Gọi hàm cào Finnhub
                news_items = fetch_finnhub_news(ticker, window["start"], window["end"])
                time.sleep(1.0) # Tuân thủ giới hạn 60 req/phút của Finnhub
                
                if len(news_items) >= 1:
                    sample_id = f"SAMPLE_CLEAN_{sample_counter:04d}"
                    matched = list(set([e for item in news_items for e in item.get("matched_entities", [])]))
                    sample_data = {
                        "metadata": {
                            "sample_id": sample_id,
                            "ticker": ticker,
                            "target_date": date_str,
                            "sector": sector,
                            "subset": "clean",
                            "source_provider": "finnhub"
                        },
                        "market_data": market_info,
                        "text_data": {
                            "articles_or_posts": news_items,
                            "matched_stocks": matched
                        }
                    }
                    
                    with open(f"dataset/{sample_id}.json", "w", encoding="utf-8") as out:
                        json.dump(sample_data, out, indent=2, ensure_ascii=False)
                        
                    existing_pairs.add((ticker, date_str))
                    sample_counter += 1
                    new_collected += 1
                    pbar.set_postfix({"Đã cào thêm": new_collected})

    print(f"\n=== HOÀN TẤT: Đã thu thập thêm {new_collected} mẫu mới ===")

if __name__ == "__main__":
    run()