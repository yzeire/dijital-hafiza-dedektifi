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
from app.services.ocr import EasyOcrEngine, OcrService, TesseractEngine
from app.services.search_fallback import LocalSearchEngine


@dataclass(frozen=True)
class ServiceContainer:
    """Uygulama genelinde paylasilan servis orneklerini tutar."""

    items_service: ItemsService
    ocr_engine: IOCREngine
    embedder: IEmbedder
    search_engine: ISearchEngine
    mode: str = "fake"
    ocr_engines: dict[str, IOCREngine] | None = None

    def get_ocr_service(self, preferred_engine: str = "easyocr") -> IOCREngine:
        """Secilen birincil OCR motoruna gore orkestrasyon servisini dondurur."""
        if self.ocr_engines and preferred_engine in self.ocr_engines:
            return self.ocr_engines[preferred_engine]
        return self.ocr_engine


def build_container(
    *,
    db_path: Path | str = DB_PATH,
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
    use_real: bool | None = None,
    use_real_ocr: bool | None = None,
) -> ServiceContainer:
    """Veritabani migrasyonlarini calistirir ve servis konteynerini kurar.

    Faz 07 ile birlikte canli uygulamada gercek EasyOCR/Tesseract OCR servisi
    kullanilir; testlerde hizli calisma icin `use_real_ocr=False` secilebilir.
    """
    run_migrations(db_path)

    if use_real is None:
        use_real = os.getenv("DHD_USE_REAL_MODELS", "0") == "1"
    if use_real_ocr is None:
        use_real_ocr = use_real or os.getenv("DHD_USE_REAL_OCR", "0") == "1"

    ocr_engines: dict[str, IOCREngine]
    if use_real_ocr:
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

    embedder: IEmbedder = FakeEmbedder()
    search_engine: ISearchEngine = LocalSearchEngine(db_path=db_path)
    if use_real_ocr:
        mode = "ocr-real"
    else:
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
        ocr_engines=ocr_engines,
    )


@st.cache_resource
def get_container() -> ServiceContainer:
    """Streamlit oturumlari boyunca tek bir ServiceContainer ornegi dondurur."""
    use_real_ocr = os.getenv("DHD_USE_REAL_OCR", "1") == "1"
    return build_container(use_real_ocr=use_real_ocr)
