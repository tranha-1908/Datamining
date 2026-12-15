"""
skgp_core.py
============
Core module: prompt templates, LLM caller, cache, parsers.
Import module nay tu cac script khac.
"""

import json, os, sys, hashlib, time
from openai import OpenAI

# Tranh UnicodeEncodeError khi in emoji (tweet) tren console Windows (cp1252)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

# ─── CONFIG ──────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_FILE   = os.path.join(BASE_DIR, "data", "samples_60.json")
CACHE_DIR   = os.path.join(BASE_DIR, "cache")
OUTPUT_DIR  = os.path.join(BASE_DIR, "results")

# DeepSeek dung API tuong thich OpenAI -> chi can doi base_url + model
DEEPSEEK_API_KEY  = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
MODEL_DEFAULT     = "deepseek-chat"
TEMPERATURE       = 0
TOP_K             = 5

if not DEEPSEEK_API_KEY:
    print("[CANH BAO] Chua dat bien moi truong DEEPSEEK_API_KEY - goi API se loi "
          "(chi doc duoc ket qua da co trong cache).")

os.makedirs(CACHE_DIR,  exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

client = OpenAI(api_key=DEEPSEEK_API_KEY or "missing", base_url=DEEPSEEK_BASE_URL)


# ═══════════════════════════════════════════════════════════════════════════
# CACHE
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
# LLM CALLER (voi cache)
# ═══════════════════════════════════════════════════════════════════════════
def call_llm(prompt: str, model: str = MODEL_DEFAULT,
             temperature: float = TEMPERATURE, use_cache: bool = True) -> str:
    """use_cache=False: goi API that (khong doc/ghi cache) - dung cho repeat check."""
    ck = cache_key(f"{model}|{temperature}|{prompt}")
    if use_cache:
        cached = load_cache(ck)
        if cached:
            return cached["response"]

    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}]
    )
    text = response.choices[0].message.content.strip()
    if use_cache:
        save_cache(ck, {"model": model, "prompt": prompt[:200], "response": text})
    return text


# ═══════════════════════════════════════════════════════════════════════════
# PROMPT TEMPLATES (Appendix A – LLMFactor paper)
# ═══════════════════════════════════════════════════════════════════════════
def make_price_str(price_movement_5d: list) -> str:
    return "\n".join(
        f"Day {i+1}: stock price {m}"
        for i, m in enumerate(price_movement_5d)
    )


def prompt_A_price_only(sample: dict) -> str:
    """Ablation A – TimeTemplate: chi dung lich su gia."""
    price_str = make_price_str(sample["price_movement_5d"])
    return (
        f"You are a financial analyst. Based solely on the stock price history, "
        f"predict whether the stock price will rise or fall on the next trading day.\n\n"
        f"Stock: {sample['stock']}\n"
        f"Date to predict: {sample['date']}\n\n"
        f"Recent price movements (5 trading days before prediction date):\n{price_str}\n\n"
        f"Answer with exactly one word: \"rise\" or \"fall\".\n"
        f"Then on a new line, briefly explain your reasoning in 1-2 sentences.\n\n"
        f"Format:\nPrediction: [rise/fall]\nReasoning: [your reasoning]"
    )


def prompt_B_price_factor(sample: dict, factors: str) -> str:
    """Ablation B – Gia + Factor."""
    price_str = make_price_str(sample["price_movement_5d"])
    return (
        f"You are a financial analyst. Based on the stock price history and key factors "
        f"extracted from recent news, predict whether the stock price will rise or fall.\n\n"
        f"Stock: {sample['stock']}\n"
        f"Date to predict: {sample['date']}\n\n"
        f"Recent price movements (5 trading days before prediction date):\n{price_str}\n\n"
        f"Key factors extracted from recent news:\n{factors}\n\n"
        f"Answer with exactly one word: \"rise\" or \"fall\".\n"
        f"Then on a new line, briefly explain your reasoning in 1-2 sentences.\n\n"
        f"Format:\nPrediction: [rise/fall]\nReasoning: [your reasoning]"
    )


def prompt_C_full_skgp(sample: dict, factors: str, relation: str) -> str:
    """Ablation C – Full SKGP: Gia + Factor + Relation."""
    price_str = make_price_str(sample["price_movement_5d"])
    return (
        f"You are a financial analyst. Based on the stock price history, key factors "
        f"from recent news, and market relationship knowledge, predict whether the stock "
        f"price will rise or fall on the next trading day.\n\n"
        f"Stock: {sample['stock']}\n"
        f"Date to predict: {sample['date']}\n\n"
        f"Recent price movements (5 trading days before prediction date):\n{price_str}\n\n"
        f"Key factors extracted from recent news:\n{factors}\n\n"
        f"Market relationship context:\n{relation}\n\n"
        f"Answer with exactly one word: \"rise\" or \"fall\".\n"
        f"Then on a new line, briefly explain your reasoning in 1-2 sentences.\n\n"
        f"Format:\nPrediction: [rise/fall]\nReasoning: [your reasoning]"
    )


def prompt_factor_extraction(sample: dict, k: int = TOP_K) -> str:
    """FactorTemplate – trich xuat top-k factor tu tin tuc."""
    return (
        f"You are a financial analyst assistant. Read the following news/tweets about "
        f"stock {sample['stock']} and extract the top {k} key factors that may influence "
        f"the stock price movement.\n\n"
        f"News/Tweets:\n{sample['news']}\n\n"
        f"Extract exactly {k} key factors. Each factor should be a concise phrase (5-15 words) "
        f"that directly relates to potential stock price impact.\n\n"
        f"Format your response as a numbered list:\n"
        + "\n".join(f"{i}. [factor {i}]" for i in range(1, k+1))
    )


def prompt_relation_extraction(sample: dict) -> str:
    """RelationTemplate – mo ta quan he cong ty (fill-in-the-blank)."""
    related = (", ".join(sample.get("matched_stocks", []))
               if sample.get("matched_stocks") else "N/A")
    return (
        f"You are a financial knowledge expert. Describe the market relationship between "
        f"{sample['stock']} and related companies mentioned in recent news.\n\n"
        f"Primary stock: {sample['stock']}\n"
        f"Related companies mentioned: {related}\n\n"
        f"In 2-3 sentences, describe:\n"
        f"1. What sector/industry is {sample['stock']} in?\n"
        f"2. How might news about related companies ({related}) affect {sample['stock']}?\n"
        f"3. Any known competitive or complementary relationship.\n\n"
        f"Be concise and factual."
    )


def prompt_sentiment_baseline(sample: dict) -> str:
    """Sentiment baseline – cam xuc tin tuc -> du doan."""
    return (
        f"Analyze the overall sentiment of the following news/tweets about "
        f"stock {sample['stock']}.\n\n"
        f"News/Tweets:\n{sample['news']}\n\n"
        f"Based on the sentiment, predict if the stock will rise or fall.\n"
        f"Answer with exactly one word: \"rise\" (positive/bullish) or \"fall\" (negative/bearish).\n\n"
        f"Format:\nPrediction: [rise/fall]\nSentiment: [positive/negative/neutral]\nReasoning: [1-2 sentences]"
    )


# ═══════════════════════════════════════════════════════════════════════════
# PARSERS
# ═══════════════════════════════════════════════════════════════════════════
def parse_prediction(response: str) -> int:
    """Trich xuat 'rise'->1 / 'fall'->0 / -1 (khong xac dinh) tu phan hoi LLM."""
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
    return -1


def parse_factors(response: str) -> str:
    """Trich xuat phan danh sach factor."""
    lines   = [l.strip() for l in response.strip().split("\n") if l.strip()]
    factors = [l for l in lines if l and (l[0].isdigit() or l.startswith("-"))]
    return "\n".join(factors) if factors else response.strip()
