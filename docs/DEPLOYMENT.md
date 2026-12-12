# Bản triển khai production

- URL ứng dụng: https://ita203-orderly.vercel.app
- Swagger: https://ita203-orderly.vercel.app/docs
- Nền tảng: Vercel, project `ita203-orderly`.
- Database: PostgreSQL Supabase, transaction pooler cổng 6543, vùng Tokyo (`ap-northeast-1`).
- ML: pipeline TF-IDF + Logistic Regression load từ artifact pickle.
- LLM: Gemini, gọi thật và đã lưu bản nháp thành công trên production.
- Xác thực: đăng nhập bằng APP_API_KEY hiện có trong `.env`; khóa không có trong tài liệu/gói nộp.

## Kiểm tra sau triển khai ngày 10/12/2026

| Kiểm tra | Kết quả |
|---|---|
| GET /health | HTTP 200, status ok; kết nối Supabase thành công |
| GET /login và static CSS | HTTP 200 |
| GET /api/orders không có khóa | HTTP 401 |
| Đăng nhập và dashboard | HTTP 200, Gemini đã sẵn sàng |
| POST /api/predict | Phân loại mô tả khẩn cấp thành High |
| POST /api/orders | HTTP 201, đơn lưu vào Supabase với priority High |
| BackgroundTasks + Gemini | Log chuyển drafted, email_content được lưu |
| PUT /api/orders/{id} | HTTP 200, mô tả mới được phân loại Low |
| DELETE /api/orders/{id} | HTTP 204; đã xóa đơn kiểm thử và log liên quan |
| Row Level Security | Đã bật cho orders và order_logs |

Kiểm tra trên là smoke test thực tế, không phải benchmark tải. Dữ liệu demo SQLite trước đó không được chuyển tự động lên Supabase. Database production đã được tạo bảng và đơn kiểm thử đã được xóa.

![Dashboard production](screenshots/production-dashboard.png)

Các bí mật nằm trong Environment Variables của Vercel, không nằm trong mã nguồn. `.vercelignore` loại trừ `.env*`, `.vercel/`, SQLite, môi trường Python và thư mục tạm khỏi nội dung upload.

Đề yêu cầu OpenAI; phiên bản này sử dụng Gemini theo yêu cầu của người dùng. Cần nêu rõ thay đổi này khi nộp bài.
