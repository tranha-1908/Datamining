"""
01_preprocess.py  –  Thanh vien 4 (Duong)
Data Pipeline & Preprocessing: Validate va thong ke samples_60.json
Chay: python 01_preprocess.py
"""
import json, os
from collections import Counter

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
SOURCE_FILE = os.path.join(BASE_DIR, "data", "samples_60.json")
REQUIRED    = ["stock", "date", "price_movement_5d", "news", "label"]

def main():
    with open(SOURCE_FILE, "r", encoding="utf-8") as f:
        raw = json.load(f)
    print(f"[INFO] Doc duoc {len(raw)} mau")

    valid, invalid = [], []
    for i, s in enumerate(raw):
        miss = [x for x in REQUIRED if x not in s]
        if miss:                     invalid.append((i, miss));              continue
        if not s["news"].strip():    invalid.append((i, ["news empty"]));    continue
        pm = s["price_movement_5d"]
        if not isinstance(pm, list) or len(pm) != 5:
            invalid.append((i, ["price_movement_5d != 5"]));                continue
        if not all(v in {"rose","fell"} for v in pm):
            invalid.append((i, ["bad price value"]));                        continue
        if s["label"] not in [0, 1]: invalid.append((i, ["bad label"]));    continue
        valid.append(s)

    print(f"[INFO] Hop le: {len(valid)}  |  Loi: {len(invalid)}")
    for idx, r in invalid: print(f"  [!] #{idx}: {r}")

    lc = Counter(s["label"] for s in valid)
    sc = Counter(s["stock"] for s in valid)
    print(f"\n[STATS] rise={lc[1]}  fall={lc[0]}")
    print(f"[STATS] Co phieu khac nhau: {len(sc)}")
    print(f"[STATS] Top 5: {sc.most_common(5)}")

    s0 = valid[0]
    print(f"\n[Mau #0]  {s0['stock']} | {s0['date']} | label={s0['label']}")
    print(f"  price: {s0['price_movement_5d']}")
    print(f"  news:  {s0['news'][:120]}...")
    print(f"\n[OK] File san sang: {SOURCE_FILE}")

if __name__ == "__main__":
    main()
