import os
import requests
import pytz
from datetime import datetime
from dateutil import parser as date_parser

FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "").strip()

def fetch_finnhub_news(ticker: str, window_start_str: str, window_end_str: str):
    """
    Cào tin tức chính thống từ Finnhub có gắn timestamp chuẩn
    Lọc nghiêm ngặt từ 16:30 T-1 đến 09:00 T
    """
    if not FINNHUB_API_KEY:
        raise RuntimeError("Missing FINNHUB_API_KEY environment variable.")

    est_tz = pytz.timezone('US/Eastern')
    w_start = est_tz.localize(datetime.strptime(window_start_str, "%Y-%m-%d %H:%M:%S"))
    w_end = est_tz.localize(datetime.strptime(window_end_str, "%Y-%m-%d %H:%M:%S"))
    
    # Trong hàm fetch_finnhub_news:
    relaxed_start = w_start.replace(hour=0, minute=0, second=0)
    from_date = relaxed_start.strftime("%Y-%m-%d")
    to_date = w_end.strftime("%Y-%m-%d")
    
    url = "https://finnhub.io/api/v1/company-news"
    params = {
        "symbol": ticker,
        "from": from_date,
        "to": to_date,
        "token": FINNHUB_API_KEY,
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code != 200:
            return []
        news_data = response.json()
    except Exception as e:
        print(f"Lỗi kết nối Finnhub ({ticker}): {e}")
        return []
        
    collected_articles = []
    
    for item in news_data:
        # Finnhub trả về datetime dạng unix timestamp (giây)
        pub_dt = datetime.fromtimestamp(item['datetime'], tz=pytz.utc).astimezone(est_tz)
        
        # Kiểm tra nghiêm ngặt cửa sổ thời gian
        if w_start <= pub_dt <= w_end:
            headline = item.get("headline", "")
            summary = item.get("summary", "")
            source = item.get("source", "Finnhub")
            
            # Trích xuất cashtag nếu có
            import re
            matched = list(set(re.findall(r'\$([A-Z]{1,5})\b', f"{headline} {summary}")))
            if ticker in matched:
                matched.remove(ticker)
                
            collected_articles.append({
                "doc_id": f"FINN_{len(collected_articles) + 1:02d}",
                "source": source,
                "published_at": pub_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "headline": headline,
                "content_snippet": summary,
                "matched_entities": matched
            })
            
    return collected_articles
