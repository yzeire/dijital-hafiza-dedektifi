"""Faz 10 uctan uca arama ve AppTest entegrasyon testleri."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from app.core.config import PROJECT_ROOT
from app.core.container import build_container
from app.core.models import SearchFilters


def _make_png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (320, 200), color=(45, 42, 94)).save(buf, format="PNG")
    return buf.getvalue()


def test_e2e_kafe_scenario_and_combined_filters(tmp_path: Path) -> None:
    """Kafe dogal dil sorgusu ve 3 filtre birlikte calismalidir."""
    container = build_container(
        db_path=tmp_path / "e2e.db",
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    svc = container.items_service

    cafe_item = svc.add_screenshot(
        _make_png_bytes(),
        filename="kafe.png",
        title="Selin'in önerdiği Moda kafesi",
        user_note="Arkadaş önerisi, uygun fiyatlı çalışma yeri.",
        record_date="2026-11-28",
        tags=["kafe", "öneri"],
        ocr_text_override="Moda Kahve Atölyesi • Öğrencilere filtre kahve 65 TL, sakin masa.",
    )
    svc.add_note(
        "Lineer Cebir özdeğer notu",
        "Simetrik matrislerin özvektörleri diktir.",
        record_date="2026-12-10",
        tags=["ders"],
    )
    svc.add_link(
        "SQLite FTS5 dokümantasyonu",
        "https://www.sqlite.org/fts5.html",
        content_text="Tam metin arama ve BM25 sıralaması.",
        record_date="2026-12-15",
        tags=["sqlite"],
    )

    hits = container.search_engine.search(
        "Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe",
        k=10,
    )
    assert hits
    assert hits[0].item.id == cafe_item.id
    assert hits[0].score > 0.4

    # Uc filtre birlikte: tur + tarih araligi + etiket
    filtered_hits = container.search_engine.search(
        "kafe",
        filters=SearchFilters(
            types=("screenshot",),
            date_from="2026-11-01",
            date_to="2026-12-01",
            tags=("#kafe",),
        ),
        k=10,
    )
    assert len(filtered_hits) == 1
    assert filtered_hits[0].item.id == cafe_item.id

    # Dislayici filtre ile bos donmeli
    empty_hits = container.search_engine.search(
        "kafe",
        filters=SearchFilters(types=("link",)),
        k=10,
    )
    assert empty_hits == []


def test_apptest_search_and_archive_pages_render_without_errors() -> None:
    """Ara ve Arsiv sayfalari Streamlit AppTest altinda istisnasiz acilmalidir."""
    for page_path in (
        PROJECT_ROOT / "app/pages/search_page.py",
        PROJECT_ROOT / "app/pages/archive_page.py",
    ):
        at = AppTest.from_file(page_path, default_timeout=10)
        at.run()
        assert not at.exception
