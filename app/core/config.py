"""Uygulama yapilandirma sabitleri, yollar, esikler ve model ayarlari."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Temel dizinler (Vercel gibi salt-okunur ortamlarda gecici dizine duser)
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
_env_data_dir = os.getenv("DHD_DATA_DIR")
if _env_data_dir:
    DATA_DIR: Path = Path(_env_data_dir)
elif os.getenv("VERCEL") == "1":
    DATA_DIR = Path(tempfile.gettempdir()) / "dhd_data"
else:
    DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR: Path = DATA_DIR / "uploads"
THUMBS_DIR: Path = DATA_DIR / "thumbs"
DB_PATH: Path = DATA_DIR / "memory.db"
MODELS_CACHE_DIR: Path = (
    Path(tempfile.gettempdir()) / "dhd_models_cache"
    if os.getenv("VERCEL") == "1"
    else PROJECT_ROOT / "models_cache"
)

# Yükleme ve görsel güvenlik sınırları
ALLOWED_IMAGE_EXTENSIONS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".webp"})
MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB
MAX_IMAGE_PIXELS: int = 25_000_000  # Decompression bomb koruması
THUMB_MAX_SIZE: tuple[int, int] = (320, 320)

# Link çekme sınırları (SSRF + zaman aşımı)
LINK_FETCH_TIMEOUT_SECONDS: float = 3.0
LINK_MAX_REDIRECTS: int = 3
LINK_MAX_BODY_BYTES: int = 1 * 1024 * 1024  # 1 MB
LINK_USER_AGENT: str = "DijitalHafizaDedektifi/0.1 (+local-only)"

# OCR ayarları
OCR_LANGUAGES: tuple[str, ...] = ("tr", "en")
TESSERACT_LANGS: str = "tur+eng"
OCR_TIMEOUT_SECONDS: float = 10.0
OCR_MAX_LONG_EDGE: int = 1600
OCR_MIN_LONG_EDGE: int = 600
OCR_DARK_THEME_THRESHOLD: float = 110.0
OCR_LOW_CONFIDENCE_THRESHOLD: float = 0.60  # <%60 sarı rozet
OCR_CRITICAL_CONFIDENCE_THRESHOLD: float = 0.40  # <%40 kırmızı rozet
OCR_FALLBACK_CONFIDENCE_THRESHOLD: float = 0.40

# Embedding ve hibrit arama ayarları
EMBEDDING_MODEL_NAME: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_MODEL_REVISION: str = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
EMBEDDING_DIM: int = 384
EMBEDDING_BATCH_SIZE: int = 32
EMBEDDING_MAX_TEXT_CHARS: int = 2000
HYBRID_SEMANTIC_WEIGHT: float = 0.75
HYBRID_LEXICAL_WEIGHT: float = 0.25
HYBRID_SCORE_THRESHOLD: float = 0.15

# Uygulama görsel kimlik token'ları
APP_TITLE: str = "Dijital Hafıza Dedektifi"
COLOR_PRIMARY_INDIGO: str = "#2D2A5E"
COLOR_ACCENT_AMBER: str = "#D96B27"
COLOR_SECONDARY_SAGE: str = "#1D7A5F"
COLOR_BACKGROUND: str = "#F6F5FB"
COLOR_SURFACE: str = "#FFFFFF"
COLOR_TEXT: str = "#1B1A2E"
