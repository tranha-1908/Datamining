import json
import os
import pandas as pd
from tqdm import tqdm
from src.price_fetcher import get_market_data
from src.news_scraper import fetch_mainstream_news
from src.social_scraper import fetch_stocktwits

def main():
    with open("configs/universe.json", "r") as f:
        universe = json.load(f)
        
    os.makedirs("dataset", exist_ok=True)
    # Đọc số thứ tự file tiếp theo để tránh ghi đè các file cũ bạn đã cào
    import glob
    existing_files = glob.glob("dataset/*.json")
    sample_counter = len(existing_files) + 1
    
    # Lấy danh sách các ngày trong 30 ngày gần nhất (trừ cuối tuần)
    end_date = pd.Timestamp.now()
    start_date = end_date - pd.Timedelta(days=35)
    trading_days = pd.bdate_range(start=start_date, end=end_date - pd.Timedelta(days=1))
    trading_days_str = [d.strftime('%Y-%m-%d') for d in trading_days][::-1] # Duyệt từ gần nhất về trước
    
    print("=== BẮT ĐẦU CÀO DỮ LIỆU ===")
    
    for sector, tickers in universe.items():
        print(f"\n-> Đang xử lý nhóm ngành: {sector}")
        for ticker in tickers:
            for date_str in tqdm(trading_days_str[:25], desc=f"Ticker {ticker}"):
                market_info = get_market_data(ticker, date_str)
                if not market_info:
                    continue
                    
                window = market_info["time_window"]
                
                # Cào song song cả tin tức sạch và mạng xã hội
                news_items = fetch_mainstream_news(ticker, window["start"], window["end"])
                social_items = fetch_stocktwits(ticker, window["start"], window["end"])
                
                # Nếu có tin báo chí -> Tạo mẫu Clean
                if len(news_items) >= 1:
                    sample_id = f"SAMPLE_CLEAN_{sample_counter:04d}"
                    matched = list(set([e for item in news_items for e in item["matched_entities"]]))
                    sample_data = {
                        "metadata": {"sample_id": sample_id, "ticker": ticker, "target_date": date_str, "sector": sector, "subset": "clean"},
                        "market_data": market_info,
                        "text_data": {"articles_or_posts": news_items, "matched_stocks": matched}
                    }
                    with open(f"dataset/{sample_id}.json", "w", encoding="utf-8") as out:
                        json.dump(sample_data, out, indent=2, ensure_ascii=False)
                    sample_counter += 1
                
                # Nếu có tin mạng xã hội -> Tạo mẫu Noisy
                if len(social_items) >= 1:
                    sample_id = f"SAMPLE_NOISY_{sample_counter:04d}"
                    matched = list(set([e for item in social_items for e in item["matched_entities"]]))
                    sample_data = {
                        "metadata": {"sample_id": sample_id, "ticker": ticker, "target_date": date_str, "sector": sector, "subset": "noisy"},
                        "market_data": market_info,
                        "text_data": {"articles_or_posts": social_items, "matched_stocks": matched}
                    }
                    with open(f"dataset/{sample_id}.json", "w", encoding="utf-8") as out:
                        json.dump(sample_data, out, indent=2, ensure_ascii=False)
                    sample_counter += 1

if __name__ == "__main__":
    main()