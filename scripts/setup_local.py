"""Create a private local .env without overwriting existing configuration."""
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent.parent
target = root / ".env"
if target.exists():
    print(".env đã tồn tại, giữ nguyên cấu hình.")
else:
    content = (root / ".env.example").read_text(encoding="utf-8")
    content = content.replace("APP_API_KEY=\n", "APP_API_KEY=" + secrets.token_urlsafe(32) + "\n")
    content = content.replace("SESSION_SECRET=\n", "SESSION_SECRET=" + secrets.token_urlsafe(48) + "\n")
    target.write_text(content, encoding="utf-8")
    print("Đã tạo .env. Mở file để lấy APP_API_KEY đăng nhập; không chia sẻ file này.")
