"""
03_run_experiments.py  –  Thanh vien 5 (Khanh)
Chay batch 60 mau x 4 phien ban (A, B, C, Sentiment) + luu log chi tiet
Chay: python 03_run_experiments.py [--model gpt-4o-mini] [--k 5] [--n 60]
"""
import json, os, argparse, time
from datetime import datetime
from skgp_core import (
    DATA_FILE, OUTPUT_DIR, call_llm,
    prompt_A_price_only, prompt_B_price_factor, prompt_C_full_skgp,
    prompt_factor_extraction, prompt_relation_extraction, prompt_sentiment_baseline,
    parse_prediction, parse_factors,
    MODEL_DEFAULT, TEMPERATURE, TOP_K
)

def run_all(n: int = 60, model: str = MODEL_DEFAULT, k: int = TOP_K):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        samples = json.load(f)[:n]

    ts      = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(OUTPUT_DIR, f"run_{ts}_{model.replace('-','_')}_k{k}")
    os.makedirs(run_dir, exist_ok=True)

    print(f"\n=== CHAY {n} MAU | model={model} | k={k} | temp={TEMPERATURE} ===")
    print(f"    Output: {run_dir}\n")

    all_results = []
    for i, s in enumerate(samples):
        print(f"[{i+1:03d}/{n}] {s['stock']} | {s['date']} | label={s['label']}", end="  ")

        factor_raw = call_llm(prompt_factor_extraction(s, k=k), model)
        factors    = parse_factors(factor_raw)
        relation   = call_llm(prompt_relation_extraction(s), model)

        resp_a = call_llm(prompt_A_price_only(s), model)
        resp_b = call_llm(prompt_B_price_factor(s, factors), model)
        resp_c = call_llm(prompt_C_full_skgp(s, factors, relation), model)
        resp_s = call_llm(prompt_sentiment_baseline(s), model)

        pa, pb, pc, ps = map(parse_prediction, [resp_a, resp_b, resp_c, resp_s])
        ok = lambda p: "OK" if p == s["label"] else "X "
        print(f"A={pa}({ok(pa)}) B={pb}({ok(pb)}) C={pc}({ok(pc)}) S={ps}({ok(ps)})")

        record = {
            "id":               i,
            "stock":            s["stock"],
            "date":             s["date"],
            "label":            s["label"],
            "price_movement_5d": s["price_movement_5d"],
            "news":             s["news"],
            "factors":          factors,
            "relation":         relation,
            "pred_A":           pa,
            "pred_B":           pb,
            "pred_C":           pc,
            "pred_S":           ps,
            "raw_A":            resp_a,
            "raw_B":            resp_b,
            "raw_C":            resp_c,
            "raw_S":            resp_s,
        }
        all_results.append(record)

        # Luu tung record ngay de khong mat du lieu khi bi ngat
        with open(os.path.join(run_dir, f"sample_{i:03d}.json"), "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        time.sleep(0.1)

    out = os.path.join(run_dir, "all_results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Xong {n} mau -> {out}")
    return all_results, run_dir

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--k",     type=int, default=TOP_K)
    ap.add_argument("--n",     type=int, default=60)
    a = ap.parse_args()
    run_all(n=a.n, model=a.model, k=a.k)
