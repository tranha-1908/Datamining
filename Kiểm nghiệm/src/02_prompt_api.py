"""
02_prompt_api.py
================
Thanh vien 4 (Duong) - Prompt Engineering & Scripting
------------------------------------------------------
3 prompt templates theo Appendix A cua LLMFactor:
  A. Price only    (TimeTemplate)
  B. Price + Factor
  C. Full SKGP (Price + Factor + Relation)

Co co che cache JSON de khong phai goi lai API khi bi ngat.

Chay: python 02_prompt_api.py
"""

import json, os, hashlib, time
from openai import OpenAI

# ─── CAU HINH ──────────────────────────────────────────────────────────────
DATA_FILE   = os.path.join(os.path.dirname(__file__), "data", "samples_60.json")
CACHE_DIR   = os.path.join(os.path.dirname(__file__), "cache")
OUTPUT_DIR  = os.path.join(os.path.dirname(__file__), "results")

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
MODEL_DEFAULT    = "deepseek-chat"
TEMPERATURE      = 0
TOP_K            = 5          # so luong factor trich xuat

os.makedirs(CACHE_DIR,  exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

client = OpenAI(api_key=DEEPSEEK_API_KEY or "missing", base_url="https://api.deepseek.com")


# ═══════════════════════════════════════════════════════════════════════════
# CACHE HELPER
# ═══════════════════════════════════════════════════════════════════════════
def cache_key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]

def load_cache(key: str):
    path = os.path.join(CACHE_DIR, f"{key}.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def save_cache(key: str, data: dict):
    path = os.path.join(CACHE_DIR, f"{key}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════════════════
# CALL LLM (voi cache)
# ═══════════════════════════════════════════════════════════════════════════
def call_llm(prompt: str, model: str = MODEL_DEFAULT, temperature: float = TEMPERATURE) -> str:
    ck = cache_key(f"{model}|{temperature}|{prompt}")
    cached = load_cache(ck)
    if cached:
        return cached["response"]

    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}]
    )
    text = response.choices[0].message.content.strip()
    save_cache(ck, {"model": model, "prompt": prompt[:200], "response": text})
    return text


# ═══════════════════════════════════════════════════════════════════════════
# PROMPT TEMPLATES (Appendix A)
# ═══════════════════════════════════════════════════════════════════════════
def make_price_str(price_movement_5d: list[str]) -> str:
    """Chuyen list ['rose','fell',...] thanh chuoi mo ta."""
    parts = [f"Day {i+1}: stock price {m}" for i, m in enumerate(price_movement_5d)]
    return "\n".join(parts)


def prompt_A_price_only(sample: dict) -> str:
    """Ablation A: Chi co lich su gia (TimeTemplate)."""
    price_str = make_price_str(sample["price_movement_5d"])
    return f"""You are a financial analyst. Based solely on the stock price history, predict whether the stock price will rise or fall on the next trading day.

Stock: {sample["stock"]}
Date to predict: {sample["date"]}

Recent price movements (5 trading days before prediction date):
{price_str}

Answer with exactly one word: "rise" or "fall".
Then on a new line, briefly explain your reasoning in 1-2 sentences.

Format:
Prediction: [rise/fall]
Reasoning: [your reasoning]"""


def prompt_B_price_factor(sample: dict, factors: str) -> str:
    """Ablation B: Gia + Factor trich xuat tu tin tuc."""
    price_str = make_price_str(sample["price_movement_5d"])
    return f"""You are a financial analyst. Based on the stock price history and key factors extracted from recent news, predict whether the stock price will rise or fall on the next trading day.

Stock: {sample["stock"]}
Date to predict: {sample["date"]}

Recent price movements (5 trading days before prediction date):
{price_str}

Key factors extracted from recent news:
{factors}

Answer with exactly one word: "rise" or "fall".
Then on a new line, briefly explain your reasoning in 1-2 sentences.

Format:
Prediction: [rise/fall]
Reasoning: [your reasoning]"""


def prompt_C_full_skgp(sample: dict, factors: str, relation: str) -> str:
    """Ablation C: Full SKGP = Gia + Factor + Relation."""
    price_str = make_price_str(sample["price_movement_5d"])
    return f"""You are a financial analyst. Based on the stock price history, key factors from recent news, and market relationship knowledge, predict whether the stock price will rise or fall on the next trading day.

Stock: {sample["stock"]}
Date to predict: {sample["date"]}

Recent price movements (5 trading days before prediction date):
{price_str}

Key factors extracted from recent news:
{factors}

Market relationship context:
{relation}

Answer with exactly one word: "rise" or "fall".
Then on a new line, briefly explain your reasoning in 1-2 sentences.

Format:
Prediction: [rise/fall]
Reasoning: [your reasoning]"""


def prompt_factor_extraction(sample: dict, k: int = TOP_K) -> str:
    """FactorTemplate: Trich xuat top-k factor tu tin tuc."""
    return f"""You are a financial analyst assistant. Read the following news/tweets about stock {sample["stock"]} and extract the top {k} key factors that may influence the stock price movement.

News/Tweets:
{sample["news"]}

Extract exactly {k} key factors. Each factor should be a concise phrase (5-15 words) that directly relates to potential stock price impact.

Format your response as a numbered list:
1. [factor 1]
2. [factor 2]
...
{k}. [factor {k}]"""


def prompt_relation_extraction(sample: dict) -> str:
    """RelationTemplate: Trich xuat quan he cong ty (fill-in-the-blank)."""
    related = ", ".join(sample.get("matched_stocks", [])) if sample.get("matched_stocks") else "N/A"
    return f"""You are a financial knowledge expert. Describe the market relationship between {sample["stock"]} and related companies mentioned in recent news.

Primary stock: {sample["stock"]}
Related companies mentioned: {related}

In 2-3 sentences, describe:
1. What sector/industry is {sample["stock"]} in?
2. How might news about related companies ({related}) affect {sample["stock"]}?
3. Any known competitive or complementary relationship.

Be concise and factual."""


def prompt_sentiment_baseline(sample: dict) -> str:
    """Sentiment baseline: Cam xuc tin tuc → du doan."""
    return f"""Analyze the overall sentiment of the following news/tweets about stock {sample["stock"]}.

News/Tweets:
{sample["news"]}

Based on the sentiment, predict if the stock will rise or fall.
Answer with exactly one word: "rise" (if sentiment is positive/bullish) or "fall" (if sentiment is negative/bearish).

Format:
Prediction: [rise/fall]
Sentiment: [positive/negative/neutral]
Reasoning: [1-2 sentences]"""


# ═══════════════════════════════════════════════════════════════════════════
# PARSE PREDICTION
# ═══════════════════════════════════════════════════════════════════════════
def parse_prediction(response: str) -> int:
    """Chuyen phan hoi chua 'rise' hoac 'fall' thanh 1 hoac 0."""
    r = response.lower()
    for line in r.split("\n"):
        if "prediction:" in line:
            if "rise" in line:
                return 1
            if "fall" in line:
                return 0
    if "rise" in r:
        return 1
    if "fall" in r:
        return 0
    return -1   # khong xac dinh duoc


def parse_factors(response: str) -> str:
    """Trich xuat phan danh sach factor tu phan hoi."""
    lines = [l.strip() for l in response.strip().split("\n") if l.strip()]
    factors = [l for l in lines if l and (l[0].isdigit() or l.startswith("-"))]
    return "\n".join(factors) if factors else response.strip()


# ═══════════════════════════════════════════════════════════════════════════
# CHAY THU 5 MAU (test nhanh)
# ═══════════════════════════════════════════════════════════════════════════
def run_test(n: int = 5, model: str = MODEL_DEFAULT):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        samples = json.load(f)
    samples = samples[:n]

    print(f"\n=== CHAY THU {n} MAU | model={model} ===\n")
    results = []
    for i, s in enumerate(samples):
        print(f"--- Mau #{i} | {s['stock']} | {s['date']} | label={s['label']} ---")

        # Buoc 1: Trich xuat Factor
        fp = prompt_factor_extraction(s)
        factor_raw = call_llm(fp, model)
        factors = parse_factors(factor_raw)
        print(f"  [Factor] {factors[:120]}...")

        # Buoc 2: Trich xuat Relation
        rp = prompt_relation_extraction(s)
        relation = call_llm(rp, model)
        print(f"  [Relation] {relation[:100]}...")

        # Buoc 3a: Ablation A
        resp_a = call_llm(prompt_A_price_only(s), model)
        pred_a = parse_prediction(resp_a)

        # Buoc 3b: Ablation B
        resp_b = call_llm(prompt_B_price_factor(s, factors), model)
        pred_b = parse_prediction(resp_b)

        # Buoc 3c: Ablation C
        resp_c = call_llm(prompt_C_full_skgp(s, factors, relation), model)
        pred_c = parse_prediction(resp_c)

        # Sentinel baseline
        resp_s = call_llm(prompt_sentiment_baseline(s), model)
        pred_s = parse_prediction(resp_s)

        print(f"  A(Price only) pred={pred_a}  B(+Factor) pred={pred_b}  C(Full) pred={pred_c}  Sent pred={pred_s}  TRUE={s['label']}")
        results.append({
            "id": i, "stock": s["stock"], "date": s["date"], "label": s["label"],
            "pred_A": pred_a, "pred_B": pred_b, "pred_C": pred_c, "pred_S": pred_s,
            "factors": factors, "relation": relation,
            "reasoning_A": resp_a, "reasoning_B": resp_b, "reasoning_C": resp_c, "reasoning_S": resp_s,
        })
        time.sleep(0.2)

    out = os.path.join(OUTPUT_DIR, f"test_{n}samples_{model.replace('-','_')}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Da luu ket qua test -> {out}")

if __name__ == "__main__":
    run_test(n=5)
