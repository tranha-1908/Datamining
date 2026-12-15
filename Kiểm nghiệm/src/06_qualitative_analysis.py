"""
06_qualitative_analysis.py  –  Thanh vien 5 (Khanh)
Phan tich dinh tinh 15 case + tong hop bang ACC/MCC + xuat Markdown report
Chay: python 06_qualitative_analysis.py
"""
import json, os, glob, random
from skgp_metrics import compute_metrics, print_table

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "results")
REPORT_DIR = os.path.join(BASE_DIR, "report")
os.makedirs(REPORT_DIR, exist_ok=True)

def find_latest() -> str:
    files = glob.glob(os.path.join(OUTPUT_DIR, "**", "all_results.json"), recursive=True)
    if not files: raise FileNotFoundError("Chay 03_run_experiments.py truoc!")
    return max(files, key=os.path.getmtime)

def md_table_row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"

def build_report(results: list, metrics: dict, n_case: int = 15) -> str:
    random.seed(42)
    correct = [r for r in results if r.get("pred_C") == r["label"] and r.get("pred_C",-1)!=-1]
    wrong   = [r for r in results if r.get("pred_C") != r["label"] and r.get("pred_C",-1)!=-1]
    selected = (random.sample(correct, min(8, len(correct))) +
                random.sample(wrong,   min(7, len(wrong))))
    random.shuffle(selected)

    def pred_str(v):
        return "rise" if v==1 else ("fall" if v==0 else "?")

    lines = [
        "# Bao cao Thuc nghiem LLMFactor SKGP\n",
        "## 1. Bang Tong hop ACC / MCC\n",
        "| Phien ban | ACC | MCC | N mau | So dung |",
        "|-----------|-----|-----|-------|---------|",
    ]
    for name, m in metrics.items():
        if m.get("ACC") is None:
            lines.append(f"| {name} | N/A | N/A | {m['n']} | ? |")
        else:
            lines.append(f"| {name} | {m['ACC']:.4f} | {m['MCC']:.4f} | {m['n']} | {m['correct']} |")

    lines += [
        "",
        "---",
        "",
        "## 2. Nhan xet Ket qua (doi chieu voi claim paper)\n",
        f"**Claim 1** – Factor cai thien so voi Price only (A→B):",
        f"- ACC: {metrics.get('A (Price only)',{}).get('ACC','?')} → {metrics.get('B (Price+Factor)',{}).get('ACC','?')}",
        f"- MCC: {metrics.get('A (Price only)',{}).get('MCC','?')} → {metrics.get('B (Price+Factor)',{}).get('MCC','?')}",
        f"- _Nhan xet_: [dien sau khi co ket qua]\n",
        f"**Claim 2** – Relation tiep tuc cai thien (B→C):",
        f"- ACC: {metrics.get('B (Price+Factor)',{}).get('ACC','?')} → {metrics.get('C (Full SKGP)',{}).get('ACC','?')}",
        f"- MCC: {metrics.get('B (Price+Factor)',{}).get('MCC','?')} → {metrics.get('C (Full SKGP)',{}).get('MCC','?')}",
        f"- _Nhan xet_: [dien sau khi co ket qua]\n",
        f"**Claim 3** – Factor de hieu hon Sentiment (C vs S):",
        f"- ACC: {metrics.get('C (Full SKGP)',{}).get('ACC','?')} vs {metrics.get('Sentiment',{}).get('ACC','?')}",
        f"- _Nhan xet dinh tinh_: [dien sau phan tich case study]\n",
        "---",
        "",
        f"## 3. Phan tich Dinh tinh – {n_case} Case Studies\n",
        "> Cot danh gia (Do de doc / Do lien quan / Chat luong ly do) dien thu cong sau khi doc.\n",
    ]

    for idx, r in enumerate(selected[:n_case], 1):
        ok = "Dung" if r.get("pred_C") == r["label"] else "**SAI**"
        lines += [
            f"### Case #{idx} — {r['stock']} ({r['date']}) [{ok}]",
            "",
            "| Truong | Gia tri |",
            "|--------|---------|",
            f"| Label thuc | {'rise (1)' if r['label']==1 else 'fall (0)'} |",
            f"| A – Price only | {pred_str(r.get('pred_A'))} |",
            f"| B – Price+Factor | {pred_str(r.get('pred_B'))} |",
            f"| C – Full SKGP | {pred_str(r.get('pred_C'))} |",
            "",
            "**Factors trich xuat:**",
            "```",
            (r.get("factors") or "N/A")[:400],
            "```",
            "",
            "**Relation context:**",
            f"> {(r.get('relation') or 'N/A')[:300]}",
            "",
            "**Reasoning cua Full SKGP:**",
            f"> {(r.get('raw_C') or 'N/A')[:350]}",
            "",
            "| Tieu chi danh gia | Diem (1-5) | Ghi chu |",
            "|-------------------|-----------|---------|",
            "| Do de doc cua Factor | ___ | _____ |",
            "| Do lien quan den bien dong gia | ___ | _____ |",
            "| Chat luong ly do (hop ly?) | ___ | _____ |",
            "",
            "---",
            "",
        ]

    lines += [
        "## 4. Han che & Luu y\n",
        "- Mau nho (n=60): ket qua thong ke co the bi anh huong boi may rui",
        "- Model khac phien ban paper goc",
        "- Khong chay full 4 dataset",
        "- Cache dam bao khong goi lai API nhung ket qua co the khac khi thay doi prompt nho",
    ]

    return "\n".join(lines)

def main():
    rf = find_latest()
    print(f"[INFO] Doc tu: {rf}")
    with open(rf, "r", encoding="utf-8") as f:
        results = json.load(f)
    print(f"[INFO] {len(results)} mau")

    metrics = compute_metrics(results)
    print_table(metrics)

    report = build_report(results, metrics, n_case=15)
    out    = os.path.join(REPORT_DIR, "qualitative_report.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n[OK] Bao cao -> {out}")
    print("     Mo file va dien cac o [___] sau khi doc thu cong.")

if __name__ == "__main__":
    main()
