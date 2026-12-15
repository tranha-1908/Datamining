import requests
from datetime import datetime
from dateutil import parser as date_parser
import pytz

def fetch_stocktwits(ticker: str, window_start_str: str, window_end_str: str):
    est_tz = pytz.timezone('US/Eastern')
    w_start = est_tz.localize(datetime.strptime(window_start_str, "%Y-%m-%d %H:%M:%S"))
    w_end = est_tz.localize(datetime.strptime(window_end_str, "%Y-%m-%d %H:%M:%S"))
    
    url = f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return []
        data = response.json()
    except Exception:
        return []
    
    messages = data.get("messages", [])
    collected_posts = []
    SPAM_KEYWORDS = ["rt2gain", "whatsapp", "join my", "free alert", "discord.gg", "crypto pumps"]
    
    for msg in messages:
        created_at = date_parser.parse(msg['created_at']).astimezone(est_tz)
        if not (w_start <= created_at <= w_end):
            continue
            
        body = msg.get("body", "")
        body_lower = body.lower()
        
        if any(sp in body_lower for sp in SPAM_KEYWORDS):
            continue
            
        symbols = [s['symbol'] for s in msg.get('symbols', [])]
        if len(symbols) > 4:
            continue
            
        if len(ticker) == 1:
            financial_terms = ["shares", "stock", "dividend", "eps", "calls", "puts", "earnings", "chart"]
            if not any(term in body_lower for term in financial_terms):
                continue
                
        matched_stocks = [s for s in symbols if s != ticker]
        
        collected_posts.append({
            "doc_id": f"SOC_{len(collected_posts) + 1:02d}",
            "source": "Stocktwits",
            "published_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "headline": body[:120] + "..." if len(body) > 120 else body,
            "content_snippet": body,
            "matched_entities": matched_stocks
        })
    return collected_posts