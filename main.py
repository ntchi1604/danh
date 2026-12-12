"""ASGI entrypoint recognized by both uvicorn and Vercel."""
from app.main import create_app

app = create_app()
