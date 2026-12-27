"""Servis konteyneri (app/core/container.py) birim testleri."""

from __future__ import annotations

from pathlib import Path

from app.core.container import build_container
from app.core.contracts import IEmbedder, IOCREngine


def test_build_container_initializes_db_and_fake_services(tmp_path: Path) -> None:
    """Konteyner veritabanini migre etmeli ve sahte servisleri baglamalidir."""
    db_path = tmp_path / "test_memory.db"
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"

    container = build_container(
        db_path=db_path,
        uploads_dir=uploads,
        thumbs_dir=thumbs,
        use_real=False,
    )

    assert container.mode == "fake"
    assert isinstance(container.ocr_engine, IOCREngine)
    assert isinstance(container.embedder, IEmbedder)
    assert db_path.exists()

    saved = container.items_service.add_note(
        "Test notu",
        "Konteyner uzerinden kaydedildi.",
        tags=["faz05"],
    )
    assert saved.id is not None
    assert container.items_service.count_items() == 1


def test_build_container_wires_real_ocr_engines_when_enabled(tmp_path: Path) -> None:
    """use_real_ocr=True iken easyocr ve tesseract servisleri ayri erisilebilir olmalidir."""
    container = build_container(
        db_path=tmp_path / "real_ocr.db",
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
        use_real_ocr=True,
    )
    assert container.mode == "ocr-real"
    easy_svc = container.get_ocr_service("easyocr")
    tess_svc = container.get_ocr_service("tesseract")
    assert isinstance(easy_svc, IOCREngine)
    assert isinstance(tess_svc, IOCREngine)
    assert easy_svc is not tess_svc
