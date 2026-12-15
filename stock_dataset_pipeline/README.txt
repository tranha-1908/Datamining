================================================================================
                    BO DU LIEU THUC NGHIEM KIEM DINH LLMFACTOR SKGP
================================================================================

1. TONG QUAN & MUC TIEU
--------------------------------------------------------------------------------
Bo du lieu nay duoc thu thap va dong goi nham phuc vu viec kiem dinh tinh dung dan
va do ben (robustness) cua phuong phap SKGP (Sequential Knowledge-Guided Prompting).

Toan bo du lieu duoc thu thap tu cac nguon thoi gian thuc (Finnhub API, Yahoo 
Finance RSS, Stocktwits) trong giai doan gan day (thang 9 - 10/2026), nam hoan toan 
ngoai moc thoi gian huan luyen (pre-training cutoff) cua cac mo hinh LLM hien tai 
nham triet tieu nguy co ro ri du lieu do ghi nho (Data Contamination) va ro ri 
thoi gian (Temporal Leakage).


2. CAU TRUC THU MUC DU LIEU
--------------------------------------------------------------------------------
stock_dataset_pipeline/
│
├── dataset/                     # Du lieu tho thu thap ban dau
├── final_dataset_balanced/      # TAP DU LIEU CHINH THUC DUNG CHO EXPERIMENT
│   ├── sample_001.json
│   ├── sample_002.json
│   └── ... (danh so thu tu lien tuc)
└── README.txt                   # Tai lieu huong dan nay


3. DAC TA PHAN BO TAP MAU (DATASET PARTITION & BALANCE)
--------------------------------------------------------------------------------
Tap du lieu trong "final_dataset_balanced/" da duoc loc qua script can bang voi
cac tieu chi sau:

- Can bang nhan tuyet doi (50% Rise / 50% Fall):
  So luong mau nhan "rise" va "fall" duoc chia deu chinh xac 1:1 nham kiem soat 
  hien tuong thien lech lac quan (Optimism Bias) cua LLM va dam bao tinh chuan 
  xac cho cac chi so ACC, MCC.

- Phan chia 2 Subsets doc lap (xac dinh qua truong "metadata.subset"):
  + "clean" (~80% tong mau): Tin tuc tu cac nguon bao chi chinh thong (Yahoo 
    Finance, Finnhub). Mau co thong tin co ban thuc chat (bao cao tai chinh, 
    M&A, nang/ha khuyen nghi) nham kiem dinh cac gia thuyet cot loi (A vs B, 
    B vs C, C vs S).
  + "noisy" (~20% tong mau): Du lieu tu mang xa hoi (Stocktwits). Chua cac bai 
    thao luan ngan, danh sach theo doi (watchlist), chi bao ky thuat vun hoac 
    ngon ngu doi thuong nham stress-test do ben mo hinh truoc rac thong tin.


4. CAU TRUC SCHEMA CUA TUNG FILE JSON (sample_XXX.json)
--------------------------------------------------------------------------------
Moi file JSON dai dien cho 1 diem du lieu hoan chinh, san sang lam dau vao cho pipeline:

{
  "metadata": {
    "sample_id": "sample_001",
    "ticker": "PEP",
    "target_date": "2026-10-28",
    "sector": "Consumer_Retail",
    "subset": "clean"            // "clean" hoac "noisy"
  },
  "market_data": {
    "price_sequence_5d": [
      {"step": "T-5", "date": "2026-10-21", "close": 172.50, "direction": "down"},
      {"step": "T-4", "date": "2026-10-22", "close": 173.10, "direction": "up"},
      {"step": "T-3", "date": "2026-10-23", "close": 171.80, "direction": "down"},
      {"step": "T-2", "date": "2026-10-26", "close": 174.00, "direction": "up"},
      {"step": "T-1", "date": "2026-10-27", "close": 175.20, "direction": "up"}
    ],
    "ground_truth": {
      "target_date_close": 173.80,
      "return_pct": -0.0080,
      "label": "fall"            // "rise" hoac "fall"
    }
  },
  "text_data": {
    "collection_window": {
      "start": "2026-10-27 16:30:00",
      "end": "2026-10-28 09:00:00"
    },
    "articles_or_posts": [
      {
        "doc_id": "FINN_01",
        "source": "Finnhub",
        "published_at": "2026-10-28 07:10:09",
        "headline": "PepsiCo faces new class action lawsuit regarding Gatorade...",
        "content_snippet": "$PEP: the sweating detail leads Walsh. Plaintiffs allege...",
        "matched_entities": []
      }
    ],
    "matched_stocks": []
  }
}


5. LUU Y QUAN TRONG DANH CHO BO PHAN PIPELINE / MODELING
--------------------------------------------------------------------------------
Du lieu van ban trong truong "articles_or_posts" duoc giu NGUYEN BAN GOC (raw text)
de bao toan tinh chan thuc cua du lieu cao ve. Nguoi phu trach viet code chay prompt 
(SKGP Runner) BAT BUOC phai xu ly tien xu ly dong (on-the-fly preprocessing) truoc 
khi nap text vao prompt theo cac yeu cau sau:

5.1. Xu ly ky tu "$" (Cashtag vs. Gia tri tien te)
Trong du lieu mang xa hoi va mot so tin tai chinh, ma chung khoan duoc gan tien to "$" 
(vi du: $PEP, $NVDA, $AAPL).
- Van de: Neu de nguyen, dau "$" co the khien LLM tokenization sai hoac hieu nham 
  cashtag thanh gia tri tien te.
- Yeu cau xu ly:
  + Dung Regex de CHI XOA DAU "$" DUNG TRUOC CHU CAI (chuyen $PEP -> PEP).
  + TUYET DOI KHONG XOA dau "$" dung truoc so (vi du: $20, $1.5B, $34.50), vi day 
    la cac con so co ban quan trong phan anh doanh thu, chi phi, hoac muc gia muc tieu.
- Goi y doan code xu ly Regex on-the-fly:
  ----------------------------------------------------------------------
  import re
  # Chi xoa dau $ truoc chu cai, giu lai gia tien:
  cleaned_text = re.sub(r'\$([A-Za-z]+)\b', r'\1', raw_text)
  ----------------------------------------------------------------------

5.2. Ho tro chay che do An danh (Anonymization Baseline)
Khi chay baseline kiem tra ro ri ghi nho (Anonymized Check):
- Thay the toan bo ma co phieu muc tieu (ca $PEP lan PEP) thanh [TARGET_COMPANY].
- Thay the cac ma co phieu cung nganh khac thanh [RELATED_STOCK].
- Ma hoa chuoi ngay thang thanh cac buoc tuong doi: Day T-5, ..., Day T-1, 
  du doan cho Day T.

5.3. Rang buoc Prompt khi sinh Factor
Bo phan modeling can luu y KHONG EP BUOC mo hinh sinh co dinh 5 factors (k=5). 
Neu van ban trong "articles_or_posts" la tin rac hoac khong co su kien co ban thuc chat, 
prompt can cho phep mo hinh tra ve "NONE" hoac it hon k factor de tranh sinh factor 
ao tu nhieu (hallucination).
================================================================================