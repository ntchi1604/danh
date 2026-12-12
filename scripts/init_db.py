"""Explicit schema creation for the initial deployment (idempotent)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Settings
from app.database import make_database
from app.models import Base
from sqlalchemy import text

if __name__ == "__main__":
    engine, _ = make_database(Settings.from_env().database_url)
    Base.metadata.create_all(engine)
    if engine.dialect.name == "postgresql":
        # The backend uses a trusted DB role; deny Supabase public REST access by default.
        with engine.begin() as db:
            db.execute(text("ALTER TABLE orders ENABLE ROW LEVEL SECURITY"))
            db.execute(text("ALTER TABLE order_logs ENABLE ROW LEVEL SECURITY"))
    engine.dispose()
    print("Đã tạo các bảng orders và order_logs.")
