"""
run_skgp.py - Chay thuc nghiem lan 2 tren final_dataset_balanced/ (schema trong README).

Cac phien ban:
  A: Direct   - gia 5 phien + tin, hoi thang rise/fall
  B: CoT      - nhu A nhung yeu cau suy luan tung buoc truoc khi ket luan
  C: SKGP     - Buoc 1 Factor (cho phep rong/NONE, toi da k) -> Buoc 2 Relation (nhan ma + noi dung tin)
                -> Buoc 3 Du doan (chi thay gia + factor + relation, nhu bai)
  S: An danh  - nhu C nhung tren van ban/chuoi gia da an danh (xem text_utils.py)
  F: (tuy chon) Factor-only - nhu C nhung bo Relation o Buoc 3; dung lai Buoc 1 cua C
                 -> tach rieng dong gop cua Factor va Relation.

Moi lan goi LLM duoc cache (khoa = model + temperature + max_tokens + prompt).
Chay lai se khong ton tien; bi ngat giua chung thi chay lai dung lenh cu.

Dry-run (2-3 mau, ghi toan bo prompt/ket qua ra dryrun_log.txt):
  python run_skgp.py --dir final_dataset_balanced --model "Llama-3.3-70B-Instruct" --dry_run 3

Chay chinh thuc:
  python run_skgp.py --dir final_dataset_balanced --model "Llama-3.3-70B-Instruct" --output results_skgp.json

Thu pipeline khong ton tien: them --mock
"""
import argparse
import glob
import hashlib
import json
import os
import random
import re
import sys
import threading
import time

from text_utils import (RELATED, TARGET, find_cashtags, norm_stock, prepare_text,
                        strip_cashtags)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def g(d, *keys, default=None):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d


# ============================ LLM + cache ============================
class LLM:
    def __init__(self, model, temperature, max_tokens, cache_path, mock=False, log_path=None):
        self.model, self.temperature, self.max_tokens, self.mock = model, temperature, max_tokens, mock
        self.cache_path, self.log_path = cache_path, log_path
        self.cache, self.new, self.hits, self.used = {}, [], 0, []
        self.client = None
        self.lock = threading.Lock()
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        if not (r.get("text") or "").strip():
                            continue  # phan hoi RONG (model het token khi suy luan) -> bo qua, se goi lai
                        self.cache[r["key"]] = r
                    except (json.JSONDecodeError, KeyError):
                        pass
        print(f"[cache] da nap {len(self.cache)} ket qua tu {cache_path}")
        if log_path:
            open(log_path, "w", encoding="utf-8").close()

    def _key(self, prompt):
        d = {"m": self.model, "t": self.temperature, "mt": self.max_tokens, "p": prompt}
        if getattr(self, "extra", None):
            d["x"] = self.extra
        blob = json.dumps(d, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def _call_api(self, prompt):
        with self.lock:
            if self.client is None:
                try:
                    from openai import OpenAI
                except ImportError:
                    sys.exit("Chua cai openai. Chay: python -m pip install openai")
                if not os.environ.get("OPENAI_API_KEY"):
                    sys.exit("Chua dat OPENAI_API_KEY (va OPENAI_BASE_URL neu dung FPT).")
                self.client = OpenAI()
        budget, pt_sum, ct_sum = self.max_tokens, 0, 0
        for attempt in range(5):
            try:
                r = self.client.chat.completions.create(
                    model=self.model, temperature=self.temperature, max_tokens=budget,
                    messages=[{"role": "user", "content": prompt}],
                    **({"extra_body": self.extra} if getattr(self, "extra", None) else {}))
                u = getattr(r, "usage", None)
                pt_sum += getattr(u, "prompt_tokens", 0) or 0
                ct_sum += getattr(u, "completion_tokens", 0) or 0
                text = r.choices[0].message.content or ""
                cut = getattr(r.choices[0], "finish_reason", None) == "length"
                if (not text.strip() or cut) and budget < self.max_tokens * 4:
                    # Rong hoac BI CAT (het token khi suy luan/tra loi) -> thu lai voi ngan sach gap doi
                    budget *= 2
                    print(f"  [phan hoi {'bi cat' if text.strip() else 'rong'}] thu lai voi max_tokens={budget}")
                    continue
                return text, pt_sum, ct_sum
            except Exception as e:
                code = getattr(e, "status_code", None)
                if code in (400, 401, 402, 403, 404):
                    sys.exit(f"\nLoi API {code}: {e}\n"
                             "401=sai key | 402=het so du | 403=key chua duoc cap model | "
                             "404=sai ten model/base URL | 400=yeu cau khong hop le")
                wait = 2 ** attempt
                print(f"  [loi API] {type(e).__name__}: {e} -> thu lai sau {wait}s")
                time.sleep(wait)
        sys.exit("Goi API that bai 5 lan. Kiem tra mang/so du roi chay lai (cache van con).")

    def _call_mock(self, prompt):
        h = int(hashlib.sha256(prompt.encode()).hexdigest(), 16)
        if '{"factors":' in prompt:
            text = json.dumps({"factors": ["Mock earnings beat", "Mock analyst upgrade"] if h % 3 else []})
        elif '{"relations":' in prompt:
            text = json.dumps({"relations": "Mock: peer in same sector." if h % 4 else "NONE"})
        elif '"reasoning"' in prompt:
            text = json.dumps({"reasoning": "Mock step by step.", "prediction": "rise" if h % 2 else "fall"})
        else:
            text = json.dumps({"prediction": "rise" if h % 2 else "fall", "reason": "Mock."})
        return text, len(prompt) // 4, len(text) // 4

    def ask(self, prompt, tag=""):
        key = self._key(prompt)
        with self.lock:
            rec = self.cache.get(key)
            if rec is not None:
                self.hits += 1
        if rec is None:
            t0 = time.time()
            text, pt, ct = self._call_mock(prompt) if self.mock else self._call_api(prompt)
            rec = {"key": key, "text": text, "pt": pt, "ct": ct, "lat": round(time.time() - t0, 2)}
            with self.lock:
                self.cache[key] = rec
                self.new.append(rec)
                with open(self.cache_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with self.lock:
            self.used.append(rec)
            if self.log_path:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(f"\n{'#' * 78}\n# {tag}  (tokens vao/ra: {rec.get('pt')}/{rec.get('ct')}, "
                            f"{rec.get('lat')}s)\n{'#' * 78}\n--- PROMPT ---\n{prompt}\n--- RESPONSE ---\n{rec['text']}\n")
        return rec["text"]


# ============================ Parse ============================
def parse_json(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.M).strip()
    cands = [t]
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        cands.append(m.group(0))
    for cand in cands:
        try:
            return json.loads(cand)
        except Exception:
            pass
    return None


def parse_pred(text, obj):
    """1 = rise, 0 = fall, None = khong parse duoc."""
    if isinstance(obj, dict):
        p = str(obj.get("prediction", "")).strip().lower()
        if p in ("rise", "fall"):
            return 1 if p == "rise" else 0
    m = re.search(r'"?prediction"?\s*[:=]\s*"?\s*(rise|fall)', text, re.I)
    if m:
        return 1 if m.group(1).lower() == "rise" else 0
    return None


def parse_factors(raw):
    obj = parse_json(raw)
    if isinstance(obj, dict) and "factors" in obj:
        v = obj["factors"]
        if isinstance(v, str):
            v = [] if v.strip().upper() == "NONE" else [v]
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip() and str(x).strip().upper() != "NONE"], True
    if raw.strip().upper().startswith("NONE"):
        return [], True
    return [], False


def parse_relations(raw):
    obj = parse_json(raw)
    if isinstance(obj, dict) and "relations" in obj:
        v = str(obj["relations"]).strip()
        return ("" if v.upper() == "NONE" else v), True
    if raw.strip().upper().startswith("NONE"):
        return "", True
    return raw.strip()[:400], False


# ============================ Prompts ============================
def prompt_A(c):
    return (f"You are a financial analyst. Based on the information below, predict whether the stock price "
            f"of {c['T']} will rise or fall on {c['tdate']}.\n\n"
            f"Recent price movements:\n{c['price']}\n\n"
            f"News and posts published since the previous market close:\n{c['news']}\n\n"
            'You must choose exactly one of rise or fall. Answer in JSON only: '
            '{"prediction": "rise" or "fall", "reason": "<one sentence>"}')


def prompt_P(c):
    """Phien ban P = CHI GIA (khong tin tuc): dung nhu 'Price only' cua bai bao (kiem tra H1 dung nghia)."""
    return (f"You are a financial analyst. Based only on the recent price movements below, predict whether the "
            f"stock price of {c['T']} will rise or fall on {c['tdate']}.\n\n"
            f"Recent price movements:\n{c['price']}\n\n"
            'You must choose exactly one of rise or fall. Answer in JSON only: '
            '{"prediction": "rise" or "fall", "reason": "<one sentence>"}')


def prompt_B(c):
    return (f"You are a financial analyst. Based on the information below, predict whether the stock price "
            f"of {c['T']} will rise or fall on {c['tdate']}.\n\n"
            f"Recent price movements:\n{c['price']}\n\n"
            f"News and posts published since the previous market close:\n{c['news']}\n\n"
            "Think step by step: (1) describe the recent price pattern, (2) assess what the news and posts "
            "imply and how reliable they are, (3) weigh both and decide. Keep the reasoning under 150 words. "
            "You must choose exactly one of rise or fall. Answer in JSON only: "
            '{"reasoning": "<step by step reasoning>", "prediction": "rise" or "fall"}')


def prompt_factor(c, k):
    return (f"You are a financial analyst. Read the material below about {c['T']} and extract the factors that "
            f"could affect the stock price of {c['T']}.\n\n"
            "Rules:\n"
            f"- Return at most {k} factors. Return fewer if the material contains fewer real factors.\n"
            "- Keep only factors based on substantive information: earnings or financial results, guidance, "
            "M&A, analyst rating or price target changes, legal or regulatory events, product or business news, "
            "or macro events with a clear link to the company.\n"
            "- Ignore watchlists, lists of tickers, simple mentions of a ticker, generic technical-indicator "
            "chatter, price quotes, and metadata.\n"
            "- If there is no substantive factor, return an empty list.\n"
            "- Each factor must be a short phrase (under 15 words) based only on the material. "
            "Do not add facts that are not in the material.\n\n"
            f"Material:\n{c['news']}\n\n"
            'Answer in JSON only: {"factors": ["...", "..."]}')


def prompt_relation(c, factors):
    f = "; ".join(factors) if factors else "none identified"
    return (f"You are a financial analyst. Using the material below, describe how {c['T']} relates to the other "
            "companies mentioned and to its sector.\n"
            f"Sector of {c['T']}: {c['sector']}.\n"
            f"Other companies detected in the material: {c['related_str']}.\n\n"
            "1. For each other company X that is clearly named or detected, fill in the blank: "
            f"\"{c['T']} and X are most likely in a ___ relationship\" "
            "(for example competitor, supplier, customer, partner, same-sector peer, unrelated), but only if the "
            "material supports it; otherwise write 'not stated'. "
            "Skip this step if no other company is named or detected.\n"
            f"2. Always finish with one sentence on the sector context and what it implies for the valuation "
            f"or outlook of {c['T']} (for example sector-wide sentiment, interest-rate or demand sensitivity, "
            "or a peer's results). Use ONLY information stated in the material: do not use outside "
            "knowledge about the companies and do not invent facts, numbers or events. If the material gives "
            "no basis for a relation or a sector statement, say 'not stated in the material'.\n\n"
            f"Material:\n{c['news']}\n\n"
            f"Factors already extracted: {f}\n\n"
            'Answer in JSON only: {"relations": "<short text, at most 3 sentences>"}')


def prompt_final(c, factors, relations, use_relations=True, include_news=False):
    parts = ["Based on the following information, please judge the direction of the stock price from "
             "rise/fall, fill in the blank and give reasons."]
    parts.append("Key factors that may affect the stock price recently: "
                 + ("; ".join(factors) if factors else "none identified"))
    if use_relations:
        parts.append("Relations between the companies in the news and the sector context: "
                     + (relations if relations else "none identified"))
    if include_news:
        parts.append(f"News and posts:\n{c['news']}")
    parts.append(c["price"])
    parts.append(f"On {c['tdate']}, the stock price of {c['T']} will ___.")
    parts.append("Instructions: first explain in at most 3 sentences how the factors"
                 + (" and relations" if use_relations else "")
                 + " (if any) push the price up or down and whether they outweigh the recent price pattern. "
                 "If no factors were identified, say so and rely on the price pattern, acknowledging the "
                 "uncertainty. You must choose exactly one of rise or fall. Answer in JSON only: "
                 '{"reasoning": "...", "prediction": "rise" or "fall"}')
    return "\n".join(parts)


# ============================ Context ============================
def build_context(s, anon, args, aliases):
    T = str(g(s, "metadata", "ticker", default="")).upper()
    matched = {norm_stock(x) for x in (g(s, "text_data", "matched_stocks", default=[]) or [])}
    docs = (g(s, "text_data", "articles_or_posts", default=[]) or [])[:args.max_docs]
    lines = []
    for i, a in enumerate(docs, 1):
        h, cs = (a.get("headline") or "").strip(), (a.get("content_snippet") or "").strip()
        if h and cs and cs.lower().startswith(h.lower()[:60]):
            t = cs if len(cs) >= len(h) else h  # snippet lap lai headline -> chi giu ban dai hon
        else:
            t = f"{h}. {cs}" if h and cs else (h or cs)
        lines.append(f"{i}. [{a.get('source', '')}] {t}")
    raw_news = "\n".join(lines)[:args.max_chars]
    related = sorted(({m for m in matched if m} | find_cashtags(raw_news)) - {T})
    news = prepare_text(raw_news, T, related, anon, aliases) or "(none)"

    seq = g(s, "market_data", "price_sequence_5d", default=[]) or []
    name = TARGET if anon else T
    pl = []
    # Truong "direction" trong du lieu LECH voi gia dong cua o ~22% buoc (audit: 188/300 mau co >=1 buoc sai)
    # -> TU TINH huong tu gia dong cua. Buoc dau (T-5) khong co gia hom truoc de tinh -> bo qua (chi con 4 ngay).
    for prev, x in zip(seq, seq[1:]):
        try:
            word = "rose" if x["close"] > prev["close"] else "fell" if x["close"] < prev["close"] else "was flat"
        except (KeyError, TypeError):
            word = "was flat"
        when = f"Day {x.get('step')}" if anon else x.get("date")
        pl.append(f"On {when}, the stock price of {name} {word}.")
    sector = str(g(s, "metadata", "sector", default="") or "").replace("_", " ").strip() or "unknown"
    tdate = "Day T" if anon else g(s, "metadata", "target_date", default="")
    if anon:
        rel_str = (f"{len(related)} other company ticker(s), anonymized as {RELATED}" if related else "none detected")
    else:
        rel_str = ", ".join(related) if related else "none detected"
    return {"T": name, "tdate": tdate, "price": "\n".join(pl), "news": news, "related_str": rel_str,
            "sector": sector}


# ============================ Run ============================
def final_result(llm, prompt, tag):
    raw = llm.ask(prompt, tag)
    obj = parse_json(raw)
    pred = parse_pred(raw, obj)
    reasoning = obj.get("reasoning") or obj.get("reason") if isinstance(obj, dict) else None
    return {"pred": pred, "reasoning": reasoning, "parse_ok": pred is not None, "raw": raw}


def skgp_chain(llm, c, k, tag, use_relations, include_news):
    fr = llm.ask(prompt_factor(c, k), f"{tag} factor")
    factors, f_ok = parse_factors(fr)
    rr = llm.ask(prompt_relation(c, factors), f"{tag} relation")
    relations, r_ok = parse_relations(rr)
    res = final_result(llm, prompt_final(c, factors, relations, True, include_news), f"{tag} final")
    res.update({"factors": factors, "relations": relations,
                "step_parse_ok": {"factor": f_ok, "relation": r_ok}, "raw_factor": fr, "raw_relation": rr})
    return res, factors, f_ok


def run_sample(llm, s, args, versions, aliases):
    sid = g(s, "metadata", "sample_id", default="?")
    lab = g(s, "market_data", "ground_truth", "label")
    out = {"sample_id": sid, "ticker": g(s, "metadata", "ticker"), "target_date": g(s, "metadata", "target_date"),
           "subset": g(s, "metadata", "subset"), "label": 1 if lab == "rise" else 0 if lab == "fall" else None,
           "n_docs": len(g(s, "text_data", "articles_or_posts", default=[]) or []),
           "matched_stocks": g(s, "text_data", "matched_stocks", default=[])}
    cn = build_context(s, False, args, aliases)
    if "P" in versions:
        out["P"] = final_result(llm, prompt_P(cn), f"{sid} P")
    if "A" in versions:
        out["A"] = final_result(llm, prompt_A(cn), f"{sid} A")
    if "B" in versions:
        out["B"] = final_result(llm, prompt_B(cn), f"{sid} B")
    if "C" in versions or "F" in versions:
        res, factors, _ = skgp_chain(llm, cn, args.k, f"{sid} C", True, args.c_include_news)
        if "C" in versions:
            out["C"] = res
        if "F" in versions:  # dung lai factor cua C, bo Relation
            f = final_result(llm, prompt_final(cn, factors, "", False, args.c_include_news), f"{sid} F final")
            f.update({"factors": factors})
            out["F"] = f
    if "S" in versions:
        ca = build_context(s, True, args, aliases)
        res, _, _ = skgp_chain(llm, ca, args.k, f"{sid} S", True, args.c_include_news)
        out["S"] = res
    return out


def load_samples(folder, subset, seed):
    files = sorted(glob.glob(os.path.join(folder, "sample_*.json")))
    if not files:
        sys.exit(f"Khong tim thay sample_*.json trong {folder}")
    samples = []
    for f in files:
        with open(f, "r", encoding="utf-8") as fh:
            samples.append(json.load(fh))
    if subset:
        samples = [s for s in samples if g(s, "metadata", "subset") == subset]
    return samples


def pick_dry(samples, n, seed):
    rng = random.Random(seed)
    clean = [s for s in samples if g(s, "metadata", "subset") == "clean"]
    noisy = [s for s in samples if g(s, "metadata", "subset") == "noisy"]
    pick = []
    if clean:
        pick.append(rng.choice(clean))
    if noisy:
        pick.append(rng.choice(noisy))
    rest = [s for s in samples if s not in pick]
    rng.shuffle(rest)
    return (pick + rest)[:n]


def show_prep_check(s, args, aliases):
    cn, ca = build_context(s, False, args, aliases), build_context(s, True, args, aliases)
    T = str(g(s, "metadata", "ticker", default="")).upper()
    raw = "\n".join(f"{(a.get('headline') or '')}. {(a.get('content_snippet') or '')}"
                    for a in (g(s, "text_data", "articles_or_posts", default=[]) or [])[:args.max_docs])
    print(f"\n--- KIEM TRA TIEN XU LY: {g(s, 'metadata', 'sample_id')} ({T}, "
          f"{g(s, 'metadata', 'subset')}) ---")
    print("GOC     :", raw[:300].replace("\n", " "))
    print("BOC $   :", strip_cashtags(raw)[:300].replace("\n", " "))
    print("AN DANH :", ca["news"][:300].replace("\n", " "))
    if T not in (aliases or {}):
        print(f"  [canh bao] chua co alias cho {T}: ten cong ty/thuong hieu trong van ban co the van lo danh tinh.")


def summarize(results, versions, llm, n_target):
    print("\n" + "=" * 60 + "\nTOM TAT\n" + "=" * 60)
    for v in versions:
        rs = [r[v] for r in results if v in r]
        bad = sum(1 for x in rs if not x["parse_ok"])
        extra = ""
        if v in ("C", "S"):
            nf = sum(1 for x in rs if not x["factors"])
            nr = sum(1 for x in rs if not x["relations"])
            sp = sum(1 for x in rs if not all(x["step_parse_ok"].values()))
            extra = f" | factor rong: {nf} | relation rong/NONE: {nr} | buoc trung gian loi parse: {sp}"
        print(f"  {v}: {len(rs)} mau | du doan loi parse: {bad}{extra}")
    new, used = llm.new, llm.used
    print(f"\n  Lan goi API MOI: {len(new)} | cache hit: {llm.hits}")
    if used:
        per = len(results) or 1
        pt, ct = sum(r.get("pt", 0) for r in used), sum(r.get("ct", 0) for r in used)
        lat = sum(r.get("lat", 0) for r in used) / len(used)
        if new:
            print(f"  Token cua cac lan goi moi: vao={sum(r['pt'] for r in new)} ra={sum(r['ct'] for r in new)}")
        print(f"  Tinh tren TAT CA lan goi (ke ca lay tu cache): {len(used)} lan | vao={pt} ra={ct} "
              f"| do tre TB: {lat:.1f}s")
        print(f"  Uoc tinh cho {n_target} mau: ~{pt / per * n_target:,.0f} token vao, "
              f"~{ct / per * n_target:,.0f} token ra, ~{len(used) / per * n_target:,.0f} lan goi, "
              f"~{lat * len(used) / per * n_target / 60:,.0f} phut neu chay tuan tu")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="Thu muc chua sample_XXX.json")
    ap.add_argument("--output", default="results_skgp.json")
    ap.add_argument("--cache", default="llm_cache_v3.jsonl")
    ap.add_argument("--model", default="Llama-3.3-70B-Instruct")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max_tokens", type=int, default=800)
    ap.add_argument("--k", type=int, default=5, help="So factor TOI DA (cho phep it hon / rong)")
    ap.add_argument("--versions", default="A,B,C,S", help="vd A,B,C,S hoac A,B,C,S,F ; P = chi gia (khong tin tuc)")
    ap.add_argument("--subset", choices=["clean", "noisy"], default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max_docs", type=int, default=10)
    ap.add_argument("--max_chars", type=int, default=4000)
    ap.add_argument("--aliases", default=None, help="JSON {'PEP': ['PepsiCo', ...]} de an danh ca ten cong ty")
    ap.add_argument("--c_include_news", action="store_true",
                    help="Dua ca tin goc vao Buoc 3 cua C/S/F (mac dinh: KHONG, giong bai)")
    ap.add_argument("--dry_run", type=int, default=None, help="Chay thu N mau (1 clean, 1 noisy,...)")
    ap.add_argument("--project", type=int, default=300, help="So mau de uoc tinh chi phi")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no_thinking", action="store_true",
                    help="Tat che do suy luan (DeepSeek: thinking=disabled) -> it token, it phan hoi rong, re hon")
    ap.add_argument("--workers", type=int, default=1, help="So mau chay song song (vd 6). Mac dinh 1")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()

    versions = [v.strip().upper() for v in args.versions.split(",") if v.strip()]
    bad = [v for v in versions if v not in ("A", "B", "C", "S", "F", "P")]
    if bad:
        sys.exit(f"Phien ban khong hop le: {bad}")
    aliases = None
    if args.aliases:
        with open(args.aliases, "r", encoding="utf-8") as f:
            aliases = {k.upper(): v for k, v in json.load(f).items()}

    samples = load_samples(args.dir, args.subset, args.seed)
    log_path = None
    if args.dry_run:
        samples = pick_dry(samples, args.dry_run, args.seed)
        log_path = "dryrun_log.txt"
        for s in samples[:2]:
            show_prep_check(s, args, aliases)
    elif args.limit:
        samples = samples[:args.limit]
    print(f"\nSo mau se chay: {len(samples)} | phien ban: {','.join(versions)} | model: {args.model}")

    llm = LLM(args.model, args.temperature, args.max_tokens, args.cache, args.mock, log_path)
    if args.no_thinking:
        llm.extra = {"thinking": {"type": "disabled"}}
        print("[no_thinking] gui thinking=disabled")
    results = []
    out_path = "dryrun_results.json" if args.dry_run else args.output

    def save():
        if results:
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

    try:
        if args.workers <= 1:
            for i, s in enumerate(samples, 1):
                results.append(run_sample(llm, s, args, versions, aliases))
                print(f"[{i}/{len(samples)}] {g(s, 'metadata', 'sample_id')} {g(s, 'metadata', 'ticker')} "
                      f"(API moi: {len(llm.new)}, cache hit: {llm.hits})")
                if i % 10 == 0:
                    save()
        else:
            from concurrent.futures import ThreadPoolExecutor, as_completed
            done = {}
            ex = ThreadPoolExecutor(max_workers=args.workers)
            futs = {ex.submit(run_sample, llm, s, args, versions, aliases): i for i, s in enumerate(samples)}
            try:
                for n, fu in enumerate(as_completed(futs), 1):
                    i = futs[fu]
                    done[i] = fu.result()   # loi nghiem trong (402/403...) se dung o day
                    results[:] = [done[j] for j in sorted(done)]
                    print(f"[{n}/{len(samples)}] {g(samples[i], 'metadata', 'sample_id')} "
                          f"(API moi: {len(llm.new)}, cache hit: {llm.hits})")
                    if n % 10 == 0:
                        save()
            finally:
                ex.shutdown(wait=False, cancel_futures=True)
    except KeyboardInterrupt:
        print("\nBi ngat - luu phan da chay. Chay lai dung lenh cu de tiep tuc (cache van con).")
    finally:
        if results:
            save()
            print(f"Da luu {len(results)} mau -> {out_path}")
        else:
            print(f"Khong co mau nao hoan thanh - KHONG ghi de {out_path}.")
    if results:
        summarize(results, versions, llm, args.project)
    if log_path:
        print(f"\nToan bo prompt/phan hoi: {log_path}  <- MO FILE NAY DOC TAY truoc khi chay chinh thuc")


if __name__ == "__main__":
    main()
