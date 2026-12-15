"""
evaluate_stats.py - Danh gia ACC / F1 / MCC + khoang tin cay Wilson 95% + kiem dinh McNemar (exact)
cho ket qua cua CA run_experiment.py (results.json: A,B,C) LAN run_skgp.py (results_skgp.json: A,B,C,S,F).
Tu nhan dien cac phien ban co trong file. Du doan khong parse duoc = tinh la SAI.

  python evaluate_stats.py --input results_skgp.json
  python evaluate_stats.py --input results.json --out bang.csv
"""
import argparse, collections, csv, json, math, random
from sklearn.metrics import accuracy_score, f1_score, matthews_corrcoef


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def mcnemar_exact(b, c):
    """b = A dung B sai, c = A sai B dung. p-value 2 phia, binomial chinh xac."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def cluster_bootstrap(corr, dates, pairs, B=5000, seed=42):
    """Bootstrap THEO NGAY (cluster): lay mau lai nguyen ngay de tinh den viec cac ma cung ngay phu thuoc nhau.
    Tra ve CI 95% cua ACC tung phien ban va cua hieu ACC (z - x) cho tung cap."""
    rnd = random.Random(seed)
    by = collections.defaultdict(list)
    for i, d in enumerate(dates):
        by[d].append(i)
    keys = list(by)
    vers = list(corr)
    acc_s = {v: [] for v in vers}
    dif_s = {pr: [] for pr in pairs}
    for _ in range(B):
        idx = [i for d in (rnd.choice(keys) for _ in keys) for i in by[d]]
        n = len(idx)
        a = {v: sum(corr[v][i] for i in idx) / n for v in vers}
        for v in vers:
            acc_s[v].append(a[v])
        for (x, z) in pairs:
            dif_s[(x, z)].append(a[z] - a[x])
    q = lambda arr: (sorted(arr)[int(0.025 * len(arr))], sorted(arr)[int(0.975 * len(arr)) - 1])
    return {v: q(acc_s[v]) for v in vers}, {pr: q(dif_s[pr]) for pr in pairs}


def holm(pvals):
    """Hieu chinh Holm-Bonferroni; pvals: dict ten -> p. Tra ve dict ten -> p da hieu chinh."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="results_skgp.json")
    ap.add_argument("--out", default="results_stats.csv")
    a = ap.parse_args()
    res = json.load(open(a.input, encoding="utf-8"))
    res = [r for r in res if r.get("label") in (0, 1)]
    vers = [v for v in "PABCFS" if all(v in r for r in res)]
    n = len(res)
    y = [r["label"] for r in res]
    print(f"\nSo mau: {n} | ti le label=1 (rise): {sum(y)/n:.3f} | phien ban: {vers}\n")
    pred, corr, rows = {}, {}, []
    for v in vers:
        bad = 0
        p = []
        for r in res:
            x = r[v]["pred"]
            if x is None:
                bad += 1
                x = 1 - r["label"]
            p.append(x)
        pred[v] = p
        corr[v] = [int(i == j) for i, j in zip(y, p)]
        k = sum(corr[v])
        lo, hi = wilson(k, n)
        rows.append({"version": v, "n": n, "ACC": round(k / n, 4), "CI95_low": round(lo, 4),
                     "CI95_high": round(hi, 4), "F1_macro": round(f1_score(y, p, average="macro"), 4),
                     "MCC": round(matthews_corrcoef(y, p), 4), "unparsed": bad,
                     "pred_rise_ratio": round(sum(p) / n, 3)})
    print(f"{'V':<3}{'ACC':>8}{'CI95':>17}{'F1':>8}{'MCC':>8}{'unparsed':>10}{'pred_rise':>11}")
    for r in rows:
        print(f"{r['version']:<3}{r['ACC']:>8.3f}  [{r['CI95_low']:.3f},{r['CI95_high']:.3f}]"
              f"{r['F1_macro']:>8.3f}{r['MCC']:>8.3f}{r['unparsed']:>10}{r['pred_rise_ratio']:>11.3f}")
    print("\nSo sanh theo cap (McNemar exact, 2 phia; KHONG hieu chinh nhieu phep so sanh):")
    pairs = [(x, y_) for i, x in enumerate(vers) for y_ in vers[i + 1:]]
    for x, z in pairs:
        gain = sum(1 for i, j in zip(corr[x], corr[z]) if i == 0 and j == 1)
        loss = sum(1 for i, j in zip(corr[x], corr[z]) if i == 1 and j == 0)
        d = (sum(corr[z]) - sum(corr[x])) / n
        print(f"  {x}->{z}: chenh ACC {d:+.3f} | sai->dung {gain}, dung->sai {loss} | p = {mcnemar_exact(loss, gain):.3f}")
    print("\nLuu y: p>0.05 nghia la CHUA du bang chung, khong phai 'chung to khong khac'.")

    # ---- Cac phien ban: P = chi gia | F = gia + Factor | C = gia + Factor + Relation (dung abllation cua bai)
    #      A = truc tiep + tin | B = CoT + tin (KHONG phai Factor!)
    def mc(x, z):
        g_ = sum(1 for i, j in zip(corr[x], corr[z]) if i == 0 and j == 1)
        l_ = sum(1 for i, j in zip(corr[x], corr[z]) if i == 1 and j == 0)
        return mcnemar_exact(l_, g_)

    prim = [pr for pr in [("P", "F"), ("F", "C")] if pr[0] in vers and pr[1] in vers]
    if prim:
        raw = {f"{x}->{z}": mc(x, z) for x, z in prim}
        adj = holm(raw)
        print("\nABLATION CUA BAI (P chi gia -> F +Factor -> C +Relation), Holm-Bonferroni:")
        for k in raw:
            print(f"  {k}: p tho = {raw[k]:.3f} | p Holm = {adj[k]:.3f} | "
                  f"{'CO y nghia (alpha=0.05)' if adj[k] < 0.05 else 'khong co y nghia'}")
    else:
        print("\n(Chua co phien ban F nen chua kiem tra duoc ablation Price -> +Factor -> +Relation cua bai.)")
    sec = [pr for pr in [("P", "A"), ("A", "B"), ("P", "B"), ("P", "C")] if pr[0] in vers and pr[1] in vers]
    if sec:
        print("PHAN TICH PHU (tham do, khong hieu chinh): " +
              " | ".join(f"{x}->{z}: p={mc(x, z):.3f}" for x, z in sec))

    # ---- Bootstrap theo NGAY (cac ma cung ngay khong doc lap) ----
    dates = [r.get("target_date") for r in res]
    if all(dates):
        accCI, difCI = cluster_bootstrap(corr, dates, pairs)
        print(f"\nBOOTSTRAP THEO NGAY ({len(set(dates))} ngay, 5000 lan) - CI95% tinh den phu thuoc cung ngay:")
        for v in vers:
            print(f"  ACC {v}: {sum(corr[v]) / n:.3f}  CI [{accCI[v][0]:.3f}, {accCI[v][1]:.3f}]")
        for (x, z) in pairs:
            lo, hi = difCI[(x, z)]
            mark = "  <- CI khong chua 0" if (lo > 0 or hi < 0) else ""
            print(f"  chenh ACC {x}->{z}: {(sum(corr[z]) - sum(corr[x])) / n:+.3f}  CI [{lo:+.3f}, {hi:+.3f}]{mark}")
        print("  (CI rong hon Wilson/McNemar vi mau cung ngay hay bi cung xu huong thi truong.)")

    # ---- Baseline don gian ----
    print(f"\nBASELINE: luon doan 'rise' dat {sum(y) / n:.3f}; luon doan 'fall' dat {1 - sum(y) / n:.3f} "
          f"(tap can bang -> ~0.5; ket qua gan 0.5 nghia la model khong hon doan bua).")
    for v in vers:
        if pred[v].count(1) / n > 0.8 or pred[v].count(1) / n < 0.2:
            print(f"  [!] {v} thien lech: doan 'rise' {pred[v].count(1) / n:.0%} -> ACC co the chi phan anh thien lech.")
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"Da luu -> {a.out}")


if __name__ == "__main__":
    main()
