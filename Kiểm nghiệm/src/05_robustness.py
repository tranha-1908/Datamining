"""
05_robustness.py  –  Thanh vien 5 (Khanh)
Kiem tra do on dinh: repeat / model comparison / k comparison / error analysis
Chay: python 05_robustness.py
"""
import json, os, glob, time
from skgp_core import (
    DATA_FILE, OUTPUT_DIR, call_llm,
    prompt_C_full_skgp, prompt_factor_extraction, prompt_relation_extraction,
    parse_prediction, parse_factors, MODEL_DEFAULT
)
from skgp_metrics import compute_metrics, print_table

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def find_latest() -> str:
    files = glob.glob(os.path.join(OUTPUT_DIR, "**", "all_results.json"), recursive=True)
    if not files: raise FileNotFoundError("Chay 03_run_experiments.py truoc!")
    return max(files, key=os.path.getmtime)

def load_data(n): 
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)[:n]

def dummy_record(label, pred_c):
    """Tao record don gian cho compute_metrics."""
    return {"label": label, "pred_A": -1, "pred_B": -1, "pred_C": pred_c, "pred_S": -1}

ROBUST = {}   # gom ket qua de luu file
ROBUST_FILE = os.path.join(OUTPUT_DIR, "robustness_results.json")

def save_robust():
    """Luu ngay sau moi check de khong mat ket qua khi bi ngat."""
    with open(ROBUST_FILE, "w", encoding="utf-8") as f:
        json.dump(ROBUST, f, ensure_ascii=False, indent=2)

# ─── 1. Repeat stability ──────────────────────────────────────────────────────
def check_repeat(n=20):
    print(f"\n[CHECK 1] Repeat stability  n={n}, temp=0")
    samples = load_data(n)
    changed, details = 0, []
    for s in samples:
        fp = prompt_factor_extraction(s)
        fac = parse_factors(call_llm(fp))
        rel = call_llm(prompt_relation_extraction(s))
        p   = prompt_C_full_skgp(s, fac, rel)
        r1  = parse_prediction(call_llm(p))                    # lan 1 (cache/lan chay chinh)
        r2  = parse_prediction(call_llm(p, use_cache=False))   # lan 2: goi API that, bo qua cache
        details.append({"stock": s["stock"], "date": s["date"], "run1": r1, "run2": r2})
        if r1 != r2:
            changed += 1
            print(f"  [!] THAY DOI: {s['stock']} {s['date']} r1={r1} r2={r2}")
    print(f"  -> On dinh: {n-changed}/{n}  Thay doi: {changed}/{n}")
    ROBUST["repeat"] = {"n": n, "stable": n - changed, "changed": changed, "details": details}

# ─── 2. Model comparison ─────────────────────────────────────────────────────
def compare_models(n=30):
    print(f"\n[CHECK 2] Model comparison  n={n}")
    samples = load_data(n)
    ROBUST["models"] = {}
    for model in ["deepseek-chat", "deepseek-reasoner"]:
        recs = []
        try:
            for j, s in enumerate(samples, 1):
                fac  = parse_factors(call_llm(prompt_factor_extraction(s), model))
                rel  = call_llm(prompt_relation_extraction(s), model)
                pred = parse_prediction(call_llm(prompt_C_full_skgp(s, fac, rel), model))
                recs.append(dummy_record(s["label"], pred))
                print(f"    [{model}] {j}/{n} {s['stock']} pred={pred} label={s['label']}", flush=True)
                time.sleep(0.1)
        except Exception as e:
            print(f"  [!] Loi khi chay {model}: {e}")
            ROBUST["models"][model] = {"error": str(e)}
            continue
        m = compute_metrics(recs)["C (Full SKGP)"]
        ROBUST["models"][model] = m
        print(f"  [{model}]")
        print_table({"C (Full SKGP)": m})

# ─── 3. k comparison ─────────────────────────────────────────────────────────
def compare_k(n=20):
    print(f"\n[CHECK 3] Factor count k=3 vs k=5  n={n}")
    samples = load_data(n)
    ROBUST["k"] = {}
    for k in [3, 5]:
        recs = []
        for s in samples:
            fac  = parse_factors(call_llm(prompt_factor_extraction(s, k=k)))
            rel  = call_llm(prompt_relation_extraction(s))
            pred = parse_prediction(call_llm(prompt_C_full_skgp(s, fac, rel)))
            recs.append(dummy_record(s["label"], pred))
        m = compute_metrics(recs)["C (Full SKGP)"]
        ROBUST["k"][f"k={k}"] = m
        print(f"  [k={k}]")
        print_table({"C (Full SKGP)": m})

# ─── 4. Error analysis ───────────────────────────────────────────────────────
def error_analysis(top=15):
    print(f"\n[CHECK 4] Error analysis (Full SKGP C)")
    rf = find_latest()
    with open(rf, "r", encoding="utf-8") as f:
        results = json.load(f)
    errors = [r for r in results if r.get("pred_C") != r["label"] and r.get("pred_C",-1) != -1]
    print(f"  Mau sai: {len(errors)}/{len(results)}")
    print(f"\n  {'#':>3}  {'Stock':<6} {'Date':<12} {'Label':>6} {'Pred':>6}")
    print("  " + "-"*38)
    for r in errors[:top]:
        print(f"  {r['id']:>3}  {r['stock']:<6} {r['date']:<12} {r['label']:>6} {r.get('pred_C','?'):>6}")
        print(f"       Factors: {r.get('factors','')[:80]}...")
    out = os.path.join(os.path.dirname(rf), "error_analysis.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)
    print(f"\n  [OK] Chi tiet loi -> {out}")
    ROBUST["errors"] = {"n_wrong": len(errors), "n_total": len(results), "file": out}

if __name__ == "__main__":
    check_repeat(n=20);  save_robust()
    compare_k(n=20);     save_robust()
    error_analysis();    save_robust()
    compare_models(n=30); save_robust()   # deepseek-chat vs deepseek-reasoner; neu loi se ghi lai va bo qua
    print(f"\n[OK] Robustness checks xong -> {ROBUST_FILE}")
