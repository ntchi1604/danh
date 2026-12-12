# Triển khai Vercel và Supabase

Đã triển khai thành công tại https://ita203-orderly.vercel.app. Xem [kết quả kiểm tra production](DEPLOYMENT.md). Các bước bên dưới dùng để tái triển khai.

## 1. Tạo Supabase

1. Tạo project, lưu mật khẩu database vào nơi riêng.
2. Chọn **Connect → Transaction pooler**, lấy chuỗi kết nối cổng **6543**.
3. Dùng dạng URL cho SQLAlchemy/psycopg:

```text
postgresql+psycopg://postgres.PROJECT_REF:PASSWORD_URL_ENCODED@POOLER_HOST:6543/postgres
```

Thay các thành phần bằng giá trị từ Dashboard. Mật khẩu có ký tự đặc biệt cần percent-encode. Không dùng Supabase anon key thay cho mật khẩu DB.

Ứng dụng tự bật `sslmode=require`, `NullPool`, `prepare_threshold=None`. NullPool tránh hai tầng pool tại serverless; tắt prepared statements để tương thích transaction pooler. [Hướng dẫn SQLAlchemy của Supabase](https://supabase.com/kb/troubleshooting/using-sqlalchemy-with-supabase-FUqebT).

## 2. Khởi tạo bảng

Trong `.env` local, tạm đặt `DATABASE_URL` thành URL Supabase. Dùng APP_API_KEY/SESSION_SECRET đã tạo, rồi chạy:

```powershell
.\.venv\Scripts\python.exe scripts\init_db.py
```

Script tạo bảng `orders`, `order_logs`, index và ràng buộc. Với PostgreSQL, script bật Row Level Security cho cả hai bảng, không cấp policy truy cập công khai. Backend kết nối bằng role DB tin cậy do Supabase cấp. Sau này nên tạo role riêng theo nguyên tắc quyền tối thiểu.

Đây là schema ban đầu có thể chạy lại; thay đổi cấu trúc sau này cần migration, `create_all()` không nâng cấp các cột đã tồn tại. Nếu chỉ tiếp tục demo SQLite, đổi lại `DATABASE_URL=sqlite:///./orders.db` sau bước này.

## 3. Đưa mã nguồn lên Vercel

1. Đưa mã nguồn lên Git repository, giữ `artifacts/priority_model.pkl` và `artifacts/metrics.json`.
2. Không đưa `.env`, `.venv`, `orders.db` hoặc PDF đề bài lên Git.
3. Vercel → Add New Project → import repository → Framework Preset **FastAPI** nếu cần chọn.
4. Root Directory là thư mục có `main.py` và `requirements.txt`. Không đặt Build Command chạy uvicorn; không cần build frontend.
5. `.python-version` chọn Python 3.12. Các thư viện đã khóa phiên bản trong `requirements.txt`.
6. Trong Environment Variables, thêm các biến sau trước lần deploy đầu tiên:

| Biến | Giá trị cần cung cấp |
|---|---|
| `DATABASE_URL` | Supabase transaction pooler URL |
| `APP_API_KEY` | Khóa quản trị ngẫu nhiên 24+ ký tự |
| `SESSION_SECRET` | Khóa cookie ngẫu nhiên 32+ ký tự, khác API key |
| `GEMINI_API_KEY` | API key từ Google AI Studio |
| `GEMINI_MODEL` | `gemini-flash-latest` hoặc model tài khoản hỗ trợ |
| `APP_ENV` | `production` |

Sinh khóa riêng cho production bằng:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Lệnh in bí mật cho chính bạn sử dụng; không chụp màn hình chứa giá trị này. Đặt biến cho đúng môi trường Production/Preview dự định dùng. Redeploy sau mỗi thay đổi biến.

7. Deploy. Vercel nhận biến `app` từ `main.py`; `vercel.json` giới hạn function 60 giây. [Tài liệu FastAPI trên Vercel](https://vercel.com/docs/frameworks/backend/fastapi).

## 4. Xác minh trước khi nộp

- `/health` trả `status: ok`.
- Mở `/login`, đăng nhập bằng khóa production.
- Tạo một đơn High, xem log chuyển từ pending/processing sang drafted, kiểm tra nội dung email.
- Kiểm tra sửa, hủy, thử lại, xóa; không dùng thông tin cá nhân thật.
- Reload trang hoặc gọi lại sau cold start: đơn vẫn nằm trong Supabase.
- Thử `/api/orders` không có khóa: phải trả 401.
- Chụp Dashboard, chi tiết email thành công và cấu trúc bảng; che mọi khóa/mật khẩu.
- Ghi lại URL thực tế `.vercel.app` trong báo cáo và nộp kèm ZIP.

## 5. Xử lý sự cố

| Triệu chứng | Kiểm tra |
|---|---|
| Startup báo thiếu key | APP_API_KEY đủ 24 ký tự, SESSION_SECRET đủ 32; đã redeploy |
| Không kết nối DB | Pooler host/port 6543, mật khẩu encode, project hoạt động, không dùng direct host IPv6 |
| Relation does not exist | Chạy `scripts/init_db.py` với đúng database |
| Gemini `failed` | Khóa, quota, quyền model, kết nối; log ứng dụng ghi loại lỗi, không ghi bí mật |
| Tác vụ kẹt `processing` | Đợi 5 phút rồi Thử soạn email để khôi phục tác vụ bị ngắt |
| File model không tồn tại | Kiểm tra Git có `artifacts/priority_model.pkl`, không chỉ ở máy local |
| Cookie đăng nhập không giữ | Truy cập HTTPS, SESSION_SECRET phải cố định giữa các invocation |
| Gói function quá lớn | Xác nhận `.vercelignore`, không đóng gói `.venv`; kiểm tra giới hạn plan hiện tại |

BackgroundTasks chạy sau response trong cùng invocation, chịu thời hạn serverless và không phải hàng đợi bền vững. Log được tạo trước tác vụ để có thể thử lại khi bị ngắt. Hệ thống thật cần queue/worker riêng khi cần bảo đảm thực thi; [Vercel đề xuất Queues/worker cho tác vụ độc lập](https://vercel.com/docs/frameworks/backend/fastapi#run-background-and-scheduled-tasks).
