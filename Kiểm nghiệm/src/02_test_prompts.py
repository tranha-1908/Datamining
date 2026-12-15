"""
02_test_prompts.py  –  Thanh vien 4 (Duong)
Prompt Engineering: Test nhanh 5 mau, kiem tra prompt + cache
Chay: python 02_test_prompts.py
"""
import json, os, time
from skgp_core import (
    DATA_FILE, call_llm,
    prompt_A_price_only, prompt_B_price_factor, prompt_C_full_skgp,
    prompt_factor_extraction, prompt_relation_extraction, prompt_sentiment_baseline,
    parse_prediction, parse_factors, MODEL_DEFAULT, OUTPUT_DIR
)

def run_test(n: int = 5, model: str = MODEL_DEFAULT):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        samples = json.load(f)[:n]

    print(f"\n=== TEST {n} MAU | model={model} ===")
    results = []
    for i, s in enumerate(samples):
        print(f"\n--- [{i}] {s['stock']} | {s['date']} | label={s['label']} ---")

        factor_raw = call_llm(prompt_factor_extraction(s), model)
        factors    = parse_factors(factor_raw)
        print(f"  Factors: {factors[:100]}...")

        relation = call_llm(prompt_relation_extraction(s), model)
        print(f"  Relation: {relation[:80]}...")

        resp_a = call_llm(prompt_A_price_only(s), model)
        resp_b = call_llm(prompt_B_price_factor(s, factors), model)
        resp_c = call_llm(prompt_C_full_skgp(s, factors, relation), model)
        resp_s = call_llm(prompt_sentiment_baseline(s), model)

        pa, pb, pc, ps = map(parse_prediction, [resp_a, resp_b, resp_c, resp_s])
        lbl = s["label"]
        print(f"  A={pa}({'OK' if pa==lbl else 'X'}) "
              f"B={pb}({'OK' if pb==lbl else 'X'}) "
              f"C={pc}({'OK' if pc==lbl else 'X'}) "
              f"S={ps}({'OK' if ps==lbl else 'X'})  TRUE={lbl}")

        results.append({
            "id": i, "stock": s["stock"], "date": s["date"], "label": lbl,
            "pred_A": pa, "pred_B": pb, "pred_C": pc, "pred_S": ps,
            "factors": factors, "relation": relation,
            "raw_A": resp_a, "raw_B": resp_b, "raw_C": resp_c, "raw_S": resp_s,
        })
        time.sleep(0.1)

    out = os.path.join(OUTPUT_DIR, f"test_{n}_{model.replace('-','_')}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Luu ket qua test -> {out}")

if __name__ == "__main__":
    run_test(n=5)
