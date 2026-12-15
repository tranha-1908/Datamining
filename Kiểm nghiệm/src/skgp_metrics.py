"""
skgp_metrics.py  –  Dung chung cho 04, 05, 06
Tinh ACC va MCC bang sklearn.
"""
from sklearn.metrics import accuracy_score, matthews_corrcoef

VERSIONS = [
    ("A (Price only)",  "pred_A"),
    ("B (Price+Factor)","pred_B"),
    ("C (Full SKGP)",   "pred_C"),
    ("Sentiment",       "pred_S"),
]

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
        if m.get("ACC") is None:
            print(f"  {name:<22} {'N/A':>7} {'N/A':>7} {m['n']:>5} {'?':>7} {m['skipped']:>5}")
        else:
            print(f"  {name:<22} {m['ACC']:>7.4f} {m['MCC']:>7.4f} {m['n']:>5} {m['correct']:>7} {m['skipped']:>5}")
    print("="*66)
