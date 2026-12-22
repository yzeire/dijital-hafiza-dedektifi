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
