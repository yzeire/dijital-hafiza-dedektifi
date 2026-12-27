"""Tum kayitlari yerel embedding modeliyle toplu (yeniden) indeksler (Faz 08)."""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import (  # noqa: E402
    DB_PATH,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_DIM,
    EMBEDDING_MODEL_NAME,
    MODELS_CACHE_DIR,
)
from app.core.contracts import IEmbedder  # noqa: E402
from app.db.connection import db_session  # noqa: E402
from app.db.migrate import run_migrations  # noqa: E402
from app.db.repositories.embeddings import EmbeddingRepository, is_valid_blob  # noqa: E402
from app.services.embedding import (  # noqa: E402
    SentenceTransformerEmbedder,
    build_index_text_from_fields,
    compute_text_hash,
)
from app.services.fakes import FakeEmbedder  # noqa: E402


@dataclass(frozen=True)
class ReindexReport:
    """Toplu indeksleme calismasinin ozet istatistikleri."""

    total: int
    indexed: int
    skipped: int
    corrupt_rebuilt: int
    empty: int
    duration_seconds: float


def _render_progress(done: int, total: int, width: int = 28) -> str:
    if total <= 0:
        return "[----------------------------] 0/0 (%100)"
    ratio = min(1.0, max(0.0, done / total))
    filled = round(ratio * width)
    bar = "#" * filled + "-" * (width - filled)
    return f"[{bar}] {done}/{total} (%{round(ratio * 100)})"


def reindex_all(
    *,
    db_path: Path | str = DB_PATH,
    embedder: IEmbedder | None = None,
    model_name: str = EMBEDDING_MODEL_NAME,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    force: bool = False,
    show_progress: bool = True,
) -> ReindexReport:
    """Veritabanindaki tum kayitlari kontrol eder ve eksik/degisen vektorleri uretir."""
    start = time.perf_counter()
    run_migrations(db_path)

    active_embedder: IEmbedder = embedder or SentenceTransformerEmbedder(
        model_name=model_name,
        cache_dir=MODELS_CACHE_DIR,
        batch_size=batch_size,
        allow_download=True,
    )
    repo = EmbeddingRepository()
    now_iso = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.title, m.content_text, m.user_note,
                   COALESCE(o.extracted_text, '') AS ocr_text
            FROM memory_items m
            LEFT JOIN ocr_extractions o ON o.item_id = m.id
            ORDER BY m.id ASC;
            """
        ).fetchall()

        total = len(rows)
        skipped = 0
        empty = 0
        corrupt_rebuilt = 0
        pending: list[tuple[int, str, str]] = []

        for row in rows:
            item_id = int(row["id"])
            index_text = build_index_text_from_fields(
                title=str(row["title"] or ""),
                content_text=str(row["content_text"] or ""),
                user_note=str(row["user_note"] or ""),
                ocr_text=str(row["ocr_text"] or ""),
            )
            if not index_text:
                empty += 1
                continue

            text_hash = compute_text_hash(index_text)
            raw_existing = repo.get_by_item_id(conn, item_id, model_name)
            if raw_existing is not None:
                blob_ok = is_valid_blob(raw_existing[0], expected_dim=EMBEDDING_DIM)
                if not blob_ok:
                    corrupt_rebuilt += 1
                elif not force and raw_existing[1] == text_hash:
                    skipped += 1
                    continue

            pending.append((item_id, index_text, text_hash))

        indexed = 0
        step = max(1, int(batch_size))
        for offset in range(0, len(pending), step):
            batch = pending[offset : offset + step]
            vectors = active_embedder.embed([entry[1] for entry in batch])
            for (item_id, _, text_hash), vector in zip(batch, vectors, strict=True):
                repo.upsert_vector(
                    conn,
                    item_id=item_id,
                    model_name=model_name,
                    vector=vector,
                    text_hash=text_hash,
                    updated_at=now_iso,
                    expected_dim=EMBEDDING_DIM,
                )
                indexed += 1

            if show_progress:
                done_so_far = skipped + empty + indexed
                print(f"\r{_render_progress(done_so_far, total)}", end="", flush=True)

        if show_progress and total > 0:
            print(f"\r{_render_progress(total, total)}")

        if indexed > 0:
            conn.execute("ANALYZE;")

    return ReindexReport(
        total=total,
        indexed=indexed,
        skipped=skipped,
        corrupt_rebuilt=corrupt_rebuilt,
        empty=empty,
        duration_seconds=time.perf_counter() - start,
    )


def main() -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(
        description="Tum kayitlari 384-D yerel embedding vektorleriyle (yeniden) indeksler."
    )
    parser.add_argument("--db-path", type=Path, default=DB_PATH, help="SQLite veritabani yolu")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=EMBEDDING_BATCH_SIZE,
        help=f"Toplu islem boyutu (varsayilan: {EMBEDDING_BATCH_SIZE})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="text_hash ayni olsa bile tum kayitlari yeniden indeksler",
    )
    parser.add_argument(
        "--fake",
        action="store_true",
        help="Gercek model yerine hizli FakeEmbedder kullanir (test/deneme icin)",
    )
    args = parser.parse_args()

    embedder: IEmbedder = (
        FakeEmbedder()
        if args.fake
        else SentenceTransformerEmbedder(
            cache_dir=MODELS_CACHE_DIR,
            batch_size=args.batch_size,
            allow_download=True,
        )
    )
    report = reindex_all(
        db_path=args.db_path,
        embedder=embedder,
        batch_size=args.batch_size,
        force=args.force,
        show_progress=True,
    )
    print(
        f"Tamamlandi: toplam={report.total}, indekslenen={report.indexed}, "
        f"atlanan={report.skipped}, bozuk_onarilan={report.corrupt_rebuilt}, "
        f"sure={report.duration_seconds:.2f} sn"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
