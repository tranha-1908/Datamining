# Báo cáo Thực nghiệm – Tái hiện LLMFactor SKGP trên StockNet (n = 60)

> **Cấu hình chính:** `deepseek-chat`, temperature = 0, k = 5 factor, 60 mẫu StockNet (30 rise / 30 fall, cân bằng).
> **Raw logs:** [run_20261022_073725_deepseek_chat_k5/](../results/run_20261022_073725_deepseek_chat_k5) – 60 file `sample_XXX.json` + `all_results.json` (news, factors, relation, `pred_A/B/C/S`, `raw_A/B/C/S`).
> **Robustness:** [robustness_results.json](../results/robustness_results.json), [robustness_log.txt](../results/robustness_log.txt).
> **Phụ lục:** [qualitative_report.md](qualitative_report.md) – bản tự sinh đầy đủ 15 case (factor, relation, reasoning nguyên văn).

> ℹ️ Thư mục `run_20261022_073725_deepseek_chat_k5` là **run chính được dùng làm nguồn**. Nội dung `all_results.json` và 60 file `sample_XXX.json` giống hệt run 19/10 (`run_20261019_154048_...`, cùng SHA256, kết quả từ cache) nên đây **không phải lần chạy độc lập**. Bằng chứng tái lập độc lập nằm ở `results_extended/repeat_r2`, `repeat_r3` (§3.5).

---

## 1. Bảng tổng hợp ACC / MCC

### 1.1 Kết quả chính (n = 60)

| Phiên bản | Đúng | ACC | 95% CI (Wilson) | MCC | TP | TN | FP | FN | % dự đoán "rise" |
|---|---|---|---|---|---|---|---|---|---|
| A – Price only | 32 | 0.533 | [0.409, 0.654] | 0.098 | 27 | 5 | 25 | 3 | 87% |
| B – Price + Factor | 27 | 0.450 | [0.331, 0.575] | −0.105 | 18 | 9 | 21 | 12 | 65% |
| C – Full SKGP | 30 | 0.500 | [0.377, 0.623] | 0.000 | 21 | 9 | 21 | 9 | 70% |
| **S – Sentiment** | **35** | **0.583** | [0.457, 0.699] | **0.185** | 24 | 11 | 19 | 6 | 72% |

**Baseline quy tắc (không dùng LLM), để tham chiếu:**

| Baseline | ACC | MCC |
|---|---|---|
| Luôn đoán "rise" | 0.500 | 0.000 |
| Momentum ngày cuối (lặp lại hướng ngày 5) | 0.483 | −0.033 |
| Đa số 5 ngày (≥3 ngày tăng → rise) | 0.450 | −0.101 |

### 1.2 Kiểm định ý nghĩa thống kê (McNemar exact, hai phía)

| So sánh | Chỉ vế trái đúng | Chỉ vế phải đúng | p-value |
|---|---|---|---|
| A vs B (tác dụng của Factor) | 12 | 7 | 0.359 |
| B vs C (tác dụng của Relation) | 1 | 4 | 0.375 |
| A vs C (toàn bộ SKGP vs giá) | 10 | 8 | 0.815 |
| C vs S (SKGP vs Sentiment) | 2 | 7 | 0.180 |

Kiểm định nhị thức "ACC > 50%": S p = 0.123; A p = 0.349; C p = 0.551; B p = 0.817.

> [!IMPORTANT]
> **Không có khác biệt nào có ý nghĩa thống kê** (mọi p > 0.1). Với n = 60, khoảng tin cậy 95% của ACC rộng khoảng ±12 điểm phần trăm. Không phiên bản nào vượt rõ ràng mức đoán ngẫu nhiên. Mọi kết luận dưới đây chỉ mang tính **xu hướng**.

### 1.3 Độ đồng thuận giữa các phiên bản

| Cặp | A-B | A-C | A-S | B-C | B-S | C-S |
|---|---|---|---|---|---|---|
| Trùng dự đoán | 41/60 | 42/60 | 45/60 | **55/60** | 50/60 | 51/60 |

- B và C khác nhau ở **5/60 mẫu**. Bước Relation gần như không làm thay đổi quyết định.
- Có 19 mẫu cả 4 phiên bản cùng sai, 18 mẫu cả 4 cùng đúng. Như vậy độ khó nằm ở **mẫu dữ liệu** nhiều hơn ở **phiên bản prompt**.

---

## 2. Đối chiếu với các claim của paper

Paper LLMFactor (Wang et al., ACL Findings 2024) báo cáo trên StockNet với backbone GPT-4/GPT-4-turbo: ACC khoảng 0.6x, MCC khoảng 0.2x. Ablation cho thấy cộng dồn từng bước TimeTemplate → +Factor → +Relation đều cải thiện. *(Số liệu chính xác cần đối chiếu lại với bảng kết quả trong paper.)*

| # | Claim của paper | Kết quả tái hiện | Kết luận |
|---|---|---|---|
| 1 | Thêm Factor cải thiện so với chỉ dùng giá (A → B) | ACC 0.533 → 0.450; MCC 0.098 → −0.105. Factor sửa đúng 7 mẫu nhưng làm sai 12 mẫu | ❌ **Không tái hiện được** (ngược chiều, p = 0.36) |
| 2 | Thêm Relation cải thiện tiếp (B → C) | ACC 0.450 → 0.500; MCC −0.105 → 0.000. Sửa 4, phá 1 | ⚠️ **Cùng chiều nhưng rất yếu**: chỉ 5 mẫu đổi dự đoán, p = 0.375 |
| 3 | SKGP vượt baseline Sentiment | C 0.500 vs S 0.583 (MCC 0.000 vs 0.185) | ❌ **Không tái hiện được** (ngược chiều, p = 0.18) |
| 4 | Factor dễ hiểu và giải thích tốt hơn Sentiment | Factor dễ đọc (4.1/5) nhưng độ liên quan đến biến động giá thấp (2.7/5), xem §4 | ⚠️ **Đúng một phần**: giải thích được nhưng chưa chắc liên quan |
| 5 | Model mạnh hơn cho kết quả tốt hơn | deepseek-reasoner C = 0.700 vs deepseek-chat C = 0.500 (n = 60, p = 0.023). Khi **ẩn ticker/ngày**, reasoner C tụt về 0.550 (§3.5) | ⚠️ **Chỉ đúng khi model biết mã và ngày**: phần lớn lợi thế đến từ ghi nhớ, không phải từ lập luận trên tin |

### Lý giải vì sao không tái hiện được

1. **Mẫu quá nhỏ.** n = 60 không đủ để phát hiện mức chênh 2–5 điểm % như paper báo cáo.
2. **Khác backbone.** Dùng deepseek-chat thay cho GPT-4.
3. **Relation không bám theo tin tức.** Prompt relation chỉ nhận danh sách ticker đồng xuất hiện (`matched_stocks`), không nhận nội dung tin. Vì vậy output là kiến thức chung chung, ở 14/60 mẫu là "No related companies were specified". Ngoài ra **ít nhất 25/60 mẫu chứa kiến thức sau thời điểm dự đoán**, chẳng hạn Meta/ATT (2021), GE Vernova/GE Aerospace (2023–24), Disney+ (2019), Booking Holdings (2018), TotalEnergies (2021), Dominion Energy (2017), trong khi dữ liệu thuộc giai đoạn 2014–2016.
4. **Tweet StockNet rất nhiễu.** Ticker ngắn bị trùng chữ khác (`$D` ↔ "L$D" của A$AP Rocky, `$T`, `$C`). Nhiều tweet chỉ là danh sách ticker hoặc spam. Factor extraction bị ép trả đủ k = 5 factor nên phải "chế" factor từ nhiễu.
5. **Thiên lệch lạc quan.** Cả 4 phiên bản đoán "rise" 65–87% số mẫu trong khi tỉ lệ thật là 50%. Với C, 21/30 lỗi là False Positive.

---

## 3. Kết quả Robustness Checks

### 3.1 Tính lặp lại (repeat stability)
- 20 mẫu đầu, version C, temperature = 0. Lần 2 gọi API thật (`use_cache=False`).
- **20/20 mẫu giữ nguyên dự đoán (100%).**
- Lưu ý: chỉ bước dự đoán cuối được gọi lại. Factor và relation vẫn lấy từ cache, nên đây là **cận trên** của độ ổn định toàn pipeline. Kết quả repeat toàn pipeline (60 mẫu, không cache) ở §3.5 cho thấy con số thực thấp hơn: 54/60 mẫu giữ nguyên dự đoán C qua 3 lần chạy.

### 3.2 Số factor k = 3 vs k = 5 (20 mẫu đầu, version C)

| k | ACC | MCC | Đúng |
|---|---|---|---|
| 3 | 0.450 | −0.154 | 9/20 |
| 5 | 0.500 | −0.099 | 10/20 |

Chênh 1 mẫu, không có ý nghĩa. Tăng k không cải thiện thực chất vì phần factor thêm vào thường là nhiễu, ví dụ "mentioned alongside other tickers".

### 3.3 So sánh model (30 mẫu đầu, version C)

| Model | ACC | MCC | Đúng |
|---|---|---|---|
| deepseek-chat | 0.533 | 0.089 | 16/30 |
| deepseek-reasoner | **0.733** | **0.471** | 22/30 |

> [!WARNING]
> Đề cương yêu cầu so sánh **gpt-4o vs gpt-4o-mini**, nhưng phần này đã thay bằng **deepseek-chat vs deepseek-reasoner** do chỉ có API DeepSeek. Với kết quả của reasoner có hai điểm cần lưu ý:
> (1) Prompt chứa sẵn **mã cổ phiếu + ngày dự đoán**, nên model có thể "nhớ" biến động giá lịch sử (rò rỉ dữ liệu do ghi nhớ). Model có kiến thức rộng hơn thì rủi ro này lớn hơn. **Bản ẩn ticker/ngày đã chạy ở §3.5 và xác nhận lo ngại này.**
> (2) deepseek-reasoner không tôn trọng tham số temperature, nên kết quả có thể không lặp lại được.

### 3.4 Phân tích mẫu lỗi (30 mẫu C dự đoán sai)

**Theo hướng lỗi:** 21 FP (đoán rise, thực tế fall) và 9 FN. Lỗi tập trung ở phía lạc quan.

| Nhóm lỗi | Mô tả | Số mẫu | ID mẫu |
|---|---|---|---|
| E1. Tin thực chất nhưng giá đi ngược | Factor rõ ràng, đúng tin (nâng hạng, M&A, phí mới…), nhưng thị trường đã phản ánh vào giá hoặc phản ứng ngược | 10 | 0, 3, 6, 23, 25, 26, 35, 41, 53, 55 |
| E2. Nhiễu bị diễn giải thành tín hiệu tăng | Tweet chỉ liệt kê ticker, watchlist, "trending", chỉ báo kỹ thuật vụn → model coi là "sự chú ý tăng = bullish" | 9 | 8, 13, 17, 29, 33, 38, 40, 44, 46 |
| E3. Heuristic giá không nhất quán | Lúc ngoại suy momentum, lúc đoán đảo chiều (bounce) với cùng một kiểu chuỗi giá | 4 | 7, 18, 31, 57 |
| E4. Không có tin liên quan / trùng ticker | Factor tự thừa nhận "no relevant news" → model rơi về ngoại suy giá | 3 | 12, 34, 47 |
| E5. Nhiễu vĩ mô bị gán cho cổ phiếu | Dự báo "crash", tweet có chữ "bearish" chung chung | 2 | 32, 56 |
| E6. Lập luận quá đà | Suy diễn thêm chi tiết phụ rồi đảo ngược tín hiệu chính | 2 | 16, 50 |

**Quan sát chính:**
- **E1 + E2 chiếm 19/30 lỗi.** E1 là giới hạn cố hữu của dự đoán chỉ dựa trên tin: tin tốt không đồng nghĩa giá tăng ngày hôm sau. E2 là lỗi của bước trích xuất factor: bị ép trả đủ k factor nên tạo factor từ nhiễu.
- **Heuristic giá mâu thuẫn:** chuỗi 4–5 phiên giảm có lúc được đọc là "momentum âm → fall" (#7 GE, #31 CVX), có lúc là "oversold → bounce" (#18 INTC, #57 GOOG, #9 D). Model **không có quy tắc nhất quán**, lý do được viết sau để biện minh cho dự đoán.
- 56/60 reasoning của C có nhắc đến chuỗi giá, nhưng chỉ 17/60 nhắc đến ngành/đối thủ (tức nội dung của relation). Relation hầu như **không được dùng** trong lập luận.

### 3.5 Chạy mở rộng (n = 60, đủ 4 phiên bản)

Raw logs: `results_extended/{repeat_r2, repeat_r3, k3, reasoner, anon_chat, anon_reasoner}/`. Bảng đầy đủ: [extended_results.md](extended_results.md), [metrics_summary_extended.csv](metrics_summary_extended.csv).

**(a) Repeat toàn pipeline** (deepseek-chat, k = 5, temperature = 0, `--no-cache`, 3 run độc lập):

| Phiên bản | ACC run 1 / 2 / 3 | ACC mean ± sd | Dự đoán giống hệt cả 3 run |
|---|---|---|---|
| A | 0.533 / 0.533 / 0.500 | 0.522 ± 0.016 | 55/60 |
| B | 0.450 / 0.450 / 0.450 | 0.450 ± 0.000 | 55/60 |
| C | 0.500 / 0.467 / 0.483 | 0.483 ± 0.014 | 54/60 |
| S | 0.583 / 0.567 / 0.567 | 0.572 ± 0.008 | 57/60 |

- Temperature = 0 **không** đảm bảo lặp lại: factor text giống hệt giữa hai run chỉ 4–6/60, relation gần như 0/60. Khoảng 5–6 mẫu (≈ 9%) đổi dự đoán C.
- Dao động ACC giữa các run (±1.5 điểm %) nhỏ hơn nhiều so với chênh lệch giữa các phiên bản và so với CI 95%. Thứ tự A, B, C, S không thay đổi đáng kể. Majority-vote 3 run của C: 0.450.

**(b) k = 3 vs k = 5** (n = 60): B 0.533 vs 0.450 (p = 0.18), C 0.533 vs 0.500 (p = 0.69). k = 3 nhỉnh hơn nhẹ nhưng không có ý nghĩa. Kết luận cũ "k không quan trọng" được giữ nguyên, và k = 3 ít nhiễu hơn một chút.

**(c) deepseek-chat vs deepseek-reasoner** (n = 60):

| Phiên bản | chat ACC | reasoner ACC | McNemar p |
|---|---|---|---|
| A | 0.533 | 0.650 | 0.21 |
| B | 0.450 | 0.717 | < 0.001 |
| C | 0.500 | 0.700 | 0.023 |
| S | 0.583 | 0.533 | 0.45 |

**(d) Ẩn ticker / tên công ty / ngày** (kiểm tra rò rỉ do ghi nhớ):

| Model | A | B | C | S |
|---|---|---|---|---|
| deepseek-chat (gốc → ẩn) | 0.533 → 0.483 | 0.450 → 0.517 | 0.500 → 0.500 | 0.583 → 0.500 |
| deepseek-reasoner (gốc → ẩn) | 0.650 → 0.533 | 0.717 → 0.500 | 0.700 → 0.550 | 0.533 → 0.600 |

- Với **reasoner**, ACC giảm 12–22 điểm % khi ẩn danh (B: p = 0.015, C: p = 0.108). Reasoner ẩn danh (C = 0.550, MCC 0.103) gần với mức ngẫu nhiên. **Phần lớn lợi thế của reasoner đến từ việc nhận ra mã và ngày**, chưa chắc từ việc hiểu tin.
- Với **chat**, ACC thay đổi nhỏ và không có hướng nhất quán (C không đổi), phù hợp với việc chat ít ghi nhớ hơn.
- Ẩn danh chưa hoàn hảo: 4/60 (chat) và 2/60 (reasoner) mẫu vẫn bị output nhắc tên công ty thật. Mặc dù vậy, mức ảnh hưởng này quá nhỏ để giải thích sự sụt giảm trên.
- Cảnh báo: tweet còn chứa chi tiết đặc trưng (sản phẩm, CEO), nên ẩn danh ở đây là ước lượng **cận dưới** của rò rỉ.

---

## 4. Phân tích định tính – chấm điểm 15 case

**Thang điểm (1–5):**
- **Dễ đọc:** factor có ngắn gọn, rõ nghĩa, người không chuyên hiểu được không.
- **Liên quan giá:** factor có phải thông tin thực chất về doanh nghiệp, đủ khả năng làm giá biến động không. 1 = nhiễu/spam, 5 = catalyst rõ.
- **Hợp lý của lập luận:** reasoning của C có nhất quán với factor và giá, không mâu thuẫn, không bịa không.

> Điểm do một người chấm (AI hỗ trợ) dựa trên output nguyên văn ở [phụ lục](qualitative_report.md). Nên có thêm 1–2 người chấm độc lập để tính độ đồng thuận (ví dụ Cohen's κ).

| # | Mẫu | Label | A/B/C/S | C đúng? | Dễ đọc | Liên quan giá | Lập luận | Ghi chú ngắn |
|---|---|---|---|---|---|---|---|---|
| 1 | AAPL 2014-04-25 | rise | R/R/R/R | ✅ | 5 | 5 | 4 | Icahn, buyback, split 7:1 – catalyst rõ |
| 2 | D 2015-10-05 | rise | R/F/R/F | ✅ | 4 | 1 | 2 | Không có tin; "revert upward" vô căn cứ, đúng nhờ may |
| 3 | D 2014-03-04 | rise | R/R/R/R | ✅ | 4 | 3 | 3 | 5 factor lặp lại 1 tweet kỹ thuật |
| 4 | GE 2016-01-11 | rise | R/F/F/R | ❌ | 3 | 2 | 3 | Factor mơ hồ; ngoại suy momentum |
| 5 | VZ 2015-11-16 | rise | F/F/F/F | ❌ | 5 | 4 | 4 | Tin xấu rõ nhưng giá tăng (E1) |
| 6 | GOOG 2014-06-04 | fall | R/R/R/R | ❌ | 5 | 3 | 2 | "Oversold bounce"; relation lỗi thời gian |
| 7 | AAPL 2015-10-19 | rise | R/F/R/R | ✅ | 4 | 3 | 3 | B→C đổi đúng, nhưng không nhờ relation |
| 8 | C 2014-10-06 | fall | R/R/R/F | ❌ | 4 | 1 | 2 | Không có tin; ngoại suy 2 phiên tăng |
| 9 | CSCO 2014-07-28 | fall | R/R/R/R | ❌ | 3 | 1 | 2 | Factor = "được nhắc trong watchlist" |
| 10 | T 2015-10-08 | rise | R/F/F/F | ❌ | 4 | 3 | 3 | Bỏ qua dividend 5.64%; "áp lực từ VZ" lấy từ relation |
| 11 | CVX 2015-03-02 | fall | R/R/F/F | ✅ | 4 | 2 | 3 | Factor ETF/ngành chung chung |
| 12 | INTC 2014-06-16 | rise | R/R/R/R | ✅ | 5 | 5 | 5 | Nâng dự báo, đỉnh 10 năm – trường hợp lý tưởng |
| 13 | CSCO 2016-03-04 | fall | R/R/R/R | ❌ | 5 | 4 | 3 | M&A Leaba thật nhưng giá giảm (E1) |
| 14 | FB 2014-09-05 | rise | R/R/R/R | ✅ | 4 | 3 | 4 | Factor 1 (cybersecurity) lạc đề |
| 15 | V 2015-10-19 | rise | R/R/R/R | ✅ | 3 | 1 | 2 | Factor = đồng xuất hiện ticker; dựa vào Apple Pay/Apple Card (lỗi thời gian) |

**Tổng hợp:**

| Nhóm | n | Dễ đọc | Liên quan giá | Lập luận |
|---|---|---|---|---|
| Tất cả | 15 | **4.13** | **2.73** | **3.00** |
| C đúng | 8 | 4.13 | 2.88 | 3.25 |
| C sai | 7 | 4.14 | 2.57 | 2.71 |

**Nhận xét:**
- **Dễ đọc cao và đồng đều (≈4.1).** Đây là điểm mạnh thật của SKGP: factor viết dạng câu ngắn, rõ nghĩa, tốt hơn nhãn "positive/negative" của Sentiment.
- **Độ liên quan đến giá thấp (2.7).** 5/15 case có factor gần như toàn nhiễu (điểm 1). Factor *dễ đọc* chưa chắc đã *mang thông tin*.
- **Điểm chất lượng chỉ chênh nhẹ giữa case đúng và sai (+0.3 đến +0.5).** Có case lập luận rất hợp lý nhưng vẫn sai (#5 VZ, 4/4/4), và case lập luận yếu nhưng vẫn đúng (#2 D, #15 V). **Lời giải thích hợp lý không đồng nghĩa với dự đoán đúng.**

---

## 5. Case studies chi tiết (6 case)

### Case Study 1 – INTC 2014-06-16 ✅: trường hợp lý tưởng của SKGP
- **Giá 5 ngày:** F R F R R → **Label: rise**. A/B/C/S đều đúng.
- **Factors:** (1) Intel nâng dự báo, cổ phiếu tăng >6%; (2) đỉnh 10 năm bất chấp lo ngại "PC đã chết"; (3) Topeka nâng giá mục tiêu lên $34; (4) dẫn dắt Dow; (5) SOX tăng 16/17 phiên.
- **Reasoning C:** *"Intel just raised forecasts and jumped over 6% to a 10-year high, with an analyst price target hike and strong semiconductor sector momentum…"*
- **Đánh giá:** Cả 5 factor đều là catalyst thật, đúng thời điểm, liên quan trực tiếp đến giá. Lập luận nối được factor, ngành (SOX) và đà giá. Khi tin tức chất lượng cao, SKGP cho lời giải thích đúng như paper mô tả. Tuy vậy Sentiment cũng đúng với lập luận tương tự, nên ở mẫu "dễ" này SKGP **không có lợi thế về độ chính xác**.

### Case Study 2 – AAPL 2015-10-19 ✅ (B sai → C đúng): Relation có thật sự giúp?
- **Giá:** F R F R F → **Label: rise**. A = R, **B = F**, C = R, S = R.
- **Factors:** ghi chú thận trọng (iPhone hụt 10 triệu máy); Siri; phân tích kỹ thuật thấy cơ hội mua; thương hiệu; nhóm tech.
- **Relation:** *"News about MSFT, AMZN, and GOOG can move AAPL… particularly around **AI investment**, cloud growth…"* (bối cảnh 2023+, không phải 2015).
- **Reasoning C:** *"Despite the cautious iPhone sales note… technical analysis flags a buying opportunity, while positive sentiment around Siri and brand strength supports a rebound."*
- **Đánh giá:** C đổi đúng so với B, nhưng **reasoning không nhắc gì đến relation**. Lý do vẫn chỉ dùng factor và giá như B. Nhiều khả năng việc đổi dự đoán đến từ **nhiễu do prompt dài hơn** (thêm một đoạn văn làm lệch cân bằng trong một case vốn giằng co), chứ không phải từ kiến thức quan hệ. 4/5 lần "Relation sửa đúng" trong toàn tập (#14, #15, #37, #48) có cùng đặc điểm. → Claim 2 **chưa có bằng chứng cơ chế**.

### Case Study 3 – T (AT&T) 2015-12-02 ❌ (C sai, S đúng): tweet nhiễu và ticker ngắn
- **Giá:** F R R R R → **Label: fall**. A = F, B = F, **C = R**, S = F.
- **Factors:** *"No substantive financial information about stock T… DJ promotion… #RT2GAIN spam… adult clickbait…"* (cả 5 factor đều xác nhận không có tin).
- **Reasoning C:** *"Four consecutive up days… positive short-term momentum, and the news contains no negative fundamental catalysts."*
- **Reasoning S:** *"Tweets are unrelated spam… sentiment neutral… no bullish signal"* → fall.
- **Đánh giá:** Ticker `$T` bị trùng với vô số tweet không liên quan. Factor extraction trung thực khi báo "không có tin", nhưng prompt bắt buộc đủ 5 dòng nên sinh 5 câu vô nghĩa. C chuyển sang ngoại suy momentum. Đây là lỗi của **dữ liệu và thiết kế prompt** chứ không phải lỗi lập luận. Nên thêm bước lọc liên quan, hoặc cho phép trả "N/A".

### Case Study 4 – VZ 2015-11-16 ❌ (cả 4 sai): lập luận đúng, kết quả sai
- **Giá:** F F R F F → **Label: rise**. A/B/C/S đều = fall.
- **Factors:** phí kích hoạt $20 cao hơn đối thủ; phí roaming $10/ngày; T-Mobile tặng video miễn phí; khiếu nại về xử lý iPhone bị trộm.
- **Reasoning C:** *"The news is predominantly negative… and the stock has fallen in 4 of the last 5 sessions, suggesting continued downward momentum."*
- **Đánh giá:** Factor rõ ràng, đúng sự thật, liên quan đến doanh thu (4/5). Lập luận logic. Tuy vậy giá vẫn tăng, có thể vì phí mới **tăng ARPU** (thị trường đọc là tích cực) hoặc vì hồi kỹ thuật sau chuỗi giảm. Case này cho thấy **giới hạn cố hữu** (nhóm E1): LLM gán cảm xúc "khách hàng" (phí cao = xấu) thay vì góc nhìn "nhà đầu tư" (phí cao = doanh thu). Factor dễ đọc giúp người dùng **phát hiện** được điểm sai này, và đó chính là giá trị giải thích mà paper nhấn mạnh.

### Case Study 5 – GOOG 2014-06-04 ❌: relation lỗi thời gian + heuristic "oversold"
- **Giá:** F F F F F → **Label: fall**. A/B/C/S đều = rise.
- **Factors:** chi >$1 tỷ cho vệ tinh internet; Apple Spotlight bỏ Google sang Bing; Amazon có thể mua Groupon; Google Glass trên CNBC; dòng điện thoại mới của Verizon.
- **Relation:** nhắc đến **Apple ATT, Meta, AI/cloud competition, Alphabet**, tất cả là bối cảnh sau 2014.
- **Reasoning C:** *"After five consecutive down days, GOOG is likely oversold and due for a technical bounce…"*
- **Đánh giá:** (1) Relation đưa vào kiến thức **tương lai** so với ngày dự đoán. Ở đây nó không trực tiếp quyết định kết quả, nhưng về phương pháp đây là **rò rỉ thông tin** cần loại bỏ, ví dụ ràng buộc "chỉ dùng kiến thức trước ngày X". (2) Với cùng chuỗi 5 phiên giảm, mẫu #9 D đoán bounce (đúng), mẫu #57 GOOG đoán bounce (sai), còn #7 GE (4/5 giảm) lại đoán tiếp tục giảm. Heuristic giá được chọn **tùy tiện** (nhóm E3). (3) Factor 2 (mất hợp đồng search với Apple) là tin xấu thực chất nhưng bị gạt đi bằng một câu.

### Case Study 6 – CSCO 2015-09-02 ❌ (B, C sai; A, S đúng): lập luận quá đà
- **Giá:** R R F F F → **Label: rise**. A = R, **B = F, C = F**, S = R.
- **Factors:** (1) Bernstein nhắc lại khuyến nghị BUY; (2) *"Analyst's average return track record is negative at -1.4%"*; (3–5) nhắc chung với AAPL/IBM.
- **Reasoning C:** *"Despite the BUY reiteration, the analyst's negative track record weakens its signal, and the stock has already fallen for three consecutive days…"*
- **Đánh giá:** Factor 2 là một dòng metadata vụn (từ trang kiểu TipRanks) nhưng được nâng lên thành "factor" ngang hàng với khuyến nghị BUY. Từ đó model lập luận phủ định tín hiệu chính. Sentiment không có bước trung gian này nên đơn giản đọc "BUY = tích cực" và đúng. **Bước trích factor có thể khuếch đại chi tiết phụ**. Cơ chế tương tự giải thích vì sao A → B làm sai 12 mẫu nhưng chỉ sửa đúng 7.

---

## 6. Kết luận

1. **Định lượng:** Trên 60 mẫu với deepseek-chat, SKGP (C) đạt ACC 0.500 / MCC 0.000, không hơn mức ngẫu nhiên và thấp hơn baseline Sentiment (0.583 / 0.185). Ablation chỉ tái hiện được chiều B → C (rất yếu), không tái hiện được A → B. Không có khác biệt nào có ý nghĩa thống kê.
2. **Định tính:** Factor **dễ đọc** (4.1/5) và giúp truy vết lỗi lập luận (Case 4, 6). Đây là phần tái hiện được rõ nhất của paper. Tuy nhiên **độ liên quan đến giá thấp** (2.7/5) do tweet StockNet nhiễu và prompt ép đủ k factor.
3. **Robustness:** (i) Chỉ bước dự đoán cuối ổn định 100% ở temperature = 0. Chạy lại toàn pipeline cho dao động ACC ±1.5 điểm % và 5–6/60 mẫu đổi dự đoán C. (ii) k = 3 và k = 5 tương đương (p > 0.18). (iii) Reasoner đạt C = 0.700 so với 0.500 của chat, nhưng khi ẩn ticker và ngày chỉ còn 0.550. Vì vậy phần lớn cải thiện đến từ **ghi nhớ**, không phải từ năng lực suy luận trên tin tức.
4. **Vấn đề phương pháp cần sửa nếu chạy tiếp:**
   - Relation prompt cần nhận **nội dung tin tức** và ràng buộc thời gian (tránh kiến thức sau ngày dự đoán, đang xuất hiện ở ≥25/60 mẫu).
   - Cho phép factor extraction trả "không có factor liên quan" thay vì ép đủ k.
   - Lọc tweet trùng ticker ngắn (`$D`, `$T`, `$C`).
   - ~~Thêm bản ẩn ticker/ngày để kiểm tra rò rỉ do ghi nhớ.~~ Đã làm ở §3.5(d).
   - Tăng n lên ≥ 300 để có đủ power thống kê.
