"""
text_utils.py - Tien xu ly van ban: boc dau $ (cashtag) va che do an danh.

  strip_cashtags(text)  : $PEP -> PEP, GIU NGUYEN $20, $1.5B
  anonymize_text(...)   : ma muc tieu -> [TARGET_COMPANY], ma khac -> [RELATED_STOCK]
                          (+ ten cong ty/thuong hieu neu co file aliases)

Kiem tra nhanh:  python text_utils.py --selftest

LUU Y THU TU: voi che do an danh, cashtag ($C, $T, $V...) phai duoc thay TRUOC khi bo dau $,
vi ma 1 chu cai (C, T, V, F, A...) khong the thay an toan khi dung don le trong van ban.
Ma 1 chu cai chi duoc thay o dang cashtag ($C) hoac dang san giao dich (NYSE: C).
"""
import re
import sys

TARGET = "[TARGET_COMPANY]"
RELATED = "[RELATED_STOCK]"

# cashtag: $ + chu cai (cho phep dang BRK.B). $20, $1.5B KHONG khop vi bat dau bang so.
CASHTAG = re.compile(r"\$([A-Za-z]+(?:\.[A-Za-z])?)\b")
EXCH = r"(?:NYSE|NASDAQ|Nasdaq|NYSEARCA|AMEX|OTC)"


def strip_cashtags(text):
    """Chi xoa $ dung truoc chu cai. Giu $ truoc so ($20, $1.5B, $34.50)."""
    return re.sub(r"\$([A-Za-z]+)\b", r"\1", text)


def find_cashtags(text):
    return {m.upper() for m in CASHTAG.findall(text)}


def norm_stock(x):
    """matched_stocks co the la chuoi hoac dict; tra ve ma viet hoa hoac None."""
    if isinstance(x, dict):
        x = x.get("ticker") or x.get("symbol") or x.get("code")
    if not x:
        return None
    return str(x).strip().lstrip("$").upper() or None


def _replace_name(text, name, token):
    return re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", token, text, flags=re.I)


def anonymize_text(text, target, related, aliases=None):
    """
    target  : ma muc tieu, vd 'PEP'
    related : iterable cac ma lien quan
    aliases : dict {'PEP': ['PepsiCo', 'Gatorade'], 'KO': ['Coca-Cola']} (tuy chon)
    """
    aliases = aliases or {}
    tgt = target.upper()
    rel = {r.upper() for r in related if r}

    # 1) cashtag truoc (an toan ke ca ma 1 chu cai). Moi cashtag khac -> RELATED.
    def cash(m):
        return TARGET if m.group(1).upper() == tgt else RELATED
    text = CASHTAG.sub(cash, text)

    # 2) dang san giao dich: (NYSE: C), NASDAQ:PEP
    for sym, token in [(tgt, TARGET)] + [(r, RELATED) for r in sorted(rel)]:
        text = re.sub(rf"({EXCH}\s*:\s*){re.escape(sym)}\b", rf"\1{token}", text)

    # 3) ma tran (>= 2 chu cai) dung rieng, viet hoa. Ma 1 chu cai BO QUA (qua nhieu nham lan).
    for sym, token in [(tgt, TARGET)] + [(r, RELATED) for r in sorted(rel)]:
        if len(sym) >= 2:
            text = re.sub(rf"(?<![A-Za-z0-9$\[_]){re.escape(sym)}(?![A-Za-z0-9\]_])", token, text)

    # 4) ten cong ty / thuong hieu (dai truoc de tranh thay nua chung)
    for name in sorted(aliases.get(tgt, []), key=len, reverse=True):
        text = _replace_name(text, name, TARGET)
    for sym in sorted(rel):
        for name in sorted(aliases.get(sym, []), key=len, reverse=True):
            text = _replace_name(text, name, RELATED)
    return text


def prepare_text(text, target, related, anonymize=False, aliases=None):
    if anonymize:
        return anonymize_text(text, target, related, aliases)
    return strip_cashtags(text)


def _selftest():
    s = strip_cashtags("$PEP beats, target $190, rev $1.5B, $BRK.B, $A, $$, cost $34.50, $PEP's")
    assert s == "PEP beats, target $190, rev $1.5B, BRK.B, A, $$, cost $34.50, PEP's", s

    t = ("$PEP beats; PEP raised guidance. PepsiCo's Gatorade up $2.5B vs $KO and Coca-Cola "
         "(NASDAQ: PEP). $TSLA mention. Price target $190.")
    a = anonymize_text(t, "PEP", ["KO"], {"PEP": ["PepsiCo", "Gatorade"], "KO": ["Coca-Cola"]})
    exp = ("[TARGET_COMPANY] beats; [TARGET_COMPANY] raised guidance. [TARGET_COMPANY]'s "
           "[TARGET_COMPANY] up $2.5B vs [RELATED_STOCK] and [RELATED_STOCK] "
           "(NASDAQ: [TARGET_COMPANY]). [RELATED_STOCK] mention. Price target $190.")
    assert a == exp, a

    # ma 1 chu cai: chi thay o dang cashtag va san giao dich
    c = anonymize_text("$C jumped; A big bank C (NYSE: C) said. C", "C", [])
    assert c == "[TARGET_COMPANY] jumped; A big bank C (NYSE: [TARGET_COMPANY]) said. C", c

    # BRK.B
    b = anonymize_text("$BRK.B and $KO rose.", "KO", ["BRK.B"])
    assert b == "[RELATED_STOCK] and [TARGET_COMPANY] rose.", b
    print("selftest OK (4 nhom kiem tra)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
