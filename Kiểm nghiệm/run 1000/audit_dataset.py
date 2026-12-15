"""
audit_dataset.py - Kiem tra chat luong bo du lieu final_dataset_balanced/ truoc khi chay prompt.

Dua tren schema trong README (sample_XXX.json). Script CHI DOC, khong sua du lieu.

Chay:
  python audit_dataset.py --dir C:\\path\\to\\stock_dataset_pipeline\\final_dataset_balanced
  python audit_dataset.py --dir ... --cutoff 2024-01-01 > audit.txt

Cac kiem tra:
  1. So mau, phan bo subset x label (clean/noisy x rise/fall)
  2. Nhan nhat quan voi gia (return_pct, close, direction trong price_sequence_5d)
  3. Cua so thoi gian: bai dang nam ngoai collection_window (nghi sai mui gio / ro ri)
  4. Tu khoa co nguy co ro ri (premarket, "shares rose", "up 5%"...) - can doc tay
  5. The cam xuc Bullish/Bearish cua StockTwits con sot trong du lieu
  6. matched_stocks: ti le rong, cashtag cua ma khac trong van ban
  7. Trung lap: cung (ticker, ngay), cung headline giua cac mau
  8. Phan bo ngay: cac mau tap trung vao it ngay (mau khong doc lap)
  9. Khoang ngay so voi moc cutoff cua model
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

FMT = "%Y-%m-%d %H:%M:%S"
LEAK = re.compile(
    r"pre-?market|after-?hours|extended trading|"
    r"(?:shares|stock|stocks)\s+(?:\w+\s+){0,3}"
    r"(?:rose|fell|jumped|surged|soared|plunged|dropped|slid|climbed|gained|tumbled|sank)|"
    r"\b(?:up|down|higher|lower)\s+\d+(?:\.\d+)?\s?%", re.I)
SENT_TXT = re.compile(r"\b(bullish|bearish)\b", re.I)
CASHTAG = re.compile(r"\$([A-Za-z][A-Za-z.]{0,5})\b")


def g(d, *keys, default=None):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d


def parse_dt(s):
    try:
        return datetime.strptime(str(s)[:19], FMT)
    except Exception:
        return None


def doc_text(a):
    return f"{a.get('headline') or ''} {a.get('content_snippet') or ''}".strip()


def section(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--cutoff", default="2024-01-01",
                    help="Moc cutoff cua model (YYYY-MM-DD). Kiem tra lai tren tai lieu cua model.")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.dir, "sample_*.json")))
    samples = []
    for f in files:
        try:
            with open(f, "r", encoding="utf-8") as fh:
                samples.append((os.path.basename(f), json.load(fh)))
        except Exception as e:
            print("WARN khong doc duoc", f, e)
    warns = []
    n = len(samples)
    print(f"Thu muc: {args.dir}\nSo file doc duoc: {n}")
    if n == 0:
        sys.exit("Khong co file sample_*.json nao.")

    # ---------- 1. subset x label ----------
    section("1. PHAN BO SUBSET x LABEL")
    cnt = Counter()
    for _, s in samples:
        cnt[(g(s, "metadata", "subset", default="?"), g(s, "market_data", "ground_truth", "label", default="?"))] += 1
    subsets = sorted({k[0] for k in cnt})
    for sub in subsets:
        r, f_ = cnt[(sub, "rise")], cnt[(sub, "fall")]
        tot = r + f_
        print(f"  {sub:<8} tong={tot:<4} rise={r:<4} fall={f_:<4} ti le rise={r / max(tot, 1):.3f}")
        if tot and abs(r / tot - 0.5) > 0.05:
            warns.append(f"Subset '{sub}' lech nhan (ti le rise={r / tot:.2f}) - metric theo subset se bi meo")
    tot_r = sum(v for k, v in cnt.items() if k[1] == "rise")
    print(f"  TOAN BO  tong={n} ti le rise={tot_r / n:.3f}")
    sh = {s_: sum(v for k, v in cnt.items() if k[0] == s_) / n for s_ in subsets}
    print("  Ti le subset:", {k: round(v, 2) for k, v in sh.items()})

    # ---------- 2. nhan nhat quan ----------
    section("2. NHAN VA CHUOI GIA CO NHAT QUAN KHONG")
    bad_label, bad_ret, bad_dir, bad_seq, zero_ret, bad_wd = [], [], [], [], [], []
    for name, s in samples:
        gt = g(s, "market_data", "ground_truth", default={}) or {}
        label, ret, tc = gt.get("label"), gt.get("return_pct"), gt.get("target_date_close")
        seq = g(s, "market_data", "price_sequence_5d", default=[]) or []
        if len(seq) != 5:
            bad_seq.append(name)
        if ret is not None and label in ("rise", "fall"):
            if ret == 0:
                zero_ret.append(name)
            elif (ret > 0) != (label == "rise"):
                bad_label.append(name)
        if seq and tc is not None and seq[-1].get("close"):
            calc = tc / seq[-1]["close"] - 1
            if ret is not None and abs(calc - ret) > 1e-3:
                bad_ret.append(name)
            if tc != seq[-1]["close"] and ((tc > seq[-1]["close"]) != (label == "rise")):
                bad_label.append(name)
        for a, b in zip(seq, seq[1:]):
            try:
                d = "up" if b["close"] > a["close"] else "down" if b["close"] < a["close"] else "flat"
                if d != b.get("direction"):
                    bad_dir.append(name)
                    break
            except Exception:
                bad_dir.append(name)
                break
        td = g(s, "metadata", "target_date", default="")
        try:
            dt = datetime.strptime(td, "%Y-%m-%d")
            if dt.weekday() >= 5:
                bad_wd.append(name)
            if seq and any(x.get("date", "") >= td for x in seq):
                bad_seq.append(name)
        except Exception:
            bad_seq.append(name)
    for lbl, lst in [("label mau thuan voi return_pct / gia dong cua", bad_label),
                     ("return_pct khong khop (target_close / close T-1 - 1)", bad_ret),
                     ("direction khong khop voi gia (T-4..T-1)", bad_dir),
                     ("chuoi gia khong du 5 buoc hoac co ngay >= target_date", bad_seq),
                     ("return = 0 (khong co nhan ro rang)", zero_ret),
                     ("target_date roi vao cuoi tuan", bad_wd)]:
        print(f"  {lbl}: {len(set(lst))}" + (f"  vd: {sorted(set(lst))[:3]}" if lst else ""))
        if lst:
            warns.append(f"{lbl}: {len(set(lst))} mau")

    # ---------- 3. cua so thoi gian ----------
    section("3. BAI DANG NAM NGOAI collection_window (nghi sai mui gio / ro ri)")
    out_win, n_docs_all = [], 0
    docs_per = defaultdict(list)
    empty_docs = 0
    lens = defaultdict(list)
    for name, s in samples:
        sub = g(s, "metadata", "subset", default="?")
        cw = g(s, "text_data", "collection_window", default={}) or {}
        st, en = parse_dt(cw.get("start")), parse_dt(cw.get("end"))
        docs = g(s, "text_data", "articles_or_posts", default=[]) or []
        docs_per[sub].append(len(docs))
        if not docs:
            warns.append(f"{name}: khong co bai nao")
        for a in docs:
            n_docs_all += 1
            t = doc_text(a)
            if not t:
                empty_docs += 1
            lens[sub].append(len(t))
            p = parse_dt(a.get("published_at"))
            if p is None:
                out_win.append((name, a.get("published_at"), "khong parse duoc"))
            elif st and en and not (st <= p <= en):
                out_win.append((name, a.get("published_at"), f"ngoai [{cw.get('start')} , {cw.get('end')}]"))
    print(f"  Tong bai/post: {n_docs_all} | bai rong: {empty_docs} | ngoai cua so/khong parse: {len(out_win)}")
    for x in out_win[:5]:
        print("   ", x)
    if out_win:
        warns.append(f"{len(out_win)} bai nam ngoai cua so thoi gian hoac khong parse duoc")
    if empty_docs:
        warns.append(f"{empty_docs} bai co noi dung rong")
    print("  Cua so thoi gian thuc te do README mo ta (sau dong cua T-1, truoc 09:00): "
          "KIEM TRA tay mui gio cua published_at (UTC hay gio My?).")
    for sub in sorted(docs_per):
        d, l = docs_per[sub], lens[sub]
        print(f"  {sub:<8} bai/mau: tb={sum(d) / len(d):.1f} min={min(d)} max={max(d)} | "
              f"do dai ky tu: tb={sum(l) / max(len(l), 1):.0f} min={min(l) if l else 0}")

    # ---------- 4. tu khoa ro ri ----------
    section("4. TU KHOA CO NGUY CO RO RI (can DOC TAY, co nhieu duong tinh gia)")
    leak_samples, ex = defaultdict(int), []
    for name, s in samples:
        sub = g(s, "metadata", "subset", default="?")
        txt = " ".join(doc_text(a) for a in (g(s, "text_data", "articles_or_posts", default=[]) or []))
        m = LEAK.search(txt)
        if m:
            leak_samples[sub] += 1
            if len(ex) < 6:
                i = m.start()
                ex.append((name, sub, txt[max(0, i - 50): i + 80].replace("\n", " ")))
    for sub in subsets:
        print(f"  {sub:<8} mau co tu khoa: {leak_samples[sub]}/{sum(1 for _, s in samples if g(s, 'metadata', 'subset') == sub)}")
    for e in ex:
        print("   ", e)
    if sum(leak_samples.values()):
        warns.append(f"{sum(leak_samples.values())} mau co tu khoa ro ri tiem nang (premarket/'shares rose'/'up x%') - doc tay")

    # ---------- 5. the cam xuc ----------
    section("5. THE CAM XUC (Bullish/Bearish) CUA STOCKTWITS")
    key_hits, txt_hits = Counter(), Counter()
    for name, s in samples:
        sub = g(s, "metadata", "subset", default="?")
        for a in (g(s, "text_data", "articles_or_posts", default=[]) or []):
            for k in a.keys():
                if re.search(r"sentiment|bull|bear", str(k), re.I):
                    key_hits[(sub, k)] += 1
            if SENT_TXT.search(doc_text(a)):
                txt_hits[sub] += 1
    print("  Truong (key) lien quan cam xuc:", dict(key_hits) or "khong co")
    print("  Bai co chu bullish/bearish trong van ban:", dict(txt_hits) or "khong co")
    if key_hits:
        warns.append("Co truong sentiment trong du lieu - phai LOAI khoi prompt")
    if txt_hits:
        warns.append("Van ban chua chu Bullish/Bearish - nen xem co phai the gan san khong")

    # ---------- 6. matched_stocks ----------
    section("6. matched_stocks VA CASHTAG")
    ms_non, tot_sub, ct_other = Counter(), Counter(), Counter()
    for name, s in samples:
        sub = g(s, "metadata", "subset", default="?")
        tk = (g(s, "metadata", "ticker", default="") or "").upper()
        tot_sub[sub] += 1
        if g(s, "text_data", "matched_stocks", default=[]):
            ms_non[sub] += 1
        txt = " ".join(doc_text(a) for a in (g(s, "text_data", "articles_or_posts", default=[]) or []))
        if any(t.upper() != tk for t in CASHTAG.findall(txt)):
            ct_other[sub] += 1
    for sub in subsets:
        print(f"  {sub:<8} matched_stocks khac rong: {ms_non[sub]}/{tot_sub[sub]} "
              f"| van ban co cashtag cua ma khac: {ct_other[sub]}/{tot_sub[sub]}")
        if tot_sub[sub] and ms_non[sub] / tot_sub[sub] < 0.5:
            warns.append(f"Subset '{sub}': hon nua so mau co matched_stocks rong -> buoc Relation phai dua vao noi dung tin")

    # ---------- 7. trung lap ----------
    section("7. TRUNG LAP")
    key_ct = Counter((g(s, "metadata", "ticker"), g(s, "metadata", "target_date")) for _, s in samples)
    dup_keys = {k: v for k, v in key_ct.items() if v > 1}
    head_ct = Counter()
    for _, s in samples:
        seen = set()
        for a in (g(s, "text_data", "articles_or_posts", default=[]) or []):
            h = (a.get("headline") or a.get("content_snippet") or "")[:150].strip().lower()
            if len(h) > 20 and h not in seen:
                seen.add(h)
                head_ct[h] += 1
    dup_head = {h: v for h, v in head_ct.items() if v > 1}
    print(f"  Cap (ticker, ngay) trung: {len(dup_keys)}")
    print(f"  Headline/noi dung xuat hien o >1 mau: {len(dup_head)}")
    for h, v in list(dup_head.items())[:3]:
        print(f"    x{v}: {h[:90]}")
    if dup_keys:
        warns.append(f"{len(dup_keys)} cap (ticker, ngay) bi trung")
    if dup_head:
        warns.append(f"{len(dup_head)} headline xuat hien o nhieu mau (khong doc lap)")

    # ---------- 8. phan bo ngay & ma ----------
    section("8. PHAN BO NGAY VA MA CO PHIEU")
    dates = Counter(g(s, "metadata", "target_date", default="?") for _, s in samples)
    tks = Counter(g(s, "metadata", "ticker", default="?") for _, s in samples)
    print(f"  So ngay khac nhau: {len(dates)} | khoang: {min(dates)} .. {max(dates)}")
    print(f"  So ma khac nhau: {len(tks)} | top: {tks.most_common(5)}")
    by_date = defaultdict(list)
    for _, s in samples:
        by_date[g(s, "metadata", "target_date")].append(g(s, "market_data", "ground_truth", "label"))
    print("  Ngay nhieu mau nhat (ngay: so mau, ti le rise):")
    for d, c in dates.most_common(5):
        lab = by_date[d]
        print(f"    {d}: {c} mau, rise={sum(1 for x in lab if x == 'rise') / c:.2f}")
    if len(dates) < 20:
        warns.append(f"Chi co {len(dates)} ngay khac nhau - mau cung ngay chiu cung dien bien thi truong, khong doc lap")
    if tks and tks.most_common(1)[0][1] / n > 0.1:
        warns.append("Mot ma chiem >10% so mau")

    # ---------- 9. cutoff ----------
    section("9. KHOANG NGAY SO VOI CUTOFF CUA MODEL")
    cut = args.cutoff
    early = [d for d in dates if d != "?" and d <= cut]
    print(f"  Cutoff dung de so sanh: {cut} (hay kiem tra lai tren tai lieu cua model dang dung)")
    print(f"  So ngay target <= cutoff: {len(early)}")
    if early:
        warns.append(f"{len(early)} ngay target nam truoc/bang cutoff {cut} -> co the bi ghi nho")

    # ---------- tong ket ----------
    section("TONG KET CANH BAO")
    if warns:
        for w in warns:
            print("  [!]", w)
    else:
        print("  Khong co canh bao tu dong. Van nen doc tay 10-15 mau (ca clean va noisy).")


if __name__ == "__main__":
    main()
