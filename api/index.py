"""Vercel Serverless Function giris noktasi (FastAPI ASGI)."""

import os

os.environ.setdefault("VERCEL", "1")
os.environ.setdefault("DHD_USE_REAL_OCR", "0")
os.environ.setdefault("DHD_USE_REAL_EMBEDDING", "0")

from backend.api import create_app  # noqa: E402

app = create_app(serve_frontend=False)
