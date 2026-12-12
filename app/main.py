import hashlib
import logging
import secrets
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.config import ROOT, Settings
from app.database import make_database
from app.email_service import draft_email, enqueue_email
from app.ml import PriorityClassifier
from app.models import Base, Order, OrderLog, utcnow
from app.schemas import LogOutput, OrderInput, OrderOutput, PredictionInput, Priority, Status

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)
key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def create_app(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    engine, factory = make_database(settings.database_url)
    classifier = PriorityClassifier()
    templates = Jinja2Templates(directory=str(ROOT / "app" / "templates"))

    @asynccontextmanager
    async def lifespan(_):
        # Production schema is provisioned explicitly, never on every cold start.
        if not settings.production:
            Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Orderly · ITA203", version="1.0.0", lifespan=lifespan)
    app.state.session_factory = factory
    app.state.settings = settings
    app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, same_site="strict",
                       https_only=settings.production, max_age=28800)
    app.mount("/static", StaticFiles(directory=str(ROOT / "app" / "static")), name="static")

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    def session_ok(request):
        fingerprint = hashlib.sha256(settings.api_key.encode()).hexdigest()
        return secrets.compare_digest(str(request.session.get("auth", "")), fingerprint)

    def authenticate(request: Request, api_key: str | None = Depends(key_header)):
        if api_key and secrets.compare_digest(api_key, settings.api_key):
            return
        if session_ok(request):
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                token = request.headers.get("X-CSRF-Token", "")
                if not token or not secrets.compare_digest(token, request.session.get("csrf", "")):
                    raise HTTPException(403, "CSRF token không hợp lệ.")
            return
        raise HTTPException(401, "API key không hợp lệ hoặc phiên đã hết hạn.")

    def get_db():
        with factory() as db:
            yield db

    Db = Annotated[Session, Depends(get_db)]

    def get_order(db, order_id):
        order = db.get(Order, order_id)
        if order is None:
            raise HTTPException(404, "Không tìm thấy đơn hàng.")
        return order

    def schedule(db, order, background):
        if order.priority == "High" and order.status != "Cancelled":
            log_id = enqueue_email(db, order)
            background.add_task(draft_email, factory, settings, log_id)

    @app.get("/health")
    def health():
        with factory() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "model": "TF-IDF + LogisticRegression"}

    @app.get("/login", response_class=HTMLResponse)
    def login_page(request: Request):
        if session_ok(request):
            return RedirectResponse("/", 303)
        return templates.TemplateResponse(request=request, name="login.html", context={"error": None})

    @app.post("/login", response_class=HTMLResponse)
    def login(request: Request, api_key: Annotated[str, Form(max_length=256)]):
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Nguồn đăng nhập không hợp lệ.")
        if not secrets.compare_digest(api_key, settings.api_key):
            return templates.TemplateResponse(request=request, name="login.html",
                                              context={"error": "API key chưa đúng. Vui lòng kiểm tra lại."}, status_code=401)
        request.session.clear()
        request.session.update(auth=hashlib.sha256(settings.api_key.encode()).hexdigest(), csrf=secrets.token_urlsafe(32))
        return RedirectResponse("/", 303)

    @app.post("/logout", dependencies=[Depends(authenticate)])
    def logout(request: Request):
        request.session.clear()
        return {"ok": True}

    def filtered(q="", priority=None, status=None):
        query = select(Order)
        if q:
            pattern = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            query = query.where(or_(Order.customer_name.ilike(pattern, escape="\\"), Order.product_description.ilike(pattern, escape="\\")))
        if priority:
            query = query.where(Order.priority == priority)
        if status:
            query = query.where(Order.status == status)
        return query

    @app.get("/", response_class=HTMLResponse)
    def dashboard(request: Request, db: Db, q: str = Query("", max_length=120),
                  priority: str = Query("", pattern="^(High|Medium|Low)?$"),
                  status: str = Query("", pattern="^(New|Processing|Completed|Cancelled)?$"), page: int = Query(1, ge=1)):
        if not session_ok(request):
            return RedirectResponse("/login", 303)
        query = filtered(q, priority, status)
        total = db.scalar(select(func.count()).select_from(query.subquery()))
        orders = db.scalars(query.order_by(Order.order_id.desc()).offset((page - 1) * 12).limit(12)).all()
        counts = dict(db.execute(select(Order.priority, func.count()).group_by(Order.priority)).all())
        completed = db.scalar(select(func.count()).select_from(Order).where(Order.status == "Completed"))
        return templates.TemplateResponse(request=request, name="dashboard.html", context={
            "orders": orders, "total": total, "counts": counts, "completed": completed,
            "all_count": sum(counts.values()), "q": q, "priority": priority or "", "status": status or "",
            "page": page, "pages": max(1, (total + 11) // 12), "csrf": request.session["csrf"],
            "gemini_ready": bool(settings.gemini_key),
        })

    @app.get("/orders/{order_id}", response_class=HTMLResponse)
    def order_page(order_id: int, request: Request, db: Db):
        if not session_ok(request):
            return RedirectResponse("/login", 303)
        order = get_order(db, order_id)
        logs = db.scalars(select(OrderLog).where(OrderLog.order_id == order_id).order_by(OrderLog.id.desc())).all()
        return templates.TemplateResponse(request=request, name="detail.html", context={
            "order": order, "logs": logs, "csrf": request.session["csrf"], "gemini_ready": bool(settings.gemini_key)})

    @app.get("/api/orders", dependencies=[Depends(authenticate)])
    def list_orders(db: Db, q: str = Query("", max_length=120), priority: Priority | None = None,
                    status: Status | None = None, page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100)):
        query = filtered(q, priority, status)
        count = db.scalar(select(func.count()).select_from(query.subquery()))
        orders = db.scalars(query.order_by(Order.order_id.desc()).offset((page - 1) * limit).limit(limit)).all()
        return {"items": [OrderOutput.model_validate(o) for o in orders], "total": count, "page": page}

    @app.post("/api/orders", response_model=OrderOutput, status_code=201, dependencies=[Depends(authenticate)])
    def create_order(data: OrderInput, background: BackgroundTasks, db: Db):
        order = Order(**data.model_dump(), **classifier.predict(data.product_description))
        db.add(order)
        db.flush()
        schedule(db, order, background)
        db.commit()
        logger.info("order_created order_id=%s priority=%s", order.order_id, order.priority)
        return order

    @app.get("/api/orders/{order_id}", response_model=OrderOutput, dependencies=[Depends(authenticate)])
    def read_order(order_id: int, db: Db):
        return get_order(db, order_id)

    @app.put("/api/orders/{order_id}", response_model=OrderOutput, dependencies=[Depends(authenticate)])
    def update_order(order_id: int, data: OrderInput, background: BackgroundTasks, db: Db):
        order = get_order(db, order_id)
        # Lock against simultaneous edits where PostgreSQL supports row locks.
        order = db.scalar(select(Order).where(Order.order_id == order_id).with_for_update().execution_options(populate_existing=True))
        if order is None:
            raise HTTPException(404, "Không tìm thấy đơn hàng.")
        changed = order.customer_name != data.customer_name or order.product_description != data.product_description
        reactivated = order.status == "Cancelled" and data.status != "Cancelled"
        invalidated = order.status != "Cancelled" and data.status == "Cancelled"
        for key, value in data.model_dump().items():
            setattr(order, key, value)
        if changed:
            prediction = classifier.predict(data.product_description)
            order.priority, order.confidence = prediction["priority"], prediction["confidence"]
        if changed or reactivated or invalidated:
            order.revision += 1
        if changed or reactivated:
            schedule(db, order, background)
        db.commit()
        logger.info("order_updated order_id=%s", order_id)
        return order

    @app.delete("/api/orders/{order_id}", status_code=204, dependencies=[Depends(authenticate)])
    def delete_order(order_id: int, db: Db):
        db.delete(get_order(db, order_id))
        db.commit()
        logger.info("order_deleted order_id=%s", order_id)
        return Response(status_code=204)

    @app.get("/api/orders/{order_id}/logs", response_model=list[LogOutput], dependencies=[Depends(authenticate)])
    def order_logs(order_id: int, db: Db):
        get_order(db, order_id)
        return db.scalars(select(OrderLog).where(OrderLog.order_id == order_id).order_by(OrderLog.id.desc())).all()

    @app.post("/api/orders/{order_id}/draft", status_code=202, dependencies=[Depends(authenticate)])
    def retry_email(order_id: int, background: BackgroundTasks, db: Db):
        order = db.scalar(select(Order).where(Order.order_id == order_id).with_for_update())
        if order is None:
            raise HTTPException(404, "Không tìm thấy đơn hàng.")
        if order.priority != "High" or order.status == "Cancelled":
            raise HTTPException(409, "Chỉ soạn email cho đơn High chưa hủy.")
        latest = db.scalar(select(OrderLog).where(OrderLog.order_id == order_id,
                                                OrderLog.order_revision == order.revision).order_by(OrderLog.id.desc()))
        if latest and latest.state == "drafted":
            raise HTTPException(409, "Đã có bản nháp cho phiên bản đơn này.")
        if latest and latest.state == "processing":
            # Recover work abandoned by a terminated serverless invocation after five minutes.
            from datetime import timezone
            if (utcnow() - latest.updated_at.replace(tzinfo=timezone.utc)).total_seconds() < 300:
                raise HTTPException(409, "Email đang được xử lý. Thử lại sau.")
        if latest:
            latest.state, latest.error_message = "pending", None
            log_id = latest.id
        else:
            log_id = enqueue_email(db, order)
        db.commit()
        background.add_task(draft_email, factory, settings, log_id)
        return {"log_id": log_id, "state": "pending"}

    @app.post("/api/predict", dependencies=[Depends(authenticate)])
    def predict(data: PredictionInput):
        return classifier.predict(data.product_description)

    return app
