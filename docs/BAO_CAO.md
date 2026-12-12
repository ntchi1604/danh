# Báo cáo assignment ITA203

**Đề tài:** Hệ thống hỗ trợ phân loại và đánh giá đơn hàng tự động - Orderly.

**Ngày thực hiện:** 10/12/2026. **Phạm vi bàn giao:** mã nguồn, ứng dụng local và production trên Vercel, mô hình, dữ liệu giả lập, kiểm thử, ảnh minh chứng và hướng dẫn triển khai.

Thông tin sinh viên/nhóm và lớp cần được người nộp bổ sung theo biểu mẫu giảng viên. Báo cáo không tự gán tác giả hoặc mã sinh viên.

## 1. Kết quả và mức đáp ứng

| Tiêu chí | Hiện thực | Bằng chứng / giới hạn |
|---|---|---|
| Y1 - CRUD web/API | FastAPI, Jinja2 SSR, SQLAlchemy, tìm kiếm/lọc/phân trang, chỉnh sửa/xóa | `app/main.py`, ảnh giao diện, kiểm thử CRUD |
| Y1 - Async/BackgroundTasks/LLM | Async Gemini SDK, tác vụ sau response, log bền trong DB, thử lại | `app/email_service.py`; kiểm thử giả lập và Gemini thật trên production đã thành công |
| Y2 - Vector hóa và model | TF-IDF + Logistic Regression; lưu/load pipeline `.pkl` | `scripts/train_model.py`, `artifacts/priority_model.pkl`, `artifacts/metrics.json` |
| Y3 - Vercel/Supabase | Entry point, vercel.json, PostgreSQL qua Supavisor 6543, NullPool | Đã triển khai https://ita203-orderly.vercel.app, kết nối Supabase và kiểm tra luồng chính thành công |
| Y4 - DB/bảo mật/log | Quan hệ một-nhiều, FK cascade, check constraint, API key, session, CSRF, escape HTML, log tác vụ | Mã nguồn và test, hướng dẫn bật RLS khi khởi tạo Supabase |

**Thay đổi theo yêu cầu:** đề gốc chỉ định OpenAI API, nhưng người dùng yêu cầu đổi sang Gemini. Phiên bản bàn giao dùng `GEMINI_API_KEY` và Google Gen AI SDK. Vì vậy chưa thể khẳng định đáp ứng nguyên văn tiêu chí OpenAI; cần thống nhất với giảng viên khi nộp.

## 2. Bài toán và quy trình

Nhân viên nhập tên khách hàng, mô tả sản phẩm và yêu cầu xử lý. Mô hình dự đoán `High`, `Medium` hoặc `Low` dựa trên nội dung mô tả. Đơn ưu tiên High, chưa hủy, được tạo một bản ghi tác vụ trước khi gọi Gemini. Gemini soạn email chăm sóc dưới dạng văn bản, lưu vào bảng `order_logs` để người phụ trách kiểm tra.

Luồng xử lý:

1. Trình duyệt đăng nhập bằng API key, nhận cookie phiên có chữ ký và CSRF token.
2. Nhập đơn trên giao diện hoặc gửi JSON kèm X-API-Key.
3. Pydantic kiểm tra dữ liệu; TF-IDF chuyển mô tả thành vector, Logistic Regression dự đoán lớp.
4. SQLAlchemy lưu đơn; nếu High thì tạo log pending trong cùng transaction.
5. BackgroundTasks gọi hàm async; chuyển log sang processing bằng cập nhật có điều kiện.
6. Gemini trả bản nháp → drafted; thiếu khóa → skipped; lỗi provider → failed.
7. Giao diện đọc log bằng polling và hiển thị kết quả. Đơn thay đổi phiên bản trong lúc xử lý sẽ làm kết quả cũ bị bỏ qua.

Không có thao tác gửi email thực. Email không cam kết tồn kho, thời gian giao hoặc bồi hoàn chưa được xác nhận.

## 3. Kiến trúc

| Tầng | Thành phần | Vai trò |
|---|---|---|
| Giao diện | Jinja2 templates, CSS, JavaScript | Render dữ liệu từ server, form, lọc, theo dõi tác vụ |
| API | FastAPI, Pydantic, APIKeyHeader | CRUD, dự đoán, log, thử lại, xác thực |
| Dữ liệu | SQLAlchemy + SQLite/PostgreSQL | Session theo request, transaction, ràng buộc |
| ML | Pipeline TfidfVectorizer + LogisticRegression | Huấn luyện offline, load model lúc khởi tạo |
| LLM | google-genai async + BackgroundTasks | Soạn bản nháp cho đơn High |
| Triển khai | main.py, vercel.json, Supabase pooler | Chuẩn bị cho serverless, giữ DB bên ngoài |

Các route CRUD dùng `def` để FastAPI chạy SQLAlchemy đồng bộ trong threadpool. Hàm gọi Gemini dùng `async def` để chờ mạng mà không chặn event loop. Các thao tác DB từ tác vụ async đi qua `run_in_threadpool`, mỗi lần mở session riêng; không giữ session request đã đóng.

### So sánh phương án xử lý

| Phương án | Tác động thời gian chờ | Ổn định và trải nghiệm |
|---|---|---|
| Gọi LLM đồng bộ trước response | Người dùng phải đợi toàn bộ thời gian mạng | Đơn chưa nhận phản hồi nếu provider chậm; cần giới hạn timeout |
| Async LLM trước response | Không giữ event loop trong lúc chờ mạng; người dùng vẫn chờ LLM | Có ích cho nhiều tác vụ I/O đồng thời, không tự làm từng request nhanh hơn |
| Async trong BackgroundTasks (đã chọn) | Trả kết quả tạo đơn trước khi hoàn thành bản nháp ở ASGI | Có log tiến trình, UI polling; tác vụ có thể bị ngắt khi invocation kết thúc |
| Queue/worker riêng | Tách thời gian xử lý khỏi request | Có thể bền vững và retry tự động; cần hạ tầng bổ sung |

Đây là đánh giá kiến trúc, chưa phải benchmark tải production. Không suy diễn số người dùng đồng thời hoặc thời gian Gemini thật từ các bài kiểm thử giả lập.

## 4. Thiết kế cơ sở dữ liệu

### Bảng orders

| Cột | Kiểu / ràng buộc | Ý nghĩa |
|---|---|---|
| order_id | Integer, primary key | Mã đơn |
| customer_name | String(120), bắt buộc | Tên khách hàng |
| product_description | Text, API giới hạn 5-3000 ký tự | Nội dung phân loại |
| priority | High/Medium/Low, index/check | Kết quả mô hình |
| confidence | Float | Điểm xác suất chưa hiệu chỉnh |
| status | New/Processing/Completed/Cancelled, index/check | Trạng thái nghiệp vụ |
| revision | Integer | Phiên bản nội dung, tăng khi thay đổi ảnh hưởng email |
| created_at / updated_at | Timestamp UTC | Mốc thời gian |

### Bảng order_logs

| Cột | Vai trò |
|---|---|
| id | Primary key |
| order_id | Foreign key tới orders, ON DELETE CASCADE, index |
| order_revision | Phiên bản của đơn khi yêu cầu soạn |
| customer_snapshot / description_snapshot | Nội dung bất biến dùng cho lần soạn |
| state | pending/processing/drafted/failed/skipped, check constraint |
| email_content | Bản nháp thành công hoặc NULL |
| error_message | Thông báo an toàn để người dùng xử lý |
| model / attempts | Model đã sử dụng, số lần thử |
| created_at / updated_at | Mốc thời gian UTC |

Quan hệ: một orders có nhiều order_logs. Khi xóa đơn, log được xóa theo để tránh dữ liệu mồ côi. Bản ghi revision cũ vẫn có trong lịch sử và giao diện gắn nhãn phiên bản trước.

## 5. Dữ liệu và mô hình ML

Dữ liệu gồm **1.655 mô tả tiếng Việt giả lập**, không lấy từ dữ liệu khách hàng thật: 1.603 mẫu train (câu gốc và mở rộng theo mẫu câu/sản phẩm), 52 mẫu test viết riêng. Script `build_dataset.py` tái tạo CSV và ghi cột split rõ ràng, loại trùng theo văn bản đã chuẩn hóa dấu. Không dùng test để fit vectorizer. Tập test có số ngày và cách viết khác mẫu sinh train, nhưng vẫn chia sẻ miền từ vựng và quy tắc nhãn.

Quy tắc gán nhãn mô phỏng:

- High: khẩn cấp, giao ngay, gián đoạn công việc, trễ hạn cần giải quyết gấp.
- Medium: giao theo lịch tiêu chuẩn, định kỳ hoặc kế hoạch thông thường.
- Low: tham khảo, dự trữ, đặt trước, có thể chờ và không vội.

Với thời hạn nhận hàng tương đối: ≤24 giờ là High, 2–7 ngày là Medium, trên 7 ngày là Low theo quy ước bài tập. Có thêm mẫu không dấu, “không cần gấp”, nhận sau 100 ngày, nhận sau nhiều tuần/tháng/năm, số lượng 100 sản phẩm, bảo hành 100 ngày và đơn trễ 100 ngày cần giải quyết ngay. Yêu cầu xử lý gấp vẫn có thể là High dù hàng được hẹn nhận muộn.

Model không gán ưu tiên theo giá trị sản phẩm. Cùng laptop có thể High khi giao gấp, Medium khi giao tiêu chuẩn, Low khi mua dự phòng.

Tiền xử lý dùng `app/text_features.py`: lowercase, chuẩn hóa dấu Unicode và biểu diễn khoảng thời gian tương đối thành token theo nhóm thời hạn (tuần/tháng/năm xấp xỉ 7/30/365 ngày). Đây là đặc trưng cho mô hình, không ghi đè nhãn dự đoán. TfidfVectorizer dùng n-gram từ 1 đến 2, sublinear TF. Logistic Regression dùng `C=4`, `class_weight=balanced`, `max_iter=1000`, `random_state=42`. Cả hai được đóng gói trong một Pipeline dùng chung tiền xử lý khi train và suy luận.

Kết quả chạy sau mở rộng dữ liệu: train 1.603, test 52, accuracy **1.0**, macro F1 **1.0**. Ma trận nhầm lẫn, hàng là nhãn thật và cột là nhãn dự đoán:

| Nhãn | High | Medium | Low |
|---|---:|---:|---:|
| High | 16 | 0 | 0 |
| Medium | 0 | 16 | 0 |
| Low | 0 | 0 | 20 |

**Giới hạn:** dữ liệu giả lập và nhiều mẫu sinh từ cùng mẫu câu; kết quả hoàn hảo không chứng minh hiệu quả thực tế. Đã kiểm thử một số câu phủ định, không dấu và mốc ngày chưa gặp. Chưa phân tích ngày lịch cụ thể, mọi cách viết số tiếng Việt, khoảng thời gian phức tạp, nhiều yêu cầu mâu thuẫn, tiếng lóng, lỗi gõ hoặc lệch phân phối. Cần thêm dữ liệu thật có phép sử dụng, kiểm thử độc lập theo thời gian/khách hàng, đánh giá macro F1 và hiệu chỉnh xác suất trước khi dùng quyết định nghiệp vụ. Nhân viên vẫn cần kiểm tra kết quả. Train lại không phân loại lại các đơn đã lưu; cần khởi động lại app hoặc triển khai lại để nạp artifact mới.

## 6. Bảo mật, log và đạo đức AI

- API key riêng trong biến môi trường, đối chiếu bằng constant-time compare; không có key mẫu có thể đăng nhập.
- Cookie phiên chỉ lưu dấu xác thực và CSRF token, không lưu API key; có chữ ký, SameSite Strict, Secure trong production, hạn dùng 8 giờ.
- Tác vụ thay đổi dữ liệu qua cookie phải có X-CSRF-Token. API dùng key header dành cho ứng dụng tích hợp.
- Pydantic giới hạn độ dài và enum. ORM dùng tham số truy vấn; ký tự wildcard tìm kiếm được escape.
- Jinja2 autoescape; email hiển thị dưới dạng văn bản, không chèn HTML do model sinh.
- Tách system instruction khỏi dữ liệu JSON, yêu cầu bỏ qua chỉ thị chèn trong mô tả. Đây là giảm rủi ro prompt injection, không phải bảo đảm tuyệt đối.
- Log chẩn đoán ghi ID và loại lỗi, không ghi khóa hoặc phản hồi lỗi provider có thể chứa bí mật.
- File pickle chỉ load từ bộ artifact tin cậy đi kèm, không nhận upload model từ người dùng.
- Supabase: TLS, NullPool và tắt prepared statements cho transaction mode; init_db bật RLS cho bảng, backend dùng DB role tin cậy.
- Bản nháp cần kiểm tra trước khi gửi, không tự hứa chính sách. Khi chưa có key, không giả tạo nội dung AI.

Giới hạn sản phẩm bài tập: một API key chung cho quản trị, chưa có phân quyền nhiều người, rate limiting, audit trail toàn bộ thay đổi, queue bền vững hoặc chính sách lưu/xóa PII theo tổ chức. Không triển khai công khai với dữ liệu nhạy cảm trước khi hoàn thiện các phần cần thiết.

## 7. Kiểm thử và bằng chứng

Lệnh đã chạy:

```powershell
.\.venv\Scripts\python.exe scripts\train_model.py
.\.venv\Scripts\python.exe -m pytest -q
python scripts\check_ui.py
uv pip check --python .venv\Scripts\python.exe
```

Kết quả sau mở rộng dữ liệu và kiểm thử hồi quy ML: **33 passed**. Bao gồm mốc thời gian chưa gặp, biên 24 giờ/7 ngày/8 ngày, số lượng và bảo hành không bị coi là thời hạn giao, phủ định và API predict. Bài test dùng database SQLite tạm riêng, không tác động DB demo. Gemini được thay bằng SDK giả lập để kiểm tra kết quả và exception mà không tốn phí hoặc cần key.

| Bài test | Bằng chứng hành vi |
|---|---|
| Authentication/CSRF | Không khóa → 401; redirect đăng nhập; không token → 403; logout thu hồi phiên |
| CRUD và cascade | Tạo High, thiếu Gemini key → skipped, sửa Low, xóa cả log, đọc đơn đã xóa → 404 |
| Validation/filter/XSS | Khoảng trắng/status sai → 422, filter rỗng vẫn chạy web, pagination giới hạn, HTML được escape |
| Gemini success/idempotency | Nội dung lưu drafted, không chạy lại log đã xử lý, ngăn tạo trùng bản nháp |
| Gemini failure/retry/cancel | Lỗi được lưu an toàn, retry thành công, đơn hủy không soạn |
| Stale result | Đơn đổi revision trong lúc gọi → skipped, không lưu email đã lỗi thời |
| Model/health | Ba lớp trả đúng cho ví dụ kiểm tra, confidence hợp lệ, health kết nối DB |

Kiểm tra trình duyệt thực qua Playwright, Microsoft Edge (Chromium): đăng nhập, SSR, xem trước AI, tạo, chi tiết, sửa, xóa, tìm kiếm, dialog mobile và đăng xuất. Không có lỗi JavaScript được ghi nhận. Viewport desktop 1440×1000, mobile 390×844; không tràn chiều ngang của toàn trang. Giao diện được thiết kế lại bằng HTML, CSS và JavaScript thuần; trên mobile, bảng chuyển thành thẻ đơn để thao tác trực tiếp. Hộp thoại xác nhận xóa có nút giữ lại đơn. Đơn tạm kiểm thử đã được xóa sau chạy.

![Dashboard production](screenshots/production-dashboard.png)

Ảnh trên ghi nhận ứng dụng production. Bằng chứng kiểm tra Gemini thật và các endpoint nằm tại [DEPLOYMENT.md](DEPLOYMENT.md).

## 8. Triển khai và công việc còn lại

Cấu hình Vercel nhận ứng dụng từ `main.py`, Python 3.12, giới hạn invocation 60 giây. DATABASE_URL production bắt buộc PostgreSQL; không ghi SQLite vào filesystem serverless. Schema được tạo riêng trước triển khai; không chạy DDL trên mỗi cold start.

Ứng dụng đã triển khai tại https://ita203-orderly.vercel.app, sử dụng Supabase transaction pooler cổng 6543 tại Tokyo. Đã kiểm tra health, xác thực, tạo/sửa/xóa đơn, phân loại ML và Gemini lưu bản nháp thành công. Xem [kết quả triển khai](DEPLOYMENT.md) và [quy trình tái triển khai](DEPLOY.md).

BackgroundTasks không đảm bảo thực thi qua sự cố tiến trình. Hệ thống lưu pending trước khi chạy, giới hạn timeout, có retry thủ công và khôi phục processing quá 5 phút. Mở rộng production cần queue/worker và kiểm soát số lần thử/phí API.

## 9. Gợi ý trình diễn và bảo vệ

1. Mở dashboard, giải thích ba mức ưu tiên và dữ liệu giả lập.
2. Tạo đơn giao gấp, xem model dự đoán High và điểm mô hình.
3. Xem log: thiếu khóa thì skipped; nếu có khóa thật thì đợi drafted và kiểm tra email.
4. Sửa mô tả thành mua dự phòng, kiểm tra Low và revision mới.
5. Tìm/lọc, đổi trạng thái, xóa; minh họa API 401 khi thiếu key.
6. Mở pipeline huấn luyện, giải thích chỉ fit train và load `.pkl`.
7. Trình bày giới hạn dữ liệu, khác biệt Gemini/OpenAI, kế hoạch deploy và serverless background task.

## 10. Nguồn tham khảo

Mã và dữ liệu mẫu được viết cho dự án này. Các tài liệu kỹ thuật được tham khảo cho cách tích hợp, không sao chép nguyên văn nội dung:

- [FastAPI - Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/).
- [Vercel - FastAPI](https://vercel.com/docs/frameworks/backend/fastapi).
- [Supabase - SQLAlchemy](https://supabase.com/kb/troubleshooting/using-sqlalchemy-with-supabase-FUqebT).
- [Google Gen AI SDK](https://googleapis.github.io/python-genai/).
- [scikit-learn - Pipeline](https://scikit-learn.org/stable/modules/generated/sklearn.pipeline.Pipeline.html).
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/en/20/orm/).

Đối chiếu yêu cầu từ tài liệu ITA203-Assignment.pdf được cung cấp trong thư mục bài tập; không đóng gói lại PDF đề bài theo quy định nộp.
