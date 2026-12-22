"""Uygulama servis konteyneri ve Streamlit cache_resource baglayicisi."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from app.core.config import DB_PATH, THUMBS_DIR, UPLOADS_DIR
from app.core.contracts import IEmbedder, IOCREngine, ISearchEngine
from app.db.migrate import run_migrations
from app.services.fakes import FakeEmbedder, FakeOCREngine
from app.services.items_service import ItemsService
from app.services.search_fallback import LocalSearchEngine


@dataclass(frozen=True)
class ServiceContainer:
    """Uygulama genelinde paylasilan servis orneklerini tutar."""

    items_service: ItemsService
    ocr_engine: IOCREngine
    embedder: IEmbedder
    search_engine: ISearchEngine
    mode: str = "fake"


def build_container(
    *,
    db_path: Path | str = DB_PATH,
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
    use_real: bool | None = None,
) -> ServiceContainer:
    """Veritabani migrasyonlarini calistirir ve servis konteynerini kurar.

    Faz 06-09 oncesinde varsayilan olarak sahte OCR, sahte embedder ve yerel
    FTS5/terim tabanli arama motoru kullanilir.
    """
    run_migrations(db_path)

    if use_real is None:
        use_real = os.getenv("DHD_USE_REAL_MODELS", "0") == "1"

    ocr_engine: IOCREngine = FakeOCREngine()
    embedder: IEmbedder = FakeEmbedder()
    search_engine: ISearchEngine = LocalSearchEngine(db_path=db_path)
    mode = "fake" if not use_real else "fake-fallback"

    items_service = ItemsService(
        db_path=db_path,
        ocr_engine=ocr_engine,
        embedder=embedder,
        uploads_dir=uploads_dir,
        thumbs_dir=thumbs_dir,
    )
    return ServiceContainer(
        items_service=items_service,
        ocr_engine=ocr_engine,
        embedder=embedder,
        search_engine=search_engine,
        mode=mode,
    )


@st.cache_resource
def get_container() -> ServiceContainer:
    """Streamlit oturumlari boyunca tek bir ServiceContainer ornegi dondurur."""
    return build_container()
