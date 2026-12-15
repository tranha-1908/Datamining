"""
baselines.py - Baseline KHONG CAN API de lam moc so sanh cho LLM (chay ngay tren may, khong ton tien).
  - luon rise / luon fall
  - momentum: lap lai huong ngay T-1 ; contrarian: nguoc huong ngay T-1
  - da so 4 ngay gan nhat (rise neu >=3/4 ngay tang...), 
  - [ORACLE tham khao] da so nhan cua cung ngay (dung nhan cac ma khac cung ngay -> do "hieu ung thi truong chung")
  - sentiment tu dien (VADER) tren tin, neu cai duoc: python -m pip install vaderSentiment
Neu co --results: chi tinh tren dung cac mau trong file ket qua LLM de so sanh cong bang.
  python baselines.py --dir samples_1000 [--results results_1000.json]
"""
import argparse, collections, glob, json, os, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--results", default=None)
    a = ap.parse_args()
    S = {}
    for f in sorted(glob.glob(os.path.join(a.dir, "sample_*.json"))):
        s = json.load(open(f, encoding="utf-8"))
        S[s["metadata"]["sample_id"]] = s
    ids = list(S)
    if a.results:
        res = json.load(open(a.results, encoding="utf-8"))
        ids = [r["sample_id"] for r in res if r["sample_id"] in S]
        llm = {v: sum(1 for r in res if r["sample_id"] in S and r[v]["pred"] == r["label"]) / len(ids) for v in "ABC"}
    n = len(ids)
    lab = {i: 1 if S[i]["market_data"]["ground_truth"]["label"] == "rise" else 0 for i in ids}
    # nhan theo ngay tren TOAN BO thu muc (de tinh oracle cung ngay)
    day_all = collections.defaultdict(list)
    for i, s in S.items():
        day_all[s["metadata"]["target_date"]].append(1 if s["market_data"]["ground_truth"]["label"] == "rise" else 0)

    def moves(s):
        q = s["market_data"]["price_sequence_5d"]
        return [1 if y["close"] > x["close"] else 0 for x, y in zip(q, q[1:])]

    preds = {"luon rise": {i: 1 for i in ids}, "luon fall": {i: 0 for i in ids}}
    preds["momentum (lap huong T-1)"] = {i: moves(S[i])[-1] for i in ids}
    preds["contrarian (nguoc huong T-1)"] = {i: 1 - moves(S[i])[-1] for i in ids}
    preds["da so 4 ngay"] = {i: 1 if sum(moves(S[i])) >= 2 else 0 for i in ids}
    # oracle cung ngay: da so nhan cac mau CON LAI cung ngay (leave-one-out)
    orc = {}
    for i in ids:
        d = S[i]["metadata"]["target_date"]
        others = list(day_all[d]); others.remove(lab[i])
        orc[i] = 1 if others and sum(others) * 2 >= len(others) else 0
    preds["[oracle] da so nhan cung ngay"] = orc
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        an = SentimentIntensityAnalyzer(); sp = {}
        for i in ids:
            txt = [f"{x.get('headline') or ''}. {x.get('content_snippet') or ''}" for x in S[i]["text_data"]["articles_or_posts"]]
            sc = sum(an.polarity_scores(t)["compound"] for t in txt) / max(1, len(txt))
            sp[i] = 1 if sc > 0 else 0
        preds["sentiment VADER (tin)"] = sp
    except ImportError:
        print("(bo qua VADER: chua cai vaderSentiment)")
    print(f"\nSo mau: {n} | ti le rise: {sum(lab.values()) / n:.3f}\n")
    print(f"{'Baseline':<36}{'ACC':>8}")
    for k, p in preds.items():
        print(f"{k:<36}{sum(1 for i in ids if p[i] == lab[i]) / n:>8.3f}")
    if a.results:
        print("\nLLM tren CUNG cac mau:")
        for v in "ABC":
            print(f"{'LLM ' + v:<36}{llm[v]:>8.3f}")
    print("\nDoc: LLM chi dang tin neu vuot ro rang cac baseline don gian; [oracle] la tran tren cua 'chi doan thi truong chung'.")


if __name__ == "__main__":
    main()
