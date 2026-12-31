"""Kayit ekleme, okuma, guncelleme ve silme is mantigi servisi."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, date, datetime
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from app.core.config import DB_PATH, EMBEDDING_DIM, EMBEDDING_MODEL_NAME, THUMBS_DIR, UPLOADS_DIR
from app.core.contracts import IEmbedder, IOCREngine
from app.core.exceptions import ModelNotReadyError, StorageError, ValidationError
from app.core.models import MemoryItem, OcrResult, SearchFilters
from app.db.connection import db_session
from app.db.fts import delete_fts, reindex_fts
from app.db.repositories import (
    EmbeddingRepository,
    ItemRepository,
    OcrRepository,
    TagRepository,
)
from app.services.embedding import build_index_text_from_fields, compute_text_hash
from app.services.fakes import FakeEmbedder, FakeOCREngine
from app.services.storage import delete_item_files, safe_path, save_image
from app.ui.messages import (
    ERR_INVALID_DATE,
    ERR_INVALID_URL,
    ERR_ITEM_NOT_FOUND,
    ERR_TEXT_TOO_LONG,
    ERR_TITLE_REQUIRED,
    ERR_TITLE_TOO_LONG,
)

_LOGGER = logging.getLogger(__name__)

MAX_TITLE_LEN: int = 120
MAX_TEXT_LEN: int = 5000


def _now_iso() -> str:
    return datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today_iso() -> str:
    return date.today().isoformat()


def _validate_common_fields(
    title: str,
    content_text: str,
    user_note: str,
    record_date: str,
) -> tuple[str, str, str, str]:
    clean_title = title.strip()
    if not clean_title:
        raise ValidationError(ERR_TITLE_REQUIRED)
    if len(clean_title) > MAX_TITLE_LEN:
        raise ValidationError(ERR_TITLE_TOO_LONG)
    if len(content_text) > MAX_TEXT_LEN or len(user_note) > MAX_TEXT_LEN:
        raise ValidationError(ERR_TEXT_TOO_LONG)
    try:
        date.fromisoformat(record_date)
    except ValueError as exc:
        raise ValidationError(ERR_INVALID_DATE) from exc
    return clean_title, content_text.strip(), user_note.strip(), record_date


def _validate_http_url(url: str) -> str:
    clean_url = url.strip()
    parsed = urlparse(clean_url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValidationError(ERR_INVALID_URL)
    return clean_url


def _build_index_text(title: str, content_text: str, user_note: str, ocr_text: str = "") -> str:
    return build_index_text_from_fields(
        title=title,
        content_text=content_text,
        user_note=user_note,
        ocr_text=ocr_text,
    )


class ItemsService:
    """Ekran goruntusu, not ve baglanti kayitlarini yoneten CRUD servisi."""

    def __init__(
        self,
        *,
        db_path: Path | str = DB_PATH,
        ocr_engine: IOCREngine | None = None,
        embedder: IEmbedder | None = None,
        uploads_dir: Path = UPLOADS_DIR,
        thumbs_dir: Path = THUMBS_DIR,
    ) -> None:
        self._db_path = db_path
        self._ocr_engine: IOCREngine = ocr_engine or FakeOCREngine()
        self._embedder: IEmbedder = embedder or FakeEmbedder()
        self._uploads_dir = uploads_dir
        self._thumbs_dir = thumbs_dir
        self._items = ItemRepository()
        self._tags = TagRepository()
        self._ocr = OcrRepository()
        self._embeddings = EmbeddingRepository()

    def _require_item(self, conn, item_id: int) -> MemoryItem:
        item = self._items.get(conn, item_id)
        if item is None:
            raise StorageError("Kayıt oluşturulduktan sonra okunamadı.")
        return item

    def _upsert_embedding(
        self,
        conn,
        item_id: int,
        combined_text: str,
        updated_at: str,
    ) -> bool:
        if not combined_text:
            return False
        text_hash = compute_text_hash(combined_text)
        existing = self._embeddings.get_vector(
            conn,
            item_id,
            EMBEDDING_MODEL_NAME,
            expected_dim=EMBEDDING_DIM,
        )
        if existing is not None and existing[1] == text_hash:
            return False
        try:
            vector = self._embedder.embed([combined_text])[0]
            self._embeddings.upsert_vector(
                conn,
                item_id=item_id,
                model_name=EMBEDDING_MODEL_NAME,
                vector=vector,
                text_hash=text_hash,
                updated_at=updated_at,
                expected_dim=EMBEDDING_DIM,
            )
            return True
        except ModelNotReadyError:
            _LOGGER.info(
                "Embedding modeli hazir degil; kayit #%s TF-IDF yedek modunda kaldi.",
                item_id,
            )
            return False

    def add_screenshot(
        self,
        image_bytes: bytes,
        *,
        filename: str = "",
        title: str,
        user_note: str = "",
        record_date: str | None = None,
        tags: Sequence[str] = (),
        ocr_text_override: str | None = None,
        ocr_result: OcrResult | None = None,
        user_id: int | None = None,
    ) -> MemoryItem:
        """Gorseli guvenle kaydeder, OCR ve embedding ile indeksler.

        Onizlemede zaten OCR calistirildiysa `ocr_result` verilerek tekrar OCR
        calismasi engellenir; kullanici metni duzenlediyse `ocr_text_override`
        uzerinden guncellenir.
        """
        rec_date = record_date or _today_iso()
        clean_title, _, clean_note, rec_date = _validate_common_fields(
            title, "", user_note, rec_date
        )
        subdir = f"u_{int(user_id)}" if user_id is not None else None
        upload_path, _ = save_image(
            image_bytes,
            filename=filename,
            uploads_dir=self._uploads_dir,
            thumbs_dir=self._thumbs_dir,
            subdir=subdir,
        )
        now = _now_iso()
        try:
            if ocr_result is not None:
                ocr_res = ocr_result
            else:
                with Image.open(BytesIO(image_bytes)) as img:
                    ocr_res = self._ocr_engine.extract(img)
            if ocr_text_override is not None:
                ocr_res = OcrResult(
                    text=ocr_text_override.strip(),
                    confidence=ocr_res.confidence,
                    engine=ocr_res.engine,
                    lang=ocr_res.lang,
                    duration_ms=ocr_res.duration_ms,
                    low_confidence=ocr_res.low_confidence,
                    warning=ocr_res.warning,
                )
            with db_session(self._db_path) as conn:
                item_id = self._items.create(
                    conn,
                    item_type="screenshot",
                    title=clean_title,
                    content_text="",
                    source_url=None,
                    file_path=upload_path,
                    user_note=clean_note,
                    record_date=rec_date,
                    created_at=now,
                    user_id=user_id,
                )
                self._ocr.upsert(conn, item_id, ocr_res, now)
                self._tags.sync_item_tags(conn, item_id, tags, now)
                reindex_fts(conn, item_id)
                self._upsert_embedding(
                    conn,
                    item_id,
                    _build_index_text(clean_title, "", clean_note, ocr_res.text),
                    now,
                )
                return self._require_item(conn, item_id)
        except Exception:
            delete_item_files(
                upload_path,
                uploads_dir=self._uploads_dir,
                thumbs_dir=self._thumbs_dir,
                subdir=subdir,
            )
            raise

    def add_drawing(
        self,
        png_bytes: bytes,
        *,
        title: str,
        user_note: str = "",
        record_date: str | None = None,
        tags: Sequence[str] = (),
        user_id: int | None = None,
    ) -> MemoryItem:
        """Cizim Defterim'den gelen PNG cizimini kullanicinin dijital hafizasina kaydeder."""
        rec_date = record_date or _today_iso()
        clean_title, _, clean_note, rec_date = _validate_common_fields(
            title, "", user_note, rec_date
        )
        subdir = f"u_{int(user_id)}" if user_id is not None else None
        upload_path, _ = save_image(
            png_bytes,
            filename="cizim.png",
            uploads_dir=self._uploads_dir,
            thumbs_dir=self._thumbs_dir,
            subdir=subdir,
        )
        now = _now_iso()
        try:
            with db_session(self._db_path) as conn:
                item_id = self._items.create(
                    conn,
                    item_type="drawing",
                    title=clean_title,
                    content_text="",
                    source_url=None,
                    file_path=upload_path,
                    user_note=clean_note,
                    record_date=rec_date,
                    created_at=now,
                    user_id=user_id,
                )
                self._tags.sync_item_tags(conn, item_id, tags or ("cizim",), now)
                reindex_fts(conn, item_id)
                self._upsert_embedding(
                    conn,
                    item_id,
                    _build_index_text(clean_title, "", clean_note),
                    now,
                )
                return self._require_item(conn, item_id)
        except Exception:
            delete_item_files(
                upload_path,
                uploads_dir=self._uploads_dir,
                thumbs_dir=self._thumbs_dir,
                subdir=subdir,
            )
            raise

    def add_note(
        self,
        title: str,
        content_text: str,
        *,
        user_note: str = "",
        record_date: str | None = None,
        tags: Sequence[str] = (),
        user_id: int | None = None,
    ) -> MemoryItem:
        """Kisa not kaydi olusturur ve indeksler."""
        rec_date = record_date or _today_iso()
        clean_title, clean_content, clean_note, rec_date = _validate_common_fields(
            title, content_text, user_note, rec_date
        )
        now = _now_iso()
        with db_session(self._db_path) as conn:
            item_id = self._items.create(
                conn,
                item_type="note",
                title=clean_title,
                content_text=clean_content,
                source_url=None,
                file_path=None,
                user_note=clean_note,
                record_date=rec_date,
                created_at=now,
                user_id=user_id,
            )
            self._tags.sync_item_tags(conn, item_id, tags, now)
            reindex_fts(conn, item_id)
            self._upsert_embedding(
                conn,
                item_id,
                _build_index_text(clean_title, clean_content, clean_note),
                now,
            )
            return self._require_item(conn, item_id)

    def add_link(
        self,
        title: str,
        source_url: str,
        *,
        content_text: str = "",
        user_note: str = "",
        record_date: str | None = None,
        tags: Sequence[str] = (),
        user_id: int | None = None,
    ) -> MemoryItem:
        """Web baglantisi kaydi olusturur ve indeksler."""
        rec_date = record_date or _today_iso()
        clean_url = _validate_http_url(source_url)
        clean_title, clean_content, clean_note, rec_date = _validate_common_fields(
            title, content_text, user_note, rec_date
        )
        now = _now_iso()
        with db_session(self._db_path) as conn:
            item_id = self._items.create(
                conn,
                item_type="link",
                title=clean_title,
                content_text=clean_content,
                source_url=clean_url,
                file_path=None,
                user_note=clean_note,
                record_date=rec_date,
                created_at=now,
                user_id=user_id,
            )
            self._tags.sync_item_tags(conn, item_id, tags, now)
            reindex_fts(conn, item_id)
            self._upsert_embedding(
                conn,
                item_id,
                _build_index_text(clean_title, clean_content, clean_note),
                now,
            )
            return self._require_item(conn, item_id)

    def get_item(self, item_id: int, *, user_id: int | None = None) -> MemoryItem | None:
        """Tek bir kaydi ID (ve varsa kullanici izolasyonu) ile getirir."""
        with db_session(self._db_path) as conn:
            return self._items.get(conn, item_id, user_id=user_id)

    def list_items(
        self,
        filters: SearchFilters | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[MemoryItem]:
        """Filtrelenmis kayit listesini dondurur."""
        with db_session(self._db_path) as conn:
            return self._items.list(conn, filters=filters, limit=limit, offset=offset)

    def count_items(self, filters: SearchFilters | None = None) -> int:
        """Filtrelere uyan kayit sayisini dondurur."""
        with db_session(self._db_path) as conn:
            return self._items.count(conn, filters=filters)

    def count_by_type(self, *, user_id: int | None = None) -> dict[str, int]:
        """Tum icerik turlerinin kayit sayilarini tek sorguda dondurur."""
        with db_session(self._db_path) as conn:
            return self._items.count_by_type(conn, user_id=user_id)

    def get_ocr_result(self, item_id: int) -> OcrResult | None:
        """Kayda ait OCR ciktisini dondurur."""
        with db_session(self._db_path) as conn:
            return self._ocr.get_by_item_id(conn, item_id)

    def get_ocr_results_for_items(self, item_ids: Sequence[int]) -> dict[int, OcrResult]:
        """Verilen kayit ID'lerinin OCR sonuclarini tek sorguda (N+1'siz) dondurur."""
        with db_session(self._db_path) as conn:
            return self._ocr.get_results_for_items(conn, item_ids)

    def list_tag_counts(self, *, user_id: int | None = None) -> list[tuple[str, int]]:
        """Tum etiketleri (veya belirli kullanicinin etiketlerini) kullanim sayisiyla dondurur."""
        with db_session(self._db_path) as conn:
            return self._tags.list_tag_counts(conn, user_id=user_id)

    def resolve_thumb_path(self, item: MemoryItem) -> Path | None:
        """Kaydin kucuk resim yolunu guvenli sekilde cozer."""
        if not item.file_path:
            return None
        name = Path(item.file_path).name
        if not name:
            return None
        dirs = (
            [self._thumbs_dir / f"u_{int(item.user_id)}", self._thumbs_dir]
            if item.user_id is not None
            else [self._thumbs_dir]
        )
        for directory in dirs:
            if not directory.exists():
                continue
            try:
                candidate = safe_path(directory, name)
                if candidate.exists():
                    return candidate
            except ValidationError:
                continue
        return None

    def resolve_image_path(self, item: MemoryItem) -> Path | None:
        """Kaydin tam gorsel yolunu guvenli sekilde cozer."""
        if not item.file_path:
            return None
        name = Path(item.file_path).name
        if not name:
            return None
        dirs = (
            [self._uploads_dir / f"u_{int(item.user_id)}", self._uploads_dir]
            if item.user_id is not None
            else [self._uploads_dir]
        )
        for directory in dirs:
            if not directory.exists():
                continue
            try:
                candidate = safe_path(directory, name)
                if candidate.exists():
                    return candidate
            except ValidationError:
                continue
        return None

    def update_item(
        self,
        item_id: int,
        *,
        title: str,
        content_text: str,
        user_note: str,
        record_date: str,
        tags: Sequence[str] = (),
        ocr_text: str | None = None,
        user_id: int | None = None,
    ) -> MemoryItem:
        """Kaydi gunceller, FTS ve vektor indeksini yeniler."""
        clean_title, clean_content, clean_note, rec_date = _validate_common_fields(
            title, content_text, user_note, record_date
        )
        now = _now_iso()
        with db_session(self._db_path) as conn:
            updated = self._items.update(
                conn,
                item_id,
                title=clean_title,
                content_text=clean_content,
                user_note=clean_note,
                record_date=rec_date,
                updated_at=now,
                user_id=user_id,
            )
            if not updated:
                raise ValidationError(ERR_ITEM_NOT_FOUND)
            if ocr_text is not None:
                existing_ocr = self._ocr.get_by_item_id(conn, item_id)
                self._ocr.upsert(
                    conn,
                    item_id,
                    OcrResult(
                        text=ocr_text.strip(),
                        confidence=existing_ocr.confidence if existing_ocr else 1.0,
                        engine=existing_ocr.engine if existing_ocr else "manual",
                        lang=existing_ocr.lang if existing_ocr else "tr",
                    ),
                    now,
                )
            self._tags.sync_item_tags(conn, item_id, tags, now)
            reindex_fts(conn, item_id)
            ocr_row = self._ocr.get_by_item_id(conn, item_id)
            self._upsert_embedding(
                conn,
                item_id,
                _build_index_text(
                    clean_title,
                    clean_content,
                    clean_note,
                    ocr_row.text if ocr_row else "",
                ),
                now,
            )
            return self._require_item(conn, item_id)

    def delete_item(self, item_id: int, *, user_id: int | None = None) -> bool:
        """Kaydi, FTS satirini ve iliskili gorsel/kucuk resim dosyalarini siler."""
        with db_session(self._db_path) as conn:
            deleted, file_path = self._items.delete(conn, item_id, user_id=user_id)
            if not deleted:
                return False
            delete_fts(conn, item_id)
            self._embeddings.delete_by_item_id(conn, item_id)
        subdir = f"u_{int(user_id)}" if user_id is not None else None
        delete_item_files(
            file_path,
            uploads_dir=self._uploads_dir,
            thumbs_dir=self._thumbs_dir,
            subdir=subdir,
        )
        return True

    def delete_all_items(self, *, user_id: int | None = None) -> int:
        """Tum kayitlari (veya belirli kullanicinin kayitlarini) kalici siler."""
        with db_session(self._db_path) as conn:
            if user_id is not None:
                uid = int(user_id)
                rows = conn.execute(
                    "SELECT id, file_path FROM memory_items WHERE user_id = ?;",
                    (uid,),
                ).fetchall()
                total = len(rows)
                file_rows = [r for r in rows if r["file_path"] is not None]
                for r in rows:
                    delete_fts(conn, int(r["id"]))
                conn.execute("DELETE FROM memory_items WHERE user_id = ?;", (uid,))
            else:
                row = conn.execute("SELECT COUNT(*) AS cnt FROM memory_items;").fetchone()
                total = int(row["cnt"]) if row is not None else 0
                file_rows = conn.execute(
                    "SELECT file_path FROM memory_items WHERE file_path IS NOT NULL;"
                ).fetchall()
                conn.execute("DELETE FROM memory_fts;")
                conn.execute("DELETE FROM memory_items;")
                conn.execute("DELETE FROM tags;")

        # VACUUM islem disinda (autocommit) calistirilmalidir
        with db_session(self._db_path) as conn:
            conn.commit()
            conn.execute("VACUUM;")

        subdir = f"u_{int(user_id)}" if user_id is not None else None
        for frow in file_rows:
            delete_item_files(
                str(frow["file_path"]),
                uploads_dir=self._uploads_dir,
                thumbs_dir=self._thumbs_dir,
                subdir=subdir,
            )
        return total

    def get_storage_stats(self, *, user_id: int | None = None) -> dict[str, int | str]:
        """Yerel veritabani ve gorsel klasorlerinin disk kullanimini hesaplar."""
        db_file = Path(self._db_path)
        db_bytes = db_file.stat().st_size if db_file.exists() else 0

        def _dir_bytes(directory: Path) -> int:
            if not directory.exists():
                return 0
            return sum(p.stat().st_size for p in directory.iterdir() if p.is_file())

        if user_id is not None:
            sub = f"u_{int(user_id)}"
            uploads_bytes = _dir_bytes(self._uploads_dir / sub)
            thumbs_bytes = _dir_bytes(self._thumbs_dir / sub)
            item_cnt = self.count_items(SearchFilters(user_id=user_id))
        else:
            uploads_bytes = _dir_bytes(self._uploads_dir)
            thumbs_bytes = _dir_bytes(self._thumbs_dir)
            item_cnt = self.count_items()
        return {
            "item_count": item_cnt,
            "db_bytes": db_bytes,
            "uploads_bytes": uploads_bytes,
            "thumbs_bytes": thumbs_bytes,
            "total_bytes": db_bytes + uploads_bytes + thumbs_bytes,
            "data_dir": str(db_file.parent),
        }
