# LLMFactor: phân tích và kiểm nghiệm SKGP

Dự án học thuật của nhóm về bài báo *LLMFactor: Extracting Profitable Factors through Prompts for Explainable Stock Movement Prediction* (Wang, Izumi và Sakaji, Findings of ACL 2024). Nhóm tổng hợp nội dung bài báo, xây pipeline thu thập dữ liệu và kiểm nghiệm các phiên bản prompt trên dữ liệu cổ phiếu.

> **Lưu ý:** Đây là dự án nghiên cứu/học tập, không phải công cụ tư vấn hay khuyến nghị đầu tư. Kết quả phân loại trên các tập dữ liệu của nhóm không chứng minh khả năng sinh lợi khi giao dịch.

## Cấu trúc thư mục

| Thư mục/tệp | Nội dung |
|---|---|
| `Kiểm nghiệm/src/` | Mã tiền xử lý, prompt, chạy thí nghiệm, đánh giá và phân tích robustness |
| `stock_dataset_pipeline/` | Mã thu thập và cân bằng dữ liệu |
| `Phân tích/` | Bản thảo và ghi chú phân tích bài báo (tài liệu Office được giữ ngoài Git) |
| `Kiểm nghiệm/` | Báo cáo, dữ liệu và kết quả làm việc (dữ liệu thô, cache, log và output được loại khỏi Git) |
| `Bao_cao_tong_ket_nhom_LLMFactor.docx` | Báo cáo tổng kết hiện tại |
| `.env.example` | Danh sách tên biến môi trường cần thiết; không chứa khóa thật |

## Yêu cầu

- Python 3.10 trở lên.
- API key phù hợp nếu chạy các bước gọi mô hình hoặc thu thập qua Finnhub.
- Dữ liệu đầu vào được cung cấp riêng. Tập dữ liệu, raw logs, cache API và kết quả JSON lớn không nằm trong repository.

## Cài đặt

### Pipeline thu thập dữ liệu

```powershell
cd stock_dataset_pipeline
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Chạy bộ thu thập RSS và Stocktwits:

```powershell
python run_collection.py
```

Để bổ sung tin qua Finnhub, thiết lập khóa trong phiên PowerShell rồi chạy:

```powershell
$env:FINNHUB_API_KEY = "<khóa của bạn>"
python run_finnhub_supplement.py
```

Tập dữ liệu tải về được ghi vào các thư mục `dataset/` và `final_dataset_balanced/`; các thư mục này được bỏ qua trong Git. Hãy kiểm tra điều khoản sử dụng của nguồn dữ liệu và API trước khi thu thập hoặc chia sẻ lại dữ liệu.

### Mã kiểm nghiệm SKGP

```powershell
cd "Kiểm nghiệm"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Các script trong `src/` cần dữ liệu đầu vào ở đúng đường dẫn mà từng script cấu hình. Dữ liệu 60 mẫu, tập 300 mẫu, cache và kết quả chạy không được lưu trong Git; cần chuẩn bị các tệp đó riêng trước khi chạy. Các script gọi API dùng biến môi trường như `DEEPSEEK_API_KEY`, `OPENAI_API_KEY` hoặc cấu hình Azure OpenAI tương ứng.

## Cấu hình khóa API

Sao chép `.env.example` thành `.env` để dùng làm danh sách cấu hình cá nhân. **Các script hiện đọc biến môi trường của hệ điều hành; chúng không tự nạp tệp `.env`.** Trên PowerShell có thể thiết lập biến trong phiên làm việc:

```powershell
$env:DEEPSEEK_API_KEY = "<khóa của bạn>"
$env:FINNHUB_API_KEY = "<khóa của bạn>"
```

Không commit `.env`, token, khóa API, cache phản hồi hoặc URL có chứa thông tin xác thực. Nếu khóa từng xuất hiện trong mã nguồn hoặc log đã chia sẻ, hãy thu hồi và tạo khóa mới trước khi sử dụng lại.

## Các phiên kiểm nghiệm

- **Lần 1:** 60 mẫu StockNet, các cấu hình Price only, Price + Factor, Full SKGP và Sentiment; có kiểm tra độ lặp lại, số lượng factor, backbone và ẩn danh.
- **Lần 2:** 300 mẫu cân bằng theo nhãn, gồm tập Clean và Noisy; chạy hai thiết kế Worker A/B.
- **Thử nghiệm bổ sung:** các kiểm tra trên tập con 60 mẫu, gồm reasoner và SKGP-v2. Đây là kết quả thăm dò, không thay thế đánh giá trên tập kiểm tra độc lập.

Các ký hiệu A/B/C/S không đồng nghĩa giữa mọi đợt. Khi trích dẫn kết quả, cần nêu đầy đủ tên cấu hình, tập dữ liệu, cỡ mẫu và mô hình. Báo cáo Word có bảng tổng hợp và các giới hạn phương pháp.

## Nguồn và trích dẫn

- Wang, M., Izumi, K. và Sakaji, H. (2024). [LLMFactor](https://aclanthology.org/2024.findings-acl.185/). Findings of ACL 2024.
- Xu, Y. và Cohen, S. B. (2018). [Stock Movement Prediction from Tweets and Historical Prices](https://aclanthology.org/P18-1183/). ACL 2018.
- [StockNet dataset repository](https://github.com/yumoxu/stocknet-dataset).

## Trước khi công khai repository

1. Thu hồi khóa Finnhub từng được ghi trực tiếp trong mã nguồn và chỉ sử dụng khóa mới qua biến môi trường.
2. Kiểm tra staged files bằng `git status` và rà soát secret, dữ liệu cá nhân, dữ liệu có điều khoản hạn chế và raw logs.
3. Xác nhận mọi tệp đầu vào cần tái lập được mô tả rõ, kể cả khi chúng không được phân phối trong repository.
4. Nhóm cần thống nhất giấy phép sử dụng trước khi thêm tệp `LICENSE`; repository hiện chưa tuyên bố giấy phép.

