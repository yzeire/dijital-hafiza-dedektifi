"""scripts/reindex_all.py toplu indeksleme betigi birim testleri."""

from __future__ import annotations

from pathlib import Path

from app.core.config import EMBEDDING_DIM, EMBEDDING_MODEL_NAME
from app.db.connection import db_session
from app.db.migrate import run_migrations
from app.db.repositories.embeddings import EmbeddingRepository
from app.services.fakes import FakeEmbedder
from scripts.reindex_all import reindex_all
from scripts.seed_synthetic import seed_synthetic


def test_reindex_all_indexes_skips_and_heals_corrupt(tmp_path: Path) -> None:
    """reindex_all eksik kayitlari indeksler, degismeyenleri atlar ve bozuk BLOB onarir."""
    db_path = tmp_path / "reindex.db"
    run_migrations(db_path)
    seed_synthetic(count=15, db_path=db_path)

    embedder = FakeEmbedder()
    first = reindex_all(
        db_path=db_path,
        embedder=embedder,
        batch_size=4,
        force=False,
        show_progress=False,
    )
    assert first.total == 15
    assert first.indexed == 15
    assert first.skipped == 0
    assert first.corrupt_rebuilt == 0

    # Ikinci calistirma: tum kayitlar text_hash eslesmesiyle atlanmali
    second = reindex_all(
        db_path=db_path,
        embedder=embedder,
        batch_size=4,
        force=False,
        show_progress=False,
    )
    assert second.indexed == 0
    assert second.skipped == 15

    # Bir BLOB'u boz -> sadece o kayit onarilmali
    repo = EmbeddingRepository()
    with db_session(db_path) as conn:
        first_id = int(
            conn.execute("SELECT id FROM memory_items ORDER BY id LIMIT 1;").fetchone()[0]
        )
        repo.upsert(
            conn,
            item_id=first_id,
            model_name=EMBEDDING_MODEL_NAME,
            vector_dim=EMBEDDING_DIM,
            embedding_blob=b"broken",
            text_hash="stale",
            updated_at="2026-12-27T12:00:00Z",
        )

    third = reindex_all(
        db_path=db_path,
        embedder=embedder,
        batch_size=4,
        force=False,
        show_progress=False,
    )
    assert third.indexed == 1
    assert third.corrupt_rebuilt == 1
    assert third.skipped == 14

    # --force ile tumu yeniden indekslenmeli
    forced = reindex_all(
        db_path=db_path,
        embedder=embedder,
        batch_size=4,
        force=True,
        show_progress=False,
    )
    assert forced.indexed == 15
    assert forced.skipped == 0
