"""
04_metrics.py  –  Thanh vien 4 (Duong)
Tinh ACC va MCC (sklearn) cho 4 phien ban: A, B, C, Sentiment
Chay: python 04_metrics.py [path/to/all_results.json]
"""
import json, os, sys, glob
from sklearn.metrics import accuracy_score, matthews_corrcoef

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "results")

VERSIONS = [
    ("A (Price only)",  "pred_A"),
    ("B (Price+Factor)","pred_B"),
    ("C (Full SKGP)",   "pred_C"),
    ("Sentiment",       "pred_S"),
]

def find_latest() -> str:
    files = glob.glob(os.path.join(OUTPUT_DIR, "**", "all_results.json"), recursive=True)
    if not files:
        raise FileNotFoundError(f"Khong tim thay all_results.json trong {OUTPUT_DIR}/")
    return max(files, key=os.path.getmtime)

def compute_metrics(results: list) -> dict:
    labels = [r["label"] for r in results]
    out = {}
    for name, key in VERSIONS:
        preds = [r.get(key, -1) for r in results]
        vi    = [i for i, p in enumerate(preds) if p != -1]
        yt    = [labels[i] for i in vi]
        yp    = [preds[i]  for i in vi]
        skip  = len(results) - len(vi)
        if not yt:
            out[name] = {"ACC": None, "MCC": None, "n": 0, "correct": 0, "skipped": skip}
            continue
        out[name] = {
            "ACC":     round(accuracy_score(yt, yp), 4),
            "MCC":     round(matthews_corrcoef(yt, yp), 4),
            "n":       len(yt),
            "correct": int(sum(a==b for a,b in zip(yt,yp))),
            "skipped": skip,
        }
    return out

def print_table(metrics: dict):
    print("\n" + "="*66)
    print(f"  {'Phien ban':<22} {'ACC':>7} {'MCC':>7} {'N':>5} {'Dung':>7} {'Skip':>5}")
    print("  " + "-"*62)
    for name, m in metrics.items():
        if m["ACC"] is None:
            print(f"  {name:<22} {'N/A':>7} {'N/A':>7} {m['n']:>5} {'?':>7} {m['skipped']:>5}")
        else:
            print(f"  {name:<22} {m['ACC']:>7.4f} {m['MCC']:>7.4f} {m['n']:>5} {m['correct']:>7} {m['skipped']:>5}")
    print("="*66)

def main():
    rf = sys.argv[1] if len(sys.argv) > 1 else find_latest()
    print(f"[INFO] Doc tu: {rf}")
    with open(rf, "r", encoding="utf-8") as f:
        results = json.load(f)
    print(f"[INFO] Tong mau: {len(results)}")

    metrics = compute_metrics(results)
    print_table(metrics)

    out = os.path.join(os.path.dirname(rf), "metrics_table.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Bang metric -> {out}")
    return metrics

if __name__ == "__main__":
    main()
