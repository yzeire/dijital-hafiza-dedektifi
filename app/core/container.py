"""Uygulama servis konteyneri ve Streamlit cache_resource baglayicisi (tembel import)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from app.core.config import DB_PATH, MODELS_CACHE_DIR, THUMBS_DIR, UPLOADS_DIR
from app.core.contracts import IEmbedder, IOCREngine, ISearchEngine
from app.db.migrate import run_migrations
from app.services.embedding import ModelStatus

if TYPE_CHECKING:
    from app.services.auth import AuthService
    from app.services.items_service import ItemsService


@dataclass(frozen=True)
class ServiceContainer:
    """Uygulama genelinde paylasilan servis orneklerini tutar."""

    items_service: ItemsService
    ocr_engine: IOCREngine
    embedder: IEmbedder
    search_engine: ISearchEngine
    mode: str = "fake"
    ocr_engines: dict[str, IOCREngine] | None = None
    auth_service: AuthService | None = None

    def get_ocr_service(self, preferred_engine: str = "easyocr") -> IOCREngine:
        """Secilen birincil OCR motoruna gore orkestrasyon servisini dondurur."""
        if self.ocr_engines and preferred_engine in self.ocr_engines:
            return self.ocr_engines[preferred_engine]
        return self.ocr_engine

    def get_model_status(self) -> ModelStatus:
        """Aktif embedding motorunun durumunu (Hazir / Hazirlaniyor / Yedek) dondurur."""
        status = getattr(self.embedder, "status", None)
        if isinstance(status, ModelStatus):
            return status
        return ModelStatus.READY


def build_container(
    *,
    db_path: Path | str = DB_PATH,
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
    models_cache_dir: Path = MODELS_CACHE_DIR,
    use_real: bool | None = None,
    use_real_ocr: bool | None = None,
    use_real_embedder: bool | None = None,
) -> ServiceContainer:
    """Veritabani migrasyonlarini calistirir ve servis konteynerini kurar.

    Agir moduller (OCR, embedding, arama) tembel iceri aktarilarak soguk acilis
    suresi 3 saniyenin altinda tutulur.
    """
    from app.services.auth import AuthService
    from app.services.fakes import FakeEmbedder, FakeOCREngine
    from app.services.items_service import ItemsService
    from app.services.ocr.service import OcrService
    from app.services.search.hybrid import HybridSearchEngine

    run_migrations(db_path)

    if use_real is None:
        use_real = os.getenv("DHD_USE_REAL_MODELS", "0") == "1"
    if use_real_ocr is None:
        use_real_ocr = use_real or os.getenv("DHD_USE_REAL_OCR", "0") == "1"
    if use_real_embedder is None:
        use_real_embedder = use_real or os.getenv("DHD_USE_REAL_EMBEDDING", "0") == "1"

    ocr_engines: dict[str, IOCREngine]
    if use_real_ocr:
        from app.services.ocr.easyocr_engine import EasyOcrEngine
        from app.services.ocr.tesseract_engine import TesseractEngine

        easyocr_eng = EasyOcrEngine()
        tesseract_eng = TesseractEngine()
        easyocr_svc = OcrService(primary=easyocr_eng, fallback=tesseract_eng)
        tesseract_svc = OcrService(primary=tesseract_eng, fallback=easyocr_eng)
        ocr_engine: IOCREngine = easyocr_svc
        ocr_engines = {
            "easyocr": easyocr_svc,
            "tesseract": tesseract_svc,
        }
    else:
        fake_svc = OcrService(primary=FakeOCREngine())
        ocr_engine = fake_svc
        ocr_engines = {
            "easyocr": fake_svc,
            "tesseract": fake_svc,
        }

    embedder: IEmbedder
    if use_real_embedder:
        from app.services.embedding import SentenceTransformerEmbedder

        embedder = SentenceTransformerEmbedder(
            cache_dir=models_cache_dir,
            allow_download=False,
        )
    else:
        embedder = FakeEmbedder()

    search_engine: ISearchEngine = HybridSearchEngine(
        db_path=db_path,
        embedder=embedder if use_real_embedder else None,
    )

    if use_real_ocr and use_real_embedder:
        mode = "real"
    elif use_real_ocr:
        mode = "ocr-real"
    elif use_real_embedder:
        mode = "embedding-real"
    else:
        mode = "fake" if not use_real else "fake-fallback"

    auth_service = AuthService(
        db_path=db_path,
        uploads_dir=uploads_dir,
        thumbs_dir=thumbs_dir,
    )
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
        ocr_engines=ocr_engines,
        auth_service=auth_service,
    )


def get_container() -> ServiceContainer:
    """Streamlit oturumlari boyunca tek bir ServiceContainer ornegi dondurur."""
    import streamlit as st

    @st.cache_resource
    def _cached_container(use_real_ocr: bool, use_real_embedder: bool) -> ServiceContainer:
        return build_container(
            use_real_ocr=use_real_ocr,
            use_real_embedder=use_real_embedder,
        )

    use_real_ocr = os.getenv("DHD_USE_REAL_OCR", "1") == "1"
    use_real_embedder = os.getenv("DHD_USE_REAL_EMBEDDING", "1") == "1"
    return _cached_container(use_real_ocr, use_real_embedder)
