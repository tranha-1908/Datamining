"""
evaluate.py - Tinh ACC va MCC (sklearn.metrics) cho 3 phien ban A/B/C tu results.json.

Quy uoc: neu LLM tra loi khong parse duoc rise/fall (pred = None) thi tinh la DU DOAN SAI
(pred = 1 - label). So mau nhu vay duoc in rieng de ban biet.

Cach dung:
  python evaluate.py --input results.json --out results_table.csv
"""
import argparse
import csv
import json

from sklearn.metrics import accuracy_score, matthews_corrcoef

NAMES = {"A": "A: Price only", "B": "B: Price + Factor", "C": "C: Full SKGP"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="results.json")
    ap.add_argument("--out", default="results_table.csv")
    args = ap.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        res = json.load(f)
    n = len(res)
    y_true = [r["label"] for r in res]

    rows, correct = [], {}
    for v in "ABC":
        y_pred, bad = [], 0
        for r in res:
            p = r[v]["pred"]
            if p is None:
                bad += 1
                p = 1 - r["label"]
            y_pred.append(p)
        correct[v] = [int(a == b) for a, b in zip(y_true, y_pred)]
        rows.append({
            "version": NAMES[v],
            "ACC": round(accuracy_score(y_true, y_pred), 4),
            "MCC": round(matthews_corrcoef(y_true, y_pred), 4),
            "n": n,
            "unparsed": bad,
            "pred_rise_ratio": round(sum(y_pred) / n, 3),
        })

    print(f"\nSo mau: {n}  |  ti le label=1: {sum(y_true) / n:.3f}\n")
    print(f"{'Version':<22}{'ACC':>8}{'MCC':>9}{'unparsed':>10}{'pred_rise':>11}")
    for r in rows:
        print(f"{r['version']:<22}{r['ACC']:>8.4f}{r['MCC']:>9.4f}"
              f"{r['unparsed']:>10}{r['pred_rise_ratio']:>11.3f}")

    # So sanh theo cap: bao nhieu mau doi tu sai->dung (+) va dung->sai (-)
    print("\nSo sanh theo cap (cung bo mau):")
    for a, b in [("A", "B"), ("B", "C"), ("A", "C")]:
        gain = sum(1 for x, y in zip(correct[a], correct[b]) if x == 0 and y == 1)
        loss = sum(1 for x, y in zip(correct[a], correct[b]) if x == 1 and y == 0)
        print(f"  {a} -> {b}: {gain} mau tu sai thanh dung, {loss} mau tu dung thanh sai")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nDa luu bang -> {args.out}")


if __name__ == "__main__":
    main()
