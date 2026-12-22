"""Faz 11: JSON/ZIP disa aktarma, duzenleme ve kalici silme testleri."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image

from app.core.container import build_container
from app.services.export import (
    EXPORT_SCHEMA_VERSION,
    default_export_filename,
    export_archive_json,
    export_archive_zip_bytes,
)


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (200, 120), color=(29, 122, 95)).save(buf, format="PNG")
    return buf.getvalue()


def test_export_json_and_zip_use_relative_paths_only(tmp_path: Path) -> None:
    """Disa aktarma mutlak yol/kullanici adi sizdirmamali ve gecerli JSON/ZIP uretmelidir."""
    db_path = tmp_path / "memory.db"
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"
    container = build_container(db_path=db_path, uploads_dir=uploads, thumbs_dir=thumbs)

    container.items_service.add_screenshot(
        _png_bytes(),
        filename="ekran.png",
        title="Moda Kahve menusu",
        user_note="Filtre kahve 65 TL",
        tags=["kafe"],
        ocr_text_override="Moda Kahve Atolyesi",
    )
    container.items_service.add_note("Ders notu", "Lineer cebir ozet", tags=["ders"])

    raw_json = export_archive_json(db_path)
    assert str(tmp_path) not in raw_json
    parsed = json.loads(raw_json)
    assert parsed["schema_version"] == EXPORT_SCHEMA_VERSION
    assert parsed["item_count"] == 2
    ss_entry = next(i for i in parsed["items"] if i["item_type"] == "screenshot")
    assert ss_entry["relative_file_path"].startswith("uploads/")
    assert ss_entry["ocr"]["text"] == "Moda Kahve Atolyesi"

    zip_bytes = export_archive_zip_bytes(db_path=db_path, uploads_dir=uploads)
    with zipfile.ZipFile(BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert "archive.json" in names
        assert ss_entry["relative_file_path"] in names

    assert default_export_filename("json").startswith("dijital-hafiza-")


def test_edit_updates_search_and_delete_all_purges_everything(tmp_path: Path) -> None:
    """Duzenleme arama sonucunu guncellemeli, kalici silme tum izleri temizlemelidir."""
    db_path = tmp_path / "memory.db"
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"
    container = build_container(db_path=db_path, uploads_dir=uploads, thumbs_dir=thumbs)
    svc = container.items_service

    item = svc.add_screenshot(
        _png_bytes(),
        filename="not.png",
        title="Eski baslik",
        user_note="Eski ipucu",
        tags=["taslak"],
        ocr_text_override="Eski OCR metni",
    )
    assert item.id is not None

    svc.update_item(
        item.id,
        title="Yeni Kadikoy kutuphanesi",
        content_text="",
        user_note="Sessiz calisma alani",
        record_date="2026-12-20",
        tags=["calisma"],
        ocr_text="Yeni OCR metni Kadikoy",
    )

    hits_new = container.search_engine.search("Kadikoy kutuphanesi")
    assert len(hits_new) == 1
    assert hits_new[0].item.id == item.id
    assert container.search_engine.search("Eski baslik") == []

    stats = svc.get_storage_stats()
    assert stats["item_count"] == 1
    assert int(stats["uploads_bytes"]) > 0

    deleted_count = svc.delete_all_items()
    assert deleted_count == 1
    assert svc.count_items() == 0
    assert container.search_engine.search("Kadikoy") == []
    assert list(uploads.glob("*")) == []
    assert list(thumbs.glob("*")) == []
