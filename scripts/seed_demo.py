"""Seed demo data through ORM; no LLM calls. Refuses a non-empty database."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlalchemy import func, select
from app.config import Settings
from app.database import make_database
from app.ml import PriorityClassifier
from app.models import Base, Order

EXAMPLES = [
    ("Nguyễn Minh Anh", "Cần giao gấp laptop trong hôm nay để kịp công việc", "New"),
    ("Trần Hoàng Nam", "Mua ba bàn phím giao trong ba ngày làm việc", "Processing"),
    ("Lê Thảo Linh", "Đặt trước tai nghe dự phòng không vội nhận", "New"),
    ("Phạm Quốc Huy", "Máy chủ bị hỏng cần thay ổ cứng khẩn cấp", "Processing"),
    ("Đỗ Thanh Hà", "Đặt bộ văn phòng phẩm dùng cho tuần tới", "Completed"),
    ("Vũ Gia Bảo", "Mua sách để dành có thể giao khi thuận tiện", "New"),
    ("Bùi Ngọc Mai", "Đặt ghế văn phòng theo lịch giao tiêu chuẩn", "Completed"),
    ("Hoàng Đức Anh", "Đơn quà tặng cần giao gấp trước giờ sinh nhật", "New"),
]
if __name__ == "__main__":
    engine, factory = make_database(Settings.from_env().database_url)
    Base.metadata.create_all(engine)
    classifier = PriorityClassifier()
    with factory() as db:
        if db.scalar(select(func.count()).select_from(Order)):
            raise SystemExit("Database đã có đơn hàng; không thêm trùng dữ liệu demo.")
        for name, description, status in EXAMPLES:
            db.add(Order(customer_name=name, product_description=description, status=status, **classifier.predict(description)))
        db.commit()
    engine.dispose()
    print("Đã thêm 8 đơn demo. Với đơn High, bấm Thử soạn email để chạy Gemini.")
