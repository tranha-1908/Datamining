# LLMFactor SKGP – Tai hien va Kiem chung

> **Muc tieu**: Tai hien phuong phap Sequential Knowledge-Guided Prompting (SKGP) cua LLMFactor tren mau nho 60 mau tu StockNet.

---

## Cau truc thu muc

```
llmfactor_skgp/
|-- data/
|   `-- samples_60.json          <- Du lieu 60 mau (da co san)
|-- cache/                       <- Cache API (tu dong tao)
|-- results/                     <- Ket qua cac lan chay
|-- report/                      <- Bao cao dinh tinh (.md)
|-- 01_preprocess.py             <-  Validate va thong ke du lieu
|-- 02_prompt_api.py             <-  Prompt templates + LLM caller + cache
|-- 03_run_experiments.py        <-  Chay batch 60 mau x 3 phien ban
|-- 04_metrics.py                <-  Tinh ACC + MCC (sklearn)
|-- 05_robustness.py             <-  Kiem tra do on dinh
|-- 06_qualitative_analysis.py   <-  Phan tich dinh tinh + bao cao
|-- requirements.txt
`-- README.md
```

&nbsp;

&nbsp;

## Quy trinh chay (theo thu tu)

### Buoc 1 – Kiem tra du lieu&nbsp;

```sh
python 01_preprocess.py
```

&nbsp;

Ket qua: Thong ke 60 mau, bao cao loi (neu co).

### Buoc 2 – Test nhanh 5 mau&nbsp;

```sh
python 02_prompt_api.py
```

&nbsp;

Ket qua: Chay thu 5 mau, kiem tra prompt va cache hoat dong.

### Buoc 3 – Chay toan bo 60 mau&nbsp;

```sh
# Mac dinh: 60 mau, gpt-4o-mini, k=5
python 03_run_experiments.py

# Tuy chinh
python 03_run_experiments.py --model gpt-4o --k 3 --n 30
```

&nbsp;

Ket qua: Thu muc results/run\_\<timestamp\>/ chua all\_results.json.

### Buoc 4 – Tinh ACC va MCC&nbsp;

```sh
python 04_metrics.py
# hoac chi dinh file cu the:
python 04_metrics.py results/run_.../all_results.json
```

&nbsp;

Ket qua: Bang ACC/MCC in ra man hinh \+ luu metrics\_table.json.

### Buoc 5 – Robustness checks&nbsp;

```sh
python 05_robustness.py
```

&nbsp;

Ket qua:

- Repeat stability check (20 mau)  
- K=3 vs K=5 comparison (20 mau)  
- Error analysis (in ra cac mau sai)

### Buoc 6 – Bao cao dinh tinh&nbsp;

```sh
python 06_qualitative_analysis.py
```

&nbsp;

Ket qua: File report/qualitative\_report.md voi 15 case study (dien tay phan danh gia).

---

## Mo ta cac Prompt Template (Appendix A)

| Phien ban | Ten | Thanh phan |
| :---- | :---- | :---- |
| A | Price only | Lich su gia 5 ngay \-\> du doan |
| B | Price \+ Factor | Gia \+ top-k factor tu tin tuc \-\> du doan |
| C | Full SKGP | Gia \+ Factor \+ Relation (kien thuc nen) \-\> du doan |
| S | Sentiment baseline | Cam xuc tin tuc \-\> du doan |

&nbsp;

---

## Co che Cache

Moi request API duoc hash bang SHA256(model \+ temperature \+ prompt). Cache luu tai cache/\<hash16\>.json. Re-run script se dung cache, **khong ton them API credit**.

---

## Metric

- **ACC** \= sklearn.metrics.accuracy\_score  
- **MCC** \= sklearn.metrics.matthews\_corrcoef

MCC tot hon ACC khi dataset mat can bang (unbalanced labels).

&nbsp;

&nbsp;

&nbsp;