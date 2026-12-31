"""Arsivi temiz ve goreli yollarla JSON / ZIP olarak disa aktarma servisi."""

from __future__ import annotations

import json
import zipfile
from datetime import UTC, date, datetime
from io import BytesIO
from pathlib import Path

from app.core.config import DB_PATH, UPLOADS_DIR
from app.core.exceptions import ValidationError
from app.core.models import SearchFilters
from app.db.connection import db_session
from app.db.repositories import ItemRepository, OcrRepository
from app.services.storage import safe_path

EXPORT_SCHEMA_VERSION: str = "1.0"


def default_export_filename(ext: str = "json") -> str:
    """Standart 'dijital-hafiza-YYYYMMDD.json' dosya adini uretir."""
    stamp = date.today().strftime("%Y%m%d")
    return f"dijital-hafiza-{stamp}.{ext.lstrip('.')}"


def _to_relative_upload_path(file_path: str | None) -> str | None:
    if not file_path:
        return None
    name = Path(file_path).name
    return f"uploads/{name}" if name else None


def build_export_payload(
    db_path: Path | str = DB_PATH,
    *,
    user_id: int | None = None,
) -> dict[str, object]:
    """Tum arsivi (veya belirli kullanicinin arsivini) vektorler haric hazirlar."""
    items_repo = ItemRepository()
    ocr_repo = OcrRepository()

    exported_items: list[dict[str, object]] = []
    filters = SearchFilters(user_id=user_id) if user_id is not None else None
    with db_session(db_path) as conn:
        items = items_repo.list(conn, filters=filters, limit=100_000, offset=0)
        for item in items:
            ocr_res = ocr_repo.get_by_item_id(conn, item.id) if item.id is not None else None
            exported_items.append(
                {
                    "id": item.id,
                    "item_type": item.item_type,
                    "title": item.title,
                    "content_text": item.content_text,
                    "source_url": item.source_url,
                    "relative_file_path": _to_relative_upload_path(item.file_path),
                    "user_note": item.user_note,
                    "record_date": item.record_date,
                    "created_at": item.created_at,
                    "updated_at": item.updated_at,
                    "tags": list(item.tags),
                    "ocr": (
                        {
                            "text": ocr_res.text,
                            "confidence": ocr_res.confidence,
                            "engine": ocr_res.engine,
                            "lang": ocr_res.lang,
                        }
                        if ocr_res is not None
                        else None
                    ),
                }
            )

    return {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "exported_at": datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "item_count": len(exported_items),
        "items": exported_items,
    }


def export_archive_json(
    db_path: Path | str = DB_PATH,
    *,
    user_id: int | None = None,
) -> str:
    """Tum arsivi UTF-8, okunabilir JSON metni olarak dondurur."""
    payload = build_export_payload(db_path=db_path, user_id=user_id)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def export_archive_zip_bytes(
    *,
    db_path: Path | str = DB_PATH,
    uploads_dir: Path = UPLOADS_DIR,
    user_id: int | None = None,
) -> bytes:
    """JSON arsivi ve mevcut gorsel dosyalarini bellek ici ZIP olarak paketler."""
    payload = build_export_payload(db_path=db_path, user_id=user_id)
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    base_dir = (uploads_dir / f"u_{int(user_id)}") if user_id is not None else uploads_dir

    buf = BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("archive.json", json_text.encode("utf-8"))
        for item_dict in payload["items"]:  # type: ignore[attr-defined]
            rel_path = item_dict.get("relative_file_path")
            if not rel_path:
                continue
            name = Path(str(rel_path)).name
            src: Path | None = None
            for candidate_dir in (base_dir, uploads_dir):
                if not candidate_dir.exists():
                    continue
                try:
                    cand = safe_path(candidate_dir, name)
                    if cand.is_file():
                        src = cand
                        break
                except ValidationError:
                    continue
            if src is not None:
                zf.write(src, arcname=f"uploads/{name}")

    return buf.getvalue()
