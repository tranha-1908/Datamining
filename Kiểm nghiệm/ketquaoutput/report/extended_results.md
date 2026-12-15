# Kết quả chạy mở rộng (tự sinh bởi 08_extended_analysis.py)

## 1. Repeat toàn pipeline (deepseek-chat, k=5, n=60, temperature=0, `--no-cache`)

Run 1 = run chính (19/10); r2, r3 = 2 lần chạy lại **độc lập, không cache** (factor + relation + dự đoán đều gọi API mới).

| Phiên bản | ACC main(run1) | ACC repeat_r2 | ACC repeat_r3 | ACC mean ± sd | MCC mean ± sd | Dự đoán giống hệt cả 3 run |
|---|---|---|---|---|---|---|
| A (Price only) | 0.533 | 0.533 | 0.500 | 0.522 ± 0.016 | 0.070 ± 0.05 | 55/60 |
| B (Price+Factor) | 0.450 | 0.450 | 0.450 | 0.450 ± 0.0 | -0.105 ± 0.0 | 55/60 |
| C (Full SKGP) | 0.500 | 0.467 | 0.483 | 0.483 ± 0.014 | -0.035 ± 0.029 | 54/60 |
| S (Sentiment) | 0.583 | 0.567 | 0.567 | 0.572 ± 0.008 | 0.159 ± 0.019 | 57/60 |

| Cặp run | Factor text giống hệt | Relation text giống hệt | Pred A đổi | Pred B đổi | Pred C đổi | Pred S đổi |
|---|---|---|---|---|---|---|
| main(run1) vs repeat_r2 | 4/60 | 0/60 | 4 | 4 | 4 | 3 |
| main(run1) vs repeat_r3 | 5/60 | 0/60 | 4 | 4 | 5 | 3 |
| repeat_r2 vs repeat_r3 | 6/60 | 1/60 | 2 | 2 | 3 | 0 |

Majority-vote 3 run (version C): 27/60 = 0.450

## 2. k = 3 vs k = 5 (deepseek-chat, n=60)

| Phiên bản | k=3 ACC | k=3 MCC | k=5 ACC | k=5 MCC | Chỉ k=3 đúng | Chỉ k=5 đúng | McNemar p |
|---|---|---|---|---|---|---|---|
| A (Price only) | 0.533 | 0.098 | 0.533 | 0.098 | 0 | 0 | 1.0 |
| B (Price+Factor) | 0.533 | 0.067 | 0.450 | -0.105 | 7 | 2 | 0.18 |
| C (Full SKGP) | 0.533 | 0.069 | 0.500 | 0.000 | 4 | 2 | 0.688 |
| S (Sentiment) | 0.583 | 0.185 | 0.583 | 0.185 | 0 | 0 | 1.0 |

(A và S không dùng factor nên không phụ thuộc k; chỉ B, C có ý nghĩa.)

## 3. deepseek-chat vs deepseek-reasoner (k=5, n=60)

| Phiên bản | chat ACC | chat MCC | reasoner ACC | reasoner MCC | reasoner 95% CI | Chỉ chat đúng | Chỉ reasoner đúng | McNemar p |
|---|---|---|---|---|---|---|---|---|
| A (Price only) | 0.533 | 0.098 | 0.650 | 0.301 | [0.524, 0.758] | 8 | 15 | 0.21 |
| B (Price+Factor) | 0.450 | -0.105 | 0.717 | 0.435 | [0.592, 0.815] | 2 | 18 | 0.0 |
| C (Full SKGP) | 0.500 | 0.000 | 0.700 | 0.415 | [0.575, 0.801] | 6 | 18 | 0.023 |
| S (Sentiment) | 0.583 | 0.185 | 0.533 | 0.075 | [0.409, 0.654] | 5 | 2 | 0.453 |

Version C – 30 mẫu đầu: chat 0.533 (MCC 0.089) vs reasoner 0.733 (MCC 0.471)

Version C – 30 mẫu sau: chat 0.467 (MCC -0.067) vs reasoner 0.667 (MCC 0.364)

## 4. Ẩn ticker / tên công ty / ngày dự đoán (kiểm tra rò rỉ do ghi nhớ)

| Model | Phiên bản | ACC gốc | MCC gốc | ACC ẩn danh | MCC ẩn danh | ΔACC | Chỉ gốc đúng | Chỉ ẩn danh đúng | McNemar p | %rise gốc → ẩn |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-chat | A (Price only) | 0.533 | 0.098 | 0.483 | -0.047 | -0.050 | 6 | 3 | 0.508 | 0.867 → 0.85 |
| deepseek-chat | B (Price+Factor) | 0.450 | -0.105 | 0.517 | 0.036 | +0.067 | 2 | 6 | 0.289 | 0.65 → 0.683 |
| deepseek-chat | C (Full SKGP) | 0.500 | 0.000 | 0.500 | 0.000 | +0.000 | 4 | 4 | 1.0 | 0.7 → 0.633 |
| deepseek-chat | S (Sentiment) | 0.583 | 0.185 | 0.500 | 0.000 | -0.083 | 6 | 1 | 0.125 | 0.717 → 0.633 |

*deepseek-chat*: 4/60 mẫu ẩn danh mà output (factor/relation/reasoning) vẫn nhắc tên công ty thật (có thể do tweet còn tên sản phẩm/CEO).
| deepseek-reasoner | A (Price only) | 0.650 | 0.301 | 0.533 | 0.071 | -0.117 | 15 | 8 | 0.21 | 0.55 → 0.667 |
| deepseek-reasoner | B (Price+Factor) | 0.717 | 0.435 | 0.500 | 0.000 | -0.217 | 19 | 6 | 0.015 | 0.55 → 0.6 |
| deepseek-reasoner | C (Full SKGP) | 0.700 | 0.415 | 0.550 | 0.103 | -0.150 | 17 | 8 | 0.108 | 0.633 → 0.617 |
| deepseek-reasoner | S (Sentiment) | 0.533 | 0.075 | 0.600 | 0.226 | +0.067 | 1 | 5 | 0.219 | 0.733 → 0.733 |

*deepseek-reasoner*: 2/60 mẫu ẩn danh mà output (factor/relation/reasoning) vẫn nhắc tên công ty thật (có thể do tweet còn tên sản phẩm/CEO).
