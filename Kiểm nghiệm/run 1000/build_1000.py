"""
build_1000.py - Tao bo ~1000 mau TEST (+ bo DEV nho) tu dataset tho cua Ha, voi bo loc minh bach.
Dinh dang dau ra giong final_dataset_balanced (sample_XXX.json) nen chay duoc voi run_skgp.py.

CAC BO LOC (ap dung TRUOC khi nhin bat ky ket qua mo hinh nao):
  1. Chi lay subset 'clean'; nhan rise/fall hop le; chuoi gia du 5 buoc; |return| > --min_ret (bo return = 0).
  2. Bai bao: bo bai ngoai cua so thoi gian; bo bai nhac PRE-MARKET / opening bell / early trading
     (bao hieu bien dong cua CHINH ngay du doan -> ro ri nhan); bo bai trung headline trong cung mau;
     mau khong con bai nao thi bo.
  3. Sua truong 'direction' (du lieu goc sai ~22% buoc) bang huong TINH TU GIA DONG CUA; T-5 de None.
  4. Tach DEV/TEST theo NGAY (nguyen ngay vao mot ben) de tin trung lap giua cac ma cung ngay khong
     lot sang nhau. DEV chi dung de kiem tra pipeline/prompt; TEST chay dung 1 lan.
  5. TEST can bang rise/fall (n/2 moi lop), chon ngau nhien co seed.

  python build_1000.py --raw "..\\Ha\\stock_dataset_pipeline\\dataset" --out_test samples_1000 --out_dev samples_dev
"""
import argparse, collections, csv, glob, json, os, random, re

PREMARKET = re.compile(r"pre-?market|before the (opening )?bell|opening bell|early trading|"
                       r"after the open|at the open|in morning trading", re.I)


def recompute_direction(seq):
    for i, x in enumerate(seq):
        if i == 0:
            x["direction_original"] = x.get("direction")
            x["direction"] = None
            continue
        a, b = seq[i - 1]["close"], x["close"]
        x["direction_original"] = x.get("direction")
        x["direction"] = "up" if b > a else "down" if b < a else "flat"


def clean_sample(s, keep_premarket, log):
    w = s["market_data"]["time_window"]
    arts, seen = [], set()
    for a in s["text_data"]["articles_or_posts"]:
        t = f"{a.get('headline') or ''} {a.get('content_snippet') or ''}"
        if not (w["start"] <= a.get("published_at", "") <= w["end"]):
            log["art_outside_window"] += 1; continue
        if not keep_premarket and PREMARKET.search(t):
            log["art_premarket"] += 1; continue
        key = (a.get("headline") or "").strip().lower()
        if key and key in seen:
            log["art_dup_in_sample"] += 1; continue
        seen.add(key)
        arts.append(a)
    s["text_data"]["articles_or_posts"] = arts
    return len(arts) > 0


def save(samples, folder, tag):
    os.makedirs(folder, exist_ok=True)
    rows = []
    for i, s in enumerate(samples, 1):
        sid = f"sample_{i:03d}"
        s["metadata"]["orig_id"] = s["metadata"].get("sample_id")
        s["metadata"]["sample_id"] = sid
        s["metadata"]["split"] = tag
        with open(os.path.join(folder, sid + ".json"), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        gt = s["market_data"]["ground_truth"]
        rows.append({"sample_id": sid, "orig_id": s["metadata"]["orig_id"], "ticker": s["metadata"]["ticker"],
                     "target_date": s["metadata"]["target_date"], "label": gt["label"],
                     "return_pct": gt["return_pct"], "n_docs": len(s["text_data"]["articles_or_posts"])})
    with open(os.path.join(folder, "_manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows


def describe(name, rows):
    d = collections.Counter(r["target_date"] for r in rows)
    t = collections.Counter(r["ticker"] for r in rows)
    rise = sum(r["label"] == "rise" for r in rows)
    print(f"  {name}: {len(rows)} mau | rise {rise} / fall {len(rows) - rise} | {len(d)} ngay "
          f"(min {min(d.values())}, max {max(d.values())} mau/ngay) | {len(t)} ma (max {max(t.values())}/ma) "
          f"| bai/mau TB {sum(r['n_docs'] for r in rows) / len(rows):.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out_test", default="samples_1000")
    ap.add_argument("--out_dev", default="samples_dev")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--dev_dates", type=int, default=3)
    ap.add_argument("--dev_n", type=int, default=100)
    ap.add_argument("--min_ret", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--keep_premarket", action="store_true")
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    log = collections.Counter()
    pool = []
    for f in sorted(glob.glob(os.path.join(a.raw, "SAMPLE_CLEAN_*.json"))):
        s = json.load(open(f, encoding="utf-8"))
        log["raw_clean"] += 1
        gt = s["market_data"].get("ground_truth", {})
        seq = s["market_data"].get("price_sequence_5d", [])
        if gt.get("label") not in ("rise", "fall") or len(seq) != 5:
            log["drop_label_or_seq"] += 1; continue
        if abs(gt.get("return_pct") or 0) <= a.min_ret:
            log["drop_small_return"] += 1; continue
        if not clean_sample(s, a.keep_premarket, log):
            log["drop_no_article_left"] += 1; continue
        recompute_direction(seq)
        pool.append(s)
    print("\nLOC DU LIEU:")
    for k, v in log.items():
        print(f"  {k}: {v}")
    print(f"  => con lai sau loc: {len(pool)} mau")

    dates = sorted({s["metadata"]["target_date"] for s in pool})
    dev_dates = set(rnd.sample(dates, a.dev_dates))
    dev_pool = [s for s in pool if s["metadata"]["target_date"] in dev_dates]
    test_pool = [s for s in pool if s["metadata"]["target_date"] not in dev_dates]
    print(f"\nNGAY DEV (nguyen ngay, khong lot sang TEST): {sorted(dev_dates)}")

    dev = rnd.sample(dev_pool, min(a.dev_n, len(dev_pool)))
    rise = [s for s in test_pool if s["market_data"]["ground_truth"]["label"] == "rise"]
    fall = [s for s in test_pool if s["market_data"]["ground_truth"]["label"] == "fall"]
    k = min(a.n // 2, len(rise), len(fall))
    if k < a.n // 2:
        print(f"[CANH BAO] Chi du {k} mau moi lop (can {a.n // 2}) -> TEST co {2 * k} mau")
    test = rnd.sample(rise, k) + rnd.sample(fall, k)
    rnd.shuffle(test)
    print("\nKET QUA:")
    describe("TEST", save(test, a.out_test, "test"))
    describe("DEV ", save(dev, a.out_dev, "dev"))
    print(f"\nDa ghi: {a.out_test}/ ({len(test)} mau)  va  {a.out_dev}/ ({len(dev)} mau)")


if __name__ == "__main__":
    main()
