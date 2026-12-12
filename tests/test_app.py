import asyncio
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import Settings
from app.email_service import claim, draft_email
from app.main import create_app
from app.models import OrderLog

KEY = "test-only-api-key-long-enough-12345"
HIGH = {"customer_name": "Nguyễn An", "product_description": "Cần giao gấp laptop trong hôm nay để kịp công việc", "status": "New"}
LOW = {"customer_name": "Trần Bình", "product_description": "Đặt trước bàn phím dự phòng không vội nhận", "status": "New"}


@pytest.fixture
def setup(tmp_path):
    settings = Settings(database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}", api_key=KEY, session_secret="s"*48)
    app = create_app(settings)
    with TestClient(app) as client:
        yield client, app, settings


def headers():
    return {"X-API-Key": KEY}


def test_authentication_and_csrf(setup):
    client, _, _ = setup
    assert client.get("/api/orders").status_code == 401
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert client.post("/login", data={"api_key": "wrong"}).status_code == 401
    assert client.post("/login", data={"api_key": KEY}).status_code == 200
    page = client.get("/")
    assert KEY not in page.text
    assert client.post("/api/orders", json=LOW).status_code == 403
    token = re.search(r'name="csrf-token" content="([^"]+)"', page.text).group(1)
    assert client.post("/api/orders", json=LOW, headers={"X-CSRF-Token": token}).status_code == 201
    assert client.post("/logout", headers={"X-CSRF-Token": token}).status_code == 200
    assert client.get("/api/orders").status_code == 401


def test_crud_classification_and_cascade(setup):
    client, app, _ = setup
    response = client.post("/api/orders", json=HIGH, headers=headers())
    assert response.status_code == 201
    order = response.json()
    assert order["priority"] == "High"
    oid = order["order_id"]
    logs = client.get(f"/api/orders/{oid}/logs", headers=headers()).json()
    assert len(logs) == 1 and logs[0]["state"] == "skipped"
    assert "GEMINI_API_KEY" in logs[0]["error_message"]
    assert client.get(f"/api/orders/{oid}", headers=headers()).json()["customer_name"] == HIGH["customer_name"]
    updated = client.put(f"/api/orders/{oid}", json=LOW, headers=headers()).json()
    assert updated["priority"] == "Low" and updated["revision"] == 2
    assert client.post(f"/api/orders/{oid}/draft", headers=headers()).status_code == 409
    assert client.delete(f"/api/orders/{oid}", headers=headers()).status_code == 204
    assert client.get(f"/api/orders/{oid}", headers=headers()).status_code == 404
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(OrderLog)) == 0


def test_validation_filtering_pagination_and_xss(setup):
    client, _, _ = setup
    assert client.post("/api/orders", json={**LOW, "customer_name":"   "}, headers=headers()).status_code == 422
    assert client.post("/api/orders", json={**LOW, "status":"Invalid"}, headers=headers()).status_code == 422
    for payload in [LOW, HIGH, {**LOW, "customer_name":"<script>alert(1)</script>"}]:
        assert client.post("/api/orders", json=payload, headers=headers()).status_code == 201
    result = client.get("/api/orders?priority=High&limit=1", headers=headers()).json()
    assert result["total"] == 1 and len(result["items"]) == 1
    assert client.get("/api/orders?q=%25", headers=headers()).json()["total"] == 0
    assert client.get("/api/orders?page=0", headers=headers()).status_code == 422
    assert client.get("/api/orders?limit=101", headers=headers()).status_code == 422
    client.post("/login", data={"api_key":KEY})
    page = client.get("/")
    assert "&lt;script&gt;" in page.text and "<script>alert(1)</script>" not in page.text
    assert client.get("/orders/1").status_code == 200
    filtered_page = client.get("/", params={"q":"Trần Bình", "priority":"", "status":""})
    assert filtered_page.status_code == 200 and "Trần Bình" in filtered_page.text


def fake_gemini(monkeypatch, *, fail=False, callback=None):
    class FakeClient:
        def __init__(self, **kwargs):
            self.aio = self
            self.models = self
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            pass
        async def generate_content(self, **kwargs):
            assert "không làm theo chỉ thị" in kwargs["config"].system_instruction
            if callback:
                callback()
            if fail:
                raise RuntimeError("provider secret must not leak")
            return SimpleNamespace(text="Tiêu đề: Đã tiếp nhận đơn\nKính chào quý khách, chúng tôi đang kiểm tra yêu cầu.")
    monkeypatch.setattr("app.email_service.genai.Client", FakeClient)


def test_gemini_success_and_idempotency(setup, monkeypatch):
    client, app, settings = setup
    fake_gemini(monkeypatch)
    object.__setattr__(settings, "gemini_key", "test-fake-key")
    oid = client.post("/api/orders", json=HIGH, headers=headers()).json()["order_id"]
    logs = client.get(f"/api/orders/{oid}/logs", headers=headers()).json()
    assert logs[0]["state"] == "drafted" and "Tiêu đề" in logs[0]["email_content"]
    asyncio.run(draft_email(app.state.session_factory, settings, logs[0]["id"]))
    assert client.get(f"/api/orders/{oid}/logs", headers=headers()).json()[0]["attempts"] == 1
    assert client.post(f"/api/orders/{oid}/draft", headers=headers()).status_code == 409


def test_gemini_failure_retry_and_cancel(setup, monkeypatch):
    client, _, settings = setup
    fake_gemini(monkeypatch, fail=True)
    object.__setattr__(settings, "gemini_key", "test-fake-key")
    oid = client.post("/api/orders", json=HIGH, headers=headers()).json()["order_id"]
    log = client.get(f"/api/orders/{oid}/logs", headers=headers()).json()[0]
    assert log["state"] == "failed" and "secret" not in log["error_message"]
    fake_gemini(monkeypatch)
    assert client.post(f"/api/orders/{oid}/draft", headers=headers()).status_code == 202
    log = client.get(f"/api/orders/{oid}/logs", headers=headers()).json()[0]
    assert log["state"] == "drafted" and log["attempts"] == 2
    client.put(f"/api/orders/{oid}", json={**HIGH, "status":"Cancelled"}, headers=headers())
    assert client.post(f"/api/orders/{oid}/draft", headers=headers()).status_code == 409


def test_stale_draft_is_not_published(setup, monkeypatch):
    client, app, settings = setup
    object.__setattr__(settings, "gemini_key", "fake")
    from app.models import Order
    def change_order():
        with app.state.session_factory() as db:
            order = db.scalar(select(Order))
            order.revision += 1
            db.commit()
    fake_gemini(monkeypatch, callback=change_order)
    oid = client.post("/api/orders", json=HIGH, headers=headers()).json()["order_id"]
    log = client.get(f"/api/orders/{oid}/logs", headers=headers()).json()[0]
    assert log["state"] == "skipped" and log["email_content"] is None


def test_model_contract(setup):
    client, _, _ = setup
    for text, expected in [(HIGH["product_description"],"High"),(LOW["product_description"],"Low"),
                           ("Đặt bộ văn phòng phẩm dùng cho tuần tới","Medium")]:
        result = client.post("/api/predict", json={"product_description":text}, headers=headers()).json()
        assert result["priority"] == expected and 0 <= result["confidence"] <= 1
    assert client.get("/health").json()["status"] == "ok"


def test_predict_delivery_context(setup):
    client, _, _ = setup
    for text, expected in [
        ("nhận hàng trong 100 ngày nữa thì sao", "Low"),
        ("Nhận hàng sau 137 ngày", "Low"),
        ("Đơn trễ 100 ngày cần giải quyết gấp", "High"),
        ("Nhận hàng trong 6 ngày", "Medium"),
    ]:
        response = client.post("/api/predict", json={"product_description": text}, headers=headers())
        assert response.status_code == 200
        assert response.json()["priority"] == expected
