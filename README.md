# Orderly - ITA203

Ứng dụng FastAPI quản lý đơn hàng, phân loại ưu tiên bằng TF-IDF + Logistic Regression và soạn bản nháp email bằng **Gemini** qua BackgroundTasks.

Giao diện được viết bằng HTML/Jinja2, CSS và JavaScript thuần: điều hướng ngang, bảng đơn hàng trên desktop, thẻ đơn trên mobile, biểu đồ phân bổ ưu tiên và hộp thoại xác nhận xóa. Không dùng thư viện giao diện hoặc framework JavaScript.

**Trạng thái:** đã triển khai tại https://ita203-orderly.vercel.app, kết nối Supabase và kiểm tra Gemini soạn email thật thành công. Xem [bằng chứng triển khai](docs/DEPLOYMENT.md). Đề gốc yêu cầu OpenAI; phiên bản này dùng Gemini theo yêu cầu thay đổi của người dùng.

## Chạy trên Windows

Yêu cầu Python 3.11 hoặc 3.12. Từ thư mục dự án:

```powershell
.\run.ps1
```

Script cài thư viện trong `.venv`, tạo `.env` nếu chưa có và chạy web tại http://127.0.0.1:8000. Mở `.env`, sao chép giá trị `APP_API_KEY` vào màn hình đăng nhập. File này chứa khóa riêng và không có trong gói nộp.

Nếu PowerShell chặn chạy script, dùng các lệnh sau:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\setup_local.py
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Nếu môi trường Python không có pip nhưng có `uv`, thay lệnh cài bằng:

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

SQLite tự tạo bảng khi ứng dụng khởi động local. Để thêm 8 đơn giả lập vào database trống:

```powershell
.\.venv\Scripts\python.exe scripts\seed_demo.py
```

Script không tự thêm trùng và không gọi Gemini. Với đơn demo High, mở chi tiết và bấm **Thử soạn email**.

## Bật Gemini

1. Tạo API key tại [Google AI Studio](https://aistudio.google.com/apikey).
2. Điền `GEMINI_API_KEY` trong `.env` rồi khởi động lại server.
3. Giữ `GEMINI_MODEL=gemini-flash-latest` hoặc chọn model được tài khoản của bạn hỗ trợ.
4. Tạo đơn: “Cần giao gấp laptop trong hôm nay để kịp công việc”. Mở chi tiết để theo dõi log.

Ứng dụng dùng `google-genai`, `client.aio.models.generate_content` và giới hạn thời gian gọi. Email chỉ là bản nháp, không được gửi tự động. Khi thiếu khóa, log có trạng thái `skipped`; khi provider lỗi, trạng thái `failed`; có thể thử lại trên giao diện.

Mô tả đơn và tên khách được gửi tới Gemini để tạo bản nháp. Chỉ dùng dữ liệu giả lập khi trình diễn; cần có cơ sở phù hợp trước khi gửi dữ liệu khách hàng thật. [Tài liệu SDK](https://googleapis.github.io/python-genai/).

## Cấu hình

| Biến | Local | Triển khai |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./orders.db` | Supabase transaction pooler, PostgreSQL cổng 6543 |
| `APP_API_KEY` | Sinh bằng `setup_local.py` | Khóa ngẫu nhiên riêng, ít nhất 24 ký tự |
| `SESSION_SECRET` | Sinh bằng `setup_local.py` | Bí mật riêng, ít nhất 32 ký tự |
| `GEMINI_API_KEY` | Để trống nếu chưa có | Cần để soạn email thật |
| `GEMINI_MODEL` | `gemini-flash-latest` | Model Gemini có quyền sử dụng |
| `APP_ENV` | `development` | `production` |

Không commit `.env`; không nhập khóa vào mô tả đơn. Cookie phiên có chữ ký, SameSite Strict, hết hạn sau 8 giờ; production bật Secure. API chấp nhận header `X-API-Key`; thao tác từ phiên trình duyệt cần thêm CSRF token. Không có tài khoản mặc định hoặc khóa công khai.

## Thao tác trên web

- Tạo đơn, xem trước mức ưu tiên do ML dự đoán.
- Tìm theo tên/mô tả; lọc ưu tiên, trạng thái; phân trang 12 đơn.
- Mở mã đơn hoặc tên khách để sửa, đổi trạng thái, xóa.
- Xem lịch sử bản nháp, phiên bản đơn và lỗi soạn email.
- Thử soạn lại sau khi thêm Gemini key hoặc xử lý lỗi kết nối.

## Gọi API

Swagger ở http://127.0.0.1:8000/docs. Bấm **Authorize**, nhập `APP_API_KEY`.

```powershell
$headers = @{ 'X-API-Key' = $env:APP_API_KEY }
$body = @{
    customer_name = 'Nguyễn An'
    product_description = 'Cần giao gấp laptop trong hôm nay để kịp công việc'
    status = 'New'
} | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/orders -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

Trước ví dụ, đặt biến môi trường `APP_API_KEY` của terminal bằng giá trị riêng trong `.env` (file `.env` không tự nạp vào PowerShell). Không in giá trị khóa vào báo cáo.

| Endpoint | Chức năng |
|---|---|
| `GET /health` | Kiểm tra DB và trạng thái dịch vụ, không cần khóa |
| `GET /api/orders` | Danh sách; `q`, `priority`, `status`, `page`, `limit` |
| `POST /api/orders` | Tạo, dự đoán priority, xếp lịch email nếu High |
| `GET /api/orders/{id}` | Chi tiết |
| `PUT /api/orders/{id}` | Cập nhật toàn bộ trường đầu vào, phân loại lại khi mô tả đổi |
| `DELETE /api/orders/{id}` | Xóa đơn và log, trả 204 |
| `GET /api/orders/{id}/logs` | Lịch sử soạn email |
| `POST /api/orders/{id}/draft` | Thử lại bản nháp High, trả 202 |
| `POST /api/predict` | Nhận `product_description`, trả priority/confidence |

Đầu vào priority không do khách tùy chọn; mô hình quyết định. Trạng thái hợp lệ: `New`, `Processing`, `Completed`, `Cancelled`. API lỗi: 401 thiếu/sai khóa, 403 CSRF sai, 404 không có đơn, 409 không thể soạn bản nháp, 422 dữ liệu sai.

## Huấn luyện lại và kiểm thử

```powershell
.\.venv\Scripts\python.exe scripts\build_dataset.py
.\.venv\Scripts\python.exe scripts\train_model.py
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Pipeline gồm vectorizer và classifier được lưu chung vào `artifacts/priority_model.pkl`, load khi khởi tạo ứng dụng. Chỉ load file pickle đáng tin. Dữ liệu: **1.603 mẫu train + 52 mẫu test giả lập viết riêng**. Train mở rộng bằng mẫu câu và nhiều sản phẩm; có tiếng Việt không dấu, phủ định, giao hẹn xa, đơn trễ, số lượng và thời gian bảo hành. Kết quả chi tiết ở `artifacts/metrics.json`; confidence là điểm xác suất mô hình chưa được hiệu chỉnh, không phải bảo đảm chính xác.

Quy ước dữ liệu bài tập: yêu cầu nhận trong 24 giờ trở xuống → High; 2–7 ngày → Medium; trên 7 ngày → Low. Tiền xử lý chung trong `app/text_features.py` biểu diễn khoảng thời gian tương đối bằng đặc trưng, giúp tổng quát sang số chưa gặp khi train. Tuần/tháng/năm quy đổi xấp xỉ 7/30/365 ngày; đây là quy ước phân loại, không phải cam kết giao hàng. Nội dung yêu cầu xử lý vẫn ảnh hưởng kết quả: “nhận hàng trong 100 ngày nữa” → Low, “đơn trễ 100 ngày cần giải quyết gấp” → High. Chưa phân tích ngày lịch cụ thể hay mọi câu có nhiều mốc thời gian mâu thuẫn.

Sau khi train lại, khởi động lại tiến trình ứng dụng để nạp model mới; deployment đang chạy cần được triển khai lại. Train không thay đổi priority của các đơn đã lưu. Kiểm thử mới nhất: 33 tests passed; accuracy 52/52 trên test giả lập, không đại diện cho độ chính xác thực tế.

Kiểm tra giao diện tùy chọn bằng Playwright với Microsoft Edge đã cài:

```powershell
uv pip install --python .venv\Scripts\python.exe playwright
.\.venv\Scripts\python.exe scripts\check_ui.py
```

Server phải đang chạy và có dữ liệu từ `seed_demo.py`. Script tạo, sửa, xóa một đơn kiểm thử và lưu ảnh trong `docs/screenshots/`.

## Tài liệu và gói nộp

- [Báo cáo kỹ thuật](docs/BAO_CAO.md): kiến trúc, mô hình, bảo mật, kiểm thử và giới hạn.
- [Triển khai Vercel + Supabase](docs/DEPLOY.md).
- `python scripts/package_submission.py` tạo `dist/ITA203-Orderly.zip`, không kèm `.env`, database, môi trường Python hoặc PDF đề bài.

Trước khi nộp, bổ sung thông tin sinh viên/nhóm theo biểu mẫu lớp, link triển khai và bằng chứng Gemini thật sau khi có tài khoản. Hiểu và kiểm tra mã nguồn trước buổi bảo vệ; không mô tả kết quả giả lập là kết quả dịch vụ thực.
