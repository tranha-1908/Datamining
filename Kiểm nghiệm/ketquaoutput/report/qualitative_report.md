# Bao cao Thuc nghiem LLMFactor SKGP

## 1. Bang Tong hop ACC / MCC

| Phien ban | ACC | MCC | N mau | So dung |
|-----------|-----|-----|-------|---------|
| A (Price only) | 0.5333 | 0.0981 | 60 | 32 |
| B (Price+Factor) | 0.4500 | -0.1048 | 60 | 27 |
| C (Full SKGP) | 0.5000 | 0.0000 | 60 | 30 |
| Sentiment | 0.5833 | 0.1849 | 60 | 35 |

---

## 2. Nhan xet Ket qua (doi chieu voi claim paper)

**Claim 1** – Factor cai thien so voi Price only (A→B):
- ACC: 0.5333 → 0.45
- MCC: 0.0981 → -0.1048
- _Nhan xet_: [dien sau khi co ket qua]

**Claim 2** – Relation tiep tuc cai thien (B→C):
- ACC: 0.45 → 0.5
- MCC: -0.1048 → 0.0
- _Nhan xet_: [dien sau khi co ket qua]

**Claim 3** – Factor de hieu hon Sentiment (C vs S):
- ACC: 0.5 vs 0.5833
- _Nhan xet dinh tinh_: [dien sau phan tich case study]

---

## 3. Phan tich Dinh tinh – 15 Case Studies

> Cot danh gia (Do de doc / Do lien quan / Chat luong ly do) dien thu cong sau khi doc.

### Case #1 — AAPL (2014-04-25) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Carl Icahn believes AAPL remains meaningfully undervalued
2. Increased buyback program and strong results please Icahn
3. Analysts debate whether to short AAPL amid tough comparisons
4. June 4 deadline to buy AAPL before 7-for-1 split
5. Ukraine crisis killing AAPL-led NASDAQ rally
```

**Relation context:**
> AAPL is in the Technology sector, specifically consumer electronics and software services. News about FB (social media/advertising) and PCLN (online travel) would likely have limited direct impact on AAPL, as they operate in different industries, though broad tech-sector sentiment or consumer spendi

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: Strong positive momentum (4 of 5 up days) combined with Icahn's bullish undervaluation stance, a raised buyback, and anticipation of the 7-for-1 split support near-term buying pressure, outweighing the Ukraine-related macro drag.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #2 — D (2015-10-05) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | fall |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. No clear news about stock D appears in the provided tweets.
2. Tweets reference Argentine sovereign bond maturities and dollar shortages.
3. Mentions of corruption allegations involving Kirchnerist officials.
4. Most content discusses A$AP Rocky's song "L$D," unrelated to stock D.
5. No identifiable company-specific catalysts or financial disclosures for stock D.
```

**Relation context:**
> Dominion Energy (D) is a regulated electric and gas utility operating primarily in Virginia and South Carolina. No related companies were specified in the query, so there is no specific peer or partner news to assess; absent that, D's stock is typically driven by its own earnings, rate case outcomes

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: With no company-specific negative news and a mixed recent price pattern, the stock is likely to revert upward; regulated utilities like Dominion are typically stable and driven by sector trends rather than the unrelated news items mentioned.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #3 — D (2014-03-04) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Dominion Resources $D showing bullish technicals
2. Technical support level identified at $68.71
3. Bullish technical signals may attract buyers
4. Support at $68.71 could limit downside price movement
5. Positive technical momentum may influence stock price upward
```

**Relation context:**
> Dominion Energy (D) is a regulated electric and gas utility operating primarily in Virginia and South Carolina. No related companies were specified in the query, so there is no specific peer or partner news to assess; absent that, D's stock is typically driven by its own earnings, rate case outcomes

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: Despite five consecutive down days, news highlights bullish technicals and a support level at $68.71 that could limit further downside, suggesting a potential bounce.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #4 — GE (2016-01-11) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | fall |
| C – Full SKGP | fall |

**Factors trich xuat:**
```
1. Dividend stock analysis update may influence income investor sentiment
2. Retail investor buying activity at $9 price level suggests support interest
3. Social media stock opinions and PulseStream commentary affect sentiment
4. Institutional position disclosure by Pegasus Partners signals confidence
5. Trading ideas and market commentary mentions drive short-term attention
```

**Relation context:**
> GE is a diversified industrial conglomerate spanning aerospace, power, and renewable energy. News about BAC (banking) and SNY (healthcare) has limited direct operational impact on GE, though broad financial-sector sentiment from BAC can affect GE's cost of capital and credit conditions, while SNY is

**Reasoning cua Full SKGP:**
> Prediction: fall
Reasoning: Four of the last five trading days showed price declines, indicating negative short-term momentum, and the news factors are mostly sentiment-driven with no strong positive catalyst to reverse the downtrend.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #5 — VZ (2015-11-16) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | fall |
| B – Price+Factor | fall |
| C – Full SKGP | fall |

**Factors trich xuat:**
```
1. Verizon charges $20 phone activation fee, higher than rivals
2. Verizon's $10 daily international roaming fee may deter travelers
3. T-Mobile's free video offer creates competitive pressure on Verizon
4. New $20 activation fee rollout could affect customer acquisition
5. Customer complaints over iPhone theft handling may hurt brand sentiment
```

**Relation context:**
> VZ operates in the telecommunications sector, specifically wireless and broadband services. News about AT&T (T) often affects VZ through competitive dynamics—pricing moves, subscriber trends, or promotional activity at T can pressure VZ's margins or market share, and both stocks frequently trade in 

**Reasoning cua Full SKGP:**
> Prediction: fall
Reasoning: The news is predominantly negative—higher activation fees than rivals, roaming fees that may deter customers, competitive pressure from T-Mobile, and brand sentiment risk from iPhone theft complaints—and the stock has fallen in 4 of the last 5 sessions, suggesting continued downward momentum.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #6 — GOOG (2014-06-04) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | fall (0) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Google plans to spend upwards of $1 billion on satellites to extend Internet access
2. Apple's Spotlight search drops Google in favor of Microsoft's Bing
3. Amazon's potential Groupon acquisition raises question of Google or Facebook stepping in
4. Google Glass product placement and media coverage on CNBC
5. Verizon's new smartphone lineup could benefit Google's Android ecosystem
```

**Relation context:**
> GOOG (Alphabet) operates in the communication services sector, primarily in digital advertising, search, cloud computing, and AI. News about AAPL, FB (Meta), and AMZN can affect GOOG through shared advertising market dynamics, regulatory developments affecting Big Tech broadly, and AI/cloud competit

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: After five consecutive down days, GOOG is likely oversold and due for a technical bounce, while the $1B satellite Internet initiative and Verizon Android momentum provide mildly positive catalysts despite the Apple-Bing search setback.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #7 — AAPL (2015-10-19) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | fall |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Analyst cautious note predicts iPhone sales shortfall of 10 million units
2. Siri and microphone embedding could drive next major customer service platform
3. Technical analysis suggests current price presents another buying opportunity
4. Apple positioned as more than tech, enhancing brand loyalty and sentiment
5. Grouped tech giant tickers highlight AAPL within sector trading trends
```

**Relation context:**
> AAPL operates in the consumer electronics and technology sector, spanning hardware (iPhone, Mac), software, and digital services. News about MSFT, AMZN, and GOOG can move AAPL through shared sector sentiment—particularly around AI investment, cloud growth, and regulatory scrutiny—since these mega-ca

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: Despite the cautious iPhone sales note, the stock has shown alternating moves and technical analysis flags a buying opportunity, while positive sentiment around Siri and brand strength supports a rebound.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #8 — C (2014-10-06) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | fall (0) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. No substantive financial or company-specific news about Citigroup ($C) appears in the tweets.
2. Tweets reference unrelated tickers ($BCRX, $XHB) and slang, offering no material catalyst for $C.
3. Social media chatter is dominated by music/entertainment content, not stock analysis or earnings data.
4. Absence of analyst commentary, guidance, or macro updates limits any directional price signal
```

**Relation context:**
> C (Citigroup) is a diversified global financial services firm in the banking sector, spanning institutional banking, markets, and consumer/wealth management. No related companies were specified in the query, so there is no specific news-driven relationship to assess; absent named peers, C's stock is

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: After three consecutive declines followed by two up days, the stock shows short-term momentum turning positive, and the absence of negative news or catalysts suggests continuation of this rebound.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #9 — CSCO (2014-07-28) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | fall (0) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. CSCO listed among potential stock winners alongside RGLD, TFM, DO
2. CSCO mentioned in breakout watch with LEA and DO
3. CSCO appears in chart-focused stock mentions with ZNGA, CBS, STLD
4. CSCO referenced in investor ask/query context with ABBV, SIRI, SEGI
5. Repeated inclusion in momentum and watchlist tweets signals heightened retail attention
```

**Relation context:**
> CSCO operates in the technology sector, specifically as a networking hardware and software provider. ABBV is a pharmaceutical company in an unrelated sector, so news about ABBV would generally have no direct operational or competitive impact on CSCO; any co-movement would reflect broad market factor

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: The stock has positive momentum with two consecutive up days, and repeated mentions in breakout/momentum watchlists suggest heightened retail interest that could carry into the next session.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #10 — T (2015-10-08) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | fall |
| C – Full SKGP | fall |

**Factors trich xuat:**
```
1. AT&T identified as slowest carrier in NYC RootMetrics network performance report
2. AT&T offers highest dividend yield (5.64%) among Dow Jones Industrial Average stocks
3. High Performance Beverage Co. investor opinions mention AT&T ticker $T
4. AT&T appears alongside VIX futures ETN and gold miner ETF in trading commentary
5. AT&T listed among miscellaneous stock tickers in Turquoise Hill dail
```

**Relation context:**
> T (AT&T) is in the telecommunications sector, providing wireless, broadband, and media services. News about VZ (Verizon), a direct competitor in wireless and broadband, can affect T through sector sentiment and read-through on pricing, subscriber trends, and capex; for example, stronger VZ subscribe

**Reasoning cua Full SKGP:**
> Prediction: fall
Reasoning: The stock has fallen in three of the last five sessions, and negative news about AT&T being the slowest carrier in NYC weighs on sentiment, while competitive pressure from Verizon in the telecom sector adds downside risk.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #11 — CVX (2015-03-02) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | fall (0) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | fall |

**Factors trich xuat:**
```
1. Oil services firms hardest hit, potentially signaling deep value in energy sector
2. Market direction uncertainty as traders debate whether markets head higher or lower
3. Oil price movements via USO impacting integrated energy majors like CVX
4. Sector peer performance (XOM, SLB, HAL) influencing CVX sentiment
5. Broad market ETF flows (SPY, QQQ, DIA) affecting large-cap energy stocks
```

**Relation context:**
> CVX (Chevron) is an integrated oil and gas major in the energy sector. News about AMZN, VZ, and V—companies in e-commerce/cloud, telecom, and payments, respectively—has no direct operational or competitive bearing on CVX; any effect would be indirect, such as broad market sentiment, interest rates, 

**Reasoning cua Full SKGP:**
> Prediction: fall
Reasoning: The stock fell in 3 of the last 5 sessions, and uncertainty around oil prices and broad market direction weighs on integrated energy majors like CVX. Weak oil services sentiment and mixed sector signals suggest continued near-term pressure.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #12 — INTC (2014-06-16) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Intel raises forecasts, causing stock to jump more than 6%
2. Intel hits 10-year high, defying PC-is-dead concerns
3. Topeka Capital Markets increases Intel price target to $34.00
4. Intel leads the Dow higher in the day's trading
5. Semiconductor sector ($SOX) rallies, finishing higher in 16 of 17 sessions
```

**Relation context:**
> Intel (INTC) is a semiconductor company in the technology sector, designing and manufacturing CPUs and related chips. News about Apple (AAPL) is highly relevant to INTC because Apple is both a major customer (historically using Intel chips in Macs) and increasingly a competitor via its own custom si

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: Intel just raised forecasts and jumped over 6% to a 10-year high, with an analyst price target hike and strong semiconductor sector momentum (SOX up in 16 of 17 sessions), suggesting continued positive follow-through on the next trading day.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #13 — CSCO (2016-03-04) [**SAI**]

| Truong | Gia tri |
|--------|---------|
| Label thuc | fall (0) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Cisco acquiring Leaba Semiconductor for $320m cash and equity
2. Buying growth to compete in competitive semiconductor sector
3. Acquisition of Israeli networking chipmaker Leaba Semiconductor
4. Cisco's business transition monitored as potential stock driver
5. Competitive pressure from peers like IBM, Microsoft, VMware, Juniper
```

**Relation context:**
> CSCO is in the technology sector, specifically networking hardware and infrastructure (routers, switches, security). News about MSFT and AMZN—particularly their cloud capex and AI data-center buildouts—can affect CSCO because both are major cloud providers whose infrastructure spending influences de

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: The recent pullback after two up days suggests consolidation rather than a downtrend, and the Leaba Semiconductor acquisition signals Cisco's strategic push into growth areas, which can support sentiment. Mixed cloud capex signals add uncertainty, but the news flow leans mildly positive for the next session.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #14 — FB (2014-09-05) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. Demand for cybersecurity rises after celebrity nude photo hacking incidents
2. Top-performing funds favor Facebook as a leading stock pick
3. Facebook's remarkable stock ascent since its disastrous IPO
4. Institutional buying signals detected in Facebook's tape activity
5. Facebook's vast opportunities for future growth
```

**Relation context:**
> FB (Meta Platforms) operates in the Communication Services sector, specifically within social media and digital advertising. News about AAPL, GOOG, and T can materially affect FB: Apple's privacy changes (ATT) and Google's ad-tech/cookie policies directly impact FB's ad targeting and revenue, while 

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: The news flow is strongly positive—top funds favoring FB, institutional buying signals, and optimism about post-IPO growth—and the recent price pattern shows more up days than down, suggesting continued upward momentum.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

### Case #15 — V (2015-10-19) [Dung]

| Truong | Gia tri |
|--------|---------|
| Label thuc | rise (1) |
| A – Price only | rise |
| B – Price+Factor | rise |
| C – Full SKGP | rise |

**Factors trich xuat:**
```
1. V mentioned alongside emerging markets ETF EEM, signaling macro sentiment linkage
2. V grouped with Goldman Sachs P/E ratio discussion, highlighting valuation comparisons
3. V appears in Netflix volume tweet, indicating trading activity chatter
4. V listed with Fitbit current price tweet, reflecting retail investor attention
5. V tagged in Goldcorp shares tweet, showing cross-sector mention mom
```

**Relation context:**
> V (Visa) operates in the financial services sector, specifically the payments technology and card network industry. News about AAPL can affect V because Apple Pay runs over Visa's network, and Apple's expansion into payments (e.g., Apple Card, tap-to-pay) can influence transaction volumes and compet

**Reasoning cua Full SKGP:**
> Prediction: rise
Reasoning: Four of the last five sessions were positive, showing strong short-term momentum, and Visa's complementary link to Apple Pay/digital payments supports transaction volume growth. The mixed news mentions are mostly neutral chatter rather than negative catalysts.

| Tieu chi danh gia | Diem (1-5) | Ghi chu |
|-------------------|-----------|---------|
| Do de doc cua Factor | ___ | _____ |
| Do lien quan den bien dong gia | ___ | _____ |
| Chat luong ly do (hop ly?) | ___ | _____ |

---

## 4. Han che & Luu y

- Mau nho (n=60): ket qua thong ke co the bi anh huong boi may rui
- Model khac phien ban paper goc
- Khong chay full 4 dataset
- Cache dam bao khong goi lai API nhung ket qua co the khac khi thay doi prompt nho