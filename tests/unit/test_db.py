"""Veritabani semasi, migrasyon, kisitlar ve FTS5 birim testleri."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db.connection import db_session
from app.db.fts import delete_fts, reindex_fts, sanitize_fts_query
from app.db.migrate import run_migrations
from scripts.seed_synthetic import seed_synthetic


def test_migrations_create_schema_and_are_idempotent(tmp_path: Path) -> None:
    """Migrasyon 5 tabloyu + FTS5'i kurmali ve ikinci kez calisinca hata vermemelidir."""
    db_file = tmp_path / "test.db"
    v1 = run_migrations(db_file)
    v2 = run_migrations(db_file)
    assert v1 == 2
    assert v2 == 2

    with db_session(db_file) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'index');"
        ).fetchall()
        names = {str(row["name"]) for row in rows}
        assert {
            "users",
            "auth_sessions",
            "memory_items",
            "ocr_extractions",
            "item_embeddings",
            "tags",
            "item_tags",
            "memory_fts",
            "idx_items_type_date",
            "idx_items_user_date",
            "idx_item_tags_tag",
        }.issubset(names)


def test_check_unique_and_cascade_constraints(tmp_path: Path) -> None:
    """CHECK, UNIQUE ve ON DELETE CASCADE kisitlari dogru calismalidir."""
    db_file = tmp_path / "constraints.db"
    run_migrations(db_file)
    now = "2026-12-22T12:00:00Z"

    with db_session(db_file) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO memory_items (item_type, title, record_date, created_at, updated_at)
                VALUES ('pdf', 'Gecersiz tur', '2026-12-22', ?, ?);
                """,
                (now, now),
            )

        cur = conn.execute(
            """
            INSERT INTO memory_items (item_type, title, record_date, created_at, updated_at)
            VALUES ('screenshot', 'Ekran 1', '2026-12-22', ?, ?);
            """,
            (now, now),
        )
        item_id = int(cur.lastrowid)

        conn.execute(
            """
            INSERT INTO ocr_extractions (item_id, ocr_engine, extracted_text, processed_at)
            VALUES (?, 'fake', 'ornek metin', ?);
            """,
            (item_id, now),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO ocr_extractions (item_id, ocr_engine, extracted_text, processed_at)
                VALUES (?, 'fake', 'ikinci kayit', ?);
                """,
                (item_id, now),
            )

        conn.execute(
            """
            INSERT INTO item_embeddings (
                item_id, model_name, vector_dim, embedding_blob, text_hash, updated_at
            )
            VALUES (?, 'minilm', 384, ?, 'abc', ?);
            """,
            (item_id, b"\x00" * 16, now),
        )
        conn.execute("DELETE FROM memory_items WHERE id = ?;", (item_id,))

        ocr_count = conn.execute("SELECT COUNT(*) FROM ocr_extractions;").fetchone()[0]
        emb_count = conn.execute("SELECT COUNT(*) FROM item_embeddings;").fetchone()[0]
        assert ocr_count == 0
        assert emb_count == 0


def test_fts_turkish_matching_and_query_sanitization(tmp_path: Path) -> None:
    """FTS5 Turkce karakterlerle eslesmeli ve ozel operatorleri temizlemelidir."""
    db_file = tmp_path / "fts.db"
    run_migrations(db_file)
    now = "2026-12-22T12:00:00Z"

    with db_session(db_file) as conn:
        cur = conn.execute(
            """
            INSERT INTO memory_items (
                item_type, title, content_text, user_note, record_date, created_at, updated_at
            )
            VALUES (
                'note',
                'İstanbul Kafe Rehberi',
                'Sıcak çay ve filtre kahve',
                '',
                '2026-12-22',
                ?,
                ?
            );
            """,
            (now, now),
        )
        item_id = int(cur.lastrowid)
        reindex_fts(conn, item_id)

        safe_q = sanitize_fts_query('İstanbul "kafe" OR * çay!')
        assert safe_q == '"istanbul" "kafe" "or" "çay"'
        assert sanitize_fts_query("... *** !!!") == ""

        hits = conn.execute(
            "SELECT item_id FROM memory_fts WHERE memory_fts MATCH ?;",
            (sanitize_fts_query("istanbul çay"),),
        ).fetchall()
        assert [int(r["item_id"]) for r in hits] == [item_id]

        delete_fts(conn, item_id)
        after_delete = conn.execute(
            "SELECT item_id FROM memory_fts WHERE memory_fts MATCH ?;",
            (sanitize_fts_query("istanbul"),),
        ).fetchall()
        assert after_delete == []


def test_type_date_query_uses_index(tmp_path: Path) -> None:
    """Tur ve tarih filtresi idx_items_type_date indeksini kullanmalidir."""
    db_file = tmp_path / "plan.db"
    run_migrations(db_file)

    with db_session(db_file) as conn:
        plan_rows = conn.execute(
            """
            EXPLAIN QUERY PLAN
            SELECT id FROM memory_items
            WHERE item_type = 'note' AND record_date >= '2026-12-01';
            """
        ).fetchall()
        plan_text = " ".join(str(row["detail"]) for row in plan_rows)
        assert "idx_items_type_date" in plan_text


def test_seed_synthetic_populates_records_quickly(tmp_path: Path) -> None:
    """seed_synthetic() 100 kaydi hizli ve eksiksiz olusturmalidir."""
    db_file = tmp_path / "seed.db"
    elapsed = seed_synthetic(count=100, db_path=db_file)
    assert elapsed < 5.0

    with db_session(db_file) as conn:
        items_cnt = conn.execute("SELECT COUNT(*) FROM memory_items;").fetchone()[0]
        fts_cnt = conn.execute("SELECT COUNT(*) FROM memory_fts;").fetchone()[0]
        assert items_cnt == 100
        assert fts_cnt == 100
