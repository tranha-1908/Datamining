"""
prepare_data_v2.py - Data pipeline nhanh cho ban thu nho LLMFactor (StockNet).

Khac ban v1:
  - Chon mau TRUOC, chi doc tweet cua cac mau duoc chon (nhanh hon rat nhieu).
  - Xuat JSON (hoac CSV neu --out ket thuc bang .csv).
  - Them cot matched_stocks (cac ma khac duoc nhac bang cashtag $XXX) cho buoc Relation.
  - Them --start/--end de loc ngay (vd: chi lay test set).

Chay thu:
  python prepare_data_v2.py --root C:\\Users\\Admin\\stocknet-dataset --out samples_60.json --n 60 --balance

Chi lay test set (kiem tra lai ngay trong README cua StockNet):
  python prepare_data_v2.py --root ... --out samples_60.json --n 60 --balance --start 2015-10-01 --end 2016-01-01
"""
import argparse
import json
import os
import random
import re
from collections import Counter
from datetime import timedelta

import pandas as pd

URL_RE = re.compile(r"https?://\S+|www\.\S+")
SPACE_RE = re.compile(r"\s+")
CASHTAG_RE = re.compile(r"\$([A-Za-z]{1,5})\b")


def clean_tweet(text):
    return SPACE_RE.sub(" ", URL_RE.sub("", text)).strip()


def load_prices(path):
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)
    df["up"] = (df["Close"] > df["Close"].shift(1)).astype(int)
    return df


def read_day(tweet_dir, day):
    fpath = os.path.join(tweet_dir, day.strftime("%Y-%m-%d"))
    out = []
    if not os.path.exists(fpath):
        return out
    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                t = clean_tweet(json.loads(line).get("text", ""))
            except json.JSONDecodeError:
                continue
            if len(t.split()) >= 5:
                out.append(t)
    return out


def collect_news(tweet_dir, prev_date, tgt_date, max_tweets):
    """Tweet trong [ngay giao dich truoc, ngay target) de tranh ro ri nhan."""
    tweets = []
    d = prev_date
    while d < tgt_date:
        tweets.extend(read_day(tweet_dir, d))
        d += timedelta(days=1)
    tweets = list(dict.fromkeys(tweets))
    tweets.sort(key=len, reverse=True)
    return tweets[:max_tweets]


def find_matched(tweets, own, all_tickers, top=3):
    c = Counter()
    for t in tweets:
        for tag in set(CASHTAG_RE.findall(t)):
            tag = tag.upper()
            if tag in all_tickers and tag != own:
                c[tag] += 1
    return [k for k, _ in c.most_common(top)]


def build_candidates(root, tickers, window, start, end):
    """Tao danh sach ung vien (chua doc tweet). Chi kiem tra file ton tai."""
    price_dir = os.path.join(root, "price", "raw")
    tweet_root = os.path.join(root, "tweet", "raw")
    all_tickers = {f[:-4] for f in os.listdir(price_dir) if f.endswith(".csv")}
    cands = []
    for ticker in sorted(all_tickers):
        if tickers and ticker not in tickers:
            continue
        tdir = os.path.join(tweet_root, ticker)
        if not os.path.isdir(tdir):
            continue
        have = set(os.listdir(tdir))  # liet ke 1 lan / ma
        df = load_prices(os.path.join(price_dir, ticker + ".csv"))
        for i in range(window + 1, len(df)):
            tgt = df.loc[i, "Date"].to_pydatetime()
            if start and tgt < start:
                continue
            if end and tgt >= end:
                continue
            prev = df.loc[i - 1, "Date"].to_pydatetime()
            # co it nhat 1 file tweet trong khoang [prev, tgt)?
            d, ok = prev, False
            while d < tgt:
                if d.strftime("%Y-%m-%d") in have:
                    ok = True
                    break
                d += timedelta(days=1)
            if not ok:
                continue
            win = df.iloc[i - window:i]
            cands.append({
                "ticker": ticker, "tdir": tdir, "tgt": tgt, "prev": prev,
                "label": int(df.loc[i, "up"]),
                "moves": ["rose" if u == 1 else "fell" for u in win["up"]],
                "wdates": [x.strftime("%Y-%m-%d") for x in win["Date"]],
            })
    return cands, all_tickers


def make_sample(c, all_tickers, max_tweets, min_tweets):
    news = collect_news(c["tdir"], c["prev"], c["tgt"], max_tweets)
    if len(news) < min_tweets:
        return None
    return {
        "stock": c["ticker"],
        "date": c["tgt"].strftime("%Y-%m-%d"),
        "price_movement_5d": c["moves"],
        "window_dates": c["wdates"],
        "news": " || ".join(news),
        "matched_stocks": find_matched(news, c["ticker"], all_tickers),
        "label": c["label"],
    }


def select(cands, all_tickers, n, balance, seed, max_tweets, min_tweets):
    rng = random.Random(seed)
    rng.shuffle(cands)
    out = []
    if balance:
        quota = {1: n // 2, 0: n - n // 2}
        got = {1: 0, 0: 0}
        for c in cands:
            if got[c["label"]] >= quota[c["label"]]:
                continue
            s = make_sample(c, all_tickers, max_tweets, min_tweets)
            if s:
                out.append(s)
                got[c["label"]] += 1
                if len(out) % 10 == 0:
                    print(f"  ...{len(out)}/{n}")
            if got[1] >= quota[1] and got[0] >= quota[0]:
                break
    else:
        for c in cands:
            s = make_sample(c, all_tickers, max_tweets, min_tweets)
            if s:
                out.append(s)
                if len(out) % 10 == 0:
                    print(f"  ...{len(out)}/{n}")
            if len(out) >= n:
                break
    rng.shuffle(out)
    return out


def parse_date(s):
    return pd.to_datetime(s).to_pydatetime() if s else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", default="samples.json")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--window", type=int, default=5)
    ap.add_argument("--max_tweets", type=int, default=10)
    ap.add_argument("--min_tweets", type=int, default=3)
    ap.add_argument("--tickers", nargs="*", default=None)
    ap.add_argument("--balance", action="store_true")
    ap.add_argument("--start", default=None, help="YYYY-MM-DD (bao gom)")
    ap.add_argument("--end", default=None, help="YYYY-MM-DD (khong bao gom)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    print("Dang tao danh sach ung vien...")
    cands, all_tickers = build_candidates(
        args.root, args.tickers, args.window,
        parse_date(args.start), parse_date(args.end))
    print(f"So ung vien: {len(cands)}")
    print("Dang doc tweet va chon mau...")
    samples = select(cands, all_tickers, args.n, args.balance, args.seed,
                     args.max_tweets, args.min_tweets)

    if args.out.lower().endswith(".csv"):
        rows = [dict(s, price_movement_5d=", ".join(s["price_movement_5d"]),
                     window_dates=", ".join(s["window_dates"]),
                     matched_stocks=", ".join(s["matched_stocks"]))
                for s in samples]
        pd.DataFrame(rows).to_csv(args.out, index=False)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(samples, f, ensure_ascii=False, indent=2)

    print(f"Da luu {len(samples)} mau -> {args.out}")
    if samples:
        print("Ti le label=1:", round(sum(s["label"] for s in samples) / len(samples), 3))
        print("So mau co matched_stocks:", sum(1 for s in samples if s["matched_stocks"]))


if __name__ == "__main__":
    main()
