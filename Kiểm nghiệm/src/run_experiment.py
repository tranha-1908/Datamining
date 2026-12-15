"""
run_experiment.py - Chay 3 phien ban prompt (A, B, C) cua LLMFactor/SKGP tren samples_N.json.

  A: Price only            (chi TimeTemplate + PriceTemplate)
  B: Price + Factor        (them Factor trich tu tin tuc)
  C: Price + Factor + Relation (Full SKGP)

Template lay tu Appendix A, Table 5 cua bai. Co 2 diem THEM so voi bai (de parse duoc ket qua),
ap dung dong deu cho ca A/B/C nen ablation van cong bang:
  - Step 2: them yeu cau liet ke ngan gon, moi dong 1 factor.
  - Step 3: them dong yeu cau tra loi dung format "Prediction: rise|fall" + "Reason: ...".

Relation va Factor chi goi 1 lan / mau, B va C dung CHUNG bo factor.
Moi loi goi LLM duoc cache (khoa = hash cua model + temperature + prompt) vao file .jsonl,
chay lai se khong ton tien va co the tiep tuc khi bi ngat giua chung.

Cach dung:
  set OPENAI_API_KEY=sk-...                      (Windows cmd)
  python run_experiment.py --input samples_60.json --limit 5          (test 5 mau)
  python run_experiment.py --input samples_60.json                    (chay het)
  python run_experiment.py --input samples_60.json --mock --limit 5   (thu pipeline, khong goi API)
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time

# ----------------------------- Templates (Appendix A, Table 5) -----------------------------
RELATION_T = ("Please fill in the blank and return a complete sentence: "
              "{target} and {match} are most likely in a ___ relationship.")

FACTOR_T = ("Please extract the top {k} factors that may affect the stock price of {target} "
            "from the following news. List them concisely, one per line.\n\n{news}")

PRICE_HEAD = ("Based on the following information, please judge the direction of the stock price "
              "from rise/fall, fill in the blank and give reasons.")
FACTOR_LINE = "These are the main factors that may affect this stock's price recently: {factor}"
RELATION_LINE = ("These are the connections between the companies that have appeared in the news: "
                 "{relation}")
FORMAT_HINT = ("Answer in exactly this format:\n"
               "Prediction: rise or fall\n"
               "Reason: one or two sentences.")


def time_block(s):
    return "\n".join(
        f"On {d}, the stock price of {s['stock']} {m}."
        for d, m in zip(s["window_dates"], s["price_movement_5d"]))


def price_prompt(s, factor=None, relation=None):
    parts = [PRICE_HEAD]
    if factor:
        parts.append(FACTOR_LINE.format(factor=factor))
    if relation:
        parts.append(RELATION_LINE.format(relation=relation))
    parts.append(time_block(s))
    parts.append(f"On {s['date']}, the stock price of {s['stock']} will ___.")
    parts.append(FORMAT_HINT)
    return "\n".join(parts)


# ----------------------------- LLM + cache -----------------------------
class LLM:
    def __init__(self, model, temperature, cache_path, mock=False):
        self.model, self.temperature, self.mock = model, temperature, mock
        self.cache_path = cache_path
        self.cache = {}
        self.calls = 0
        self.hits = 0
        self.client = None
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        self.cache[r["key"]] = r["text"]
                    except (json.JSONDecodeError, KeyError):
                        pass
        print(f"[cache] da nap {len(self.cache)} ket qua tu {cache_path}")

    def _key(self, prompt):
        blob = json.dumps({"m": self.model, "t": self.temperature, "p": prompt},
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def _call_api(self, prompt):
        if self.client is None:
            try:
                from openai import OpenAI
            except ImportError:
                sys.exit("Chua cai openai. Chay: python -m pip install openai")
            if (not os.environ.get("AZURE_OPENAI_ENDPOINT")
                    and not os.environ.get("OPENAI_API_KEY")):
                sys.exit("Chua dat OPENAI_API_KEY. Windows cmd: set OPENAI_API_KEY=sk-...")
            endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
            if endpoint:  # Azure OpenAI that: --model = ten DEPLOYMENT
                from openai import AzureOpenAI
                key = os.environ.get("AZURE_OPENAI_API_KEY")
                if not key:
                    sys.exit("Chua dat AZURE_OPENAI_API_KEY")
                self.client = AzureOpenAI(
                    azure_endpoint=endpoint, api_key=key,
                    api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"))
            else:  # OpenAI hoac cong tuong thich OpenAI (OPENAI_BASE_URL neu co)
                self.client = OpenAI()
        for attempt in range(5):
            try:
                r = self.client.chat.completions.create(
                    model=self.model, temperature=self.temperature,
                    messages=[{"role": "user", "content": prompt}])
                return r.choices[0].message.content or ""
            except Exception as e:  # rate limit, mang, ...
                wait = 2 ** attempt
                print(f"  [loi API] {type(e).__name__}: {e} -> thu lai sau {wait}s")
                time.sleep(wait)
        sys.exit("Goi API that bai 5 lan. Kiem tra key/so du/mang roi chay lai (cache van con).")

    def _call_mock(self, prompt):
        h = int(hashlib.sha256(prompt.encode()).hexdigest(), 16)
        if "most likely in a ___ relationship" in prompt:
            m = re.search(r"sentence: (\S+) and (\S+) are", prompt)
            return f"{m.group(1)} and {m.group(2)} are most likely in a competitive relationship."
        if "Please extract the top" in prompt:
            return "1. Product launch news\n2. Analyst upgrade\n3. Market sentiment"
        return f"Prediction: {'rise' if h % 2 else 'fall'}\nReason: mock response."

    def ask(self, prompt):
        key = self._key(prompt)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        text = self._call_mock(prompt) if self.mock else self._call_api(prompt)
        self.cache[key] = text
        with open(self.cache_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "text": text}, ensure_ascii=False) + "\n")
        self.calls += 1
        return text


# ----------------------------- Pipeline -----------------------------
def parse_pred(text):
    """Tra ve 1 (rise), 0 (fall) hoac None neu khong parse duoc."""
    m = (re.search(r"prediction\s*[:：]\s*\**\s*(rise|fall)", text, re.I)
         or re.search(r"will\s+(rise|fall)", text, re.I))
    if not m:
        return None
    return 1 if m.group(1).lower() == "rise" else 0


def run_sample(llm, s, k):
    # Step 1: Relation (chi khi co ma khac duoc nhac trong tin)
    rel_sentences = []
    for match in s.get("matched_stocks", []):
        rel_sentences.append(llm.ask(RELATION_T.format(target=s["stock"], match=match)).strip())
    relation = " ".join(rel_sentences) if rel_sentences else None

    # Step 2: Factor
    news = s["news"].replace(" || ", "\n")
    factor = llm.ask(FACTOR_T.format(k=k, target=s["stock"], news=news)).strip()

    # Step 3: du doan cho 3 phien ban
    prompts = {
        "A": price_prompt(s),
        "B": price_prompt(s, factor=factor),
        "C": price_prompt(s, factor=factor, relation=relation),
    }
    out = {"stock": s["stock"], "date": s["date"], "label": s["label"],
           "relation": relation, "factors": factor}
    for v, p in prompts.items():
        raw = llm.ask(p)
        out[v] = {"raw": raw, "pred": parse_pred(raw)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="samples_60.json")
    ap.add_argument("--output", default="results.json")
    ap.add_argument("--cache", default="llm_cache.jsonl")
    ap.add_argument("--model", default="gpt-4o-mini")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--limit", type=int, default=None, help="Chi chay N mau dau (de test)")
    ap.add_argument("--mock", action="store_true", help="Khong goi API, dung phan hoi gia")
    args = ap.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        samples = json.load(f)
    if args.limit:
        samples = samples[:args.limit]

    llm = LLM(args.model, args.temperature, args.cache, args.mock)
    results = []
    try:
        for i, s in enumerate(samples, 1):
            results.append(run_sample(llm, s, args.k))
            print(f"[{i}/{len(samples)}] {s['stock']} {s['date']}  "
                  f"(goi API moi: {llm.calls}, cache hit: {llm.hits})")
    except KeyboardInterrupt:
        print("\nBi ngat - luu ket qua da chay duoc. Chay lai de tiep tuc (cache van con).")
    finally:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"Da luu {len(results)} mau -> {args.output}")


if __name__ == "__main__":
    main()
