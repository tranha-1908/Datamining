import feedparser
import re
from datetime import datetime
from dateutil import parser as date_parser
import pytz

def fetch_mainstream_news(ticker: str, window_start_str: str, window_end_str: str):
    est_tz = pytz.timezone('US/Eastern')
    w_start = est_tz.localize(datetime.strptime(window_start_str, "%Y-%m-%d %H:%M:%S"))
    w_end = est_tz.localize(datetime.strptime(window_end_str, "%Y-%m-%d %H:%M:%S"))
    
    rss_url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
    feed = feedparser.parse(rss_url)
    collected_articles = []
    
    for entry in feed.entries:
        if not hasattr(entry, 'published'):
            continue
        pub_dt = date_parser.parse(entry.published)
        if pub_dt.tzinfo is None:
            pub_dt = pytz.utc.localize(pub_dt).astimezone(est_tz)
        else:
            pub_dt = pub_dt.astimezone(est_tz)
            
        if w_start <= pub_dt <= w_end:
            title = entry.title
            summary = getattr(entry, 'summary', '')
            
            matched = list(set(re.findall(r'\$([A-Z]{1,5})\b', f"{title} {summary}")))
            if ticker in matched:
                matched.remove(ticker)
                
            collected_articles.append({
                "doc_id": f"NEWS_{len(collected_articles) + 1:02d}",
                "source": getattr(entry, 'source', {}).get('title', 'Yahoo Finance'),
                "published_at": pub_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "headline": title,
                "content_snippet": summary,
                "matched_entities": matched
            })
    return collected_articles