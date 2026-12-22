"""ItemsService CRUD, etiket normalizasyonu ve filtreleme birim testleri."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from app.core.exceptions import ValidationError
from app.core.models import SearchFilters
from app.db.connection import db_session
from app.db.migrate import run_migrations
from app.db.repositories import TagRepository, normalize_tags
from app.services.items_service import ItemsService


def _sample_png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (400, 300), color=(29, 122, 95)).save(buf, format="PNG")
    return buf.getvalue()


def _make_service(tmp_path: Path) -> ItemsService:
    db_file = tmp_path / "app.db"
    run_migrations(db_file)
    return ItemsService(
        db_path=db_file,
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )


def test_tag_normalization_and_limit() -> None:
    """Etiketler #kafe biciminde kucuk harf, tekrarsiz ve en cok 10 adet olmalidir."""
    tags = normalize_tags(["Kafe", "#KAFE", "  İstanbul Gezi ", "", "#öneri"])
    assert tags == ("#kafe", "#istanbul-gezi", "#öneri")

    with pytest.raises(ValidationError):
        normalize_tags([f"tag{i}" for i in range(11)])


def test_crud_screenshot_note_link_and_filters(tmp_path: Path) -> None:
    """Screenshot, not ve link ekleme, filtreli listeleme, guncelleme ve silme calismalidir."""
    svc = _make_service(tmp_path)

    shot = svc.add_screenshot(
        _sample_png(),
        filename="ekran.png",
        title="Moda Kafe",
        user_note="Selin önerdi",
        record_date="2026-12-10",
        tags=["kafe", "öneri"],
        ocr_text_override="Moda Kahve Atölyesi filtre kahve 65 TL",
    )
    note = svc.add_note(
        "Vize Ders Notu",
        "SQLite 3NF ve FTS5 kuralları",
        record_date="2026-12-15",
        tags=["ders"],
    )
    link = svc.add_link(
        "Python Docs",
        "https://docs.python.org/3/",
        content_text="Standart kütüphane",
        record_date="2026-12-20",
        tags=["ders", "yazılım"],
    )

    assert shot.id is not None and shot.file_path is not None
    assert Path(shot.file_path).exists()
    assert svc.count_items() == 3

    only_ders = svc.list_items(SearchFilters(tags=("ders",)))
    assert {i.id for i in only_ders} == {note.id, link.id}

    date_filtered = svc.list_items(
        SearchFilters(date_from="2026-12-14", date_to="2026-12-18", types=("note",))
    )
    assert [i.id for i in date_filtered] == [note.id]

    updated = svc.update_item(
        note.id,  # type: ignore[arg-type]
        title="Güncel Vize Notu",
        content_text="SQLite WAL modu",
        user_note="Tekrar edildi",
        record_date="2026-12-16",
        tags=["ders", "sınav"],
    )
    assert updated.title == "Güncel Vize Notu"
    assert updated.tags == ("#ders", "#sınav")

    with db_session(tmp_path / "app.db") as conn:
        tag_counts = TagRepository().list_all_with_counts(conn)
        assert any(name == "#ders" and cnt == 2 for name, _, cnt in tag_counts)

    # Silme: dosya + kucuk resim + DB + FTS temizlenmeli
    assert svc.delete_item(shot.id) is True
    assert not Path(shot.file_path).exists()
    assert svc.get_item(shot.id) is None
    assert svc.delete_item(note.id) is True  # type: ignore[arg-type]
    assert svc.delete_item(999999) is False


def test_service_field_validation(tmp_path: Path) -> None:
    """Baslik, uzunluk, tarih ve URL dogrulamasi hatalari sade Turkce ile reddetmelidir."""
    svc = _make_service(tmp_path)

    with pytest.raises(ValidationError):
        svc.add_note("", "Icerik")
    with pytest.raises(ValidationError):
        svc.add_note("A" * 121, "Icerik")
    with pytest.raises(ValidationError):
        svc.add_note("Gecerli", "Icerik", record_date="22-12-2026")
    with pytest.raises(ValidationError):
        svc.add_link("Gecersiz URL", "javascript:alert(1)")
