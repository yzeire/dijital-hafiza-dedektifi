"""SQLite FTS5 tam metin indeksleme ve guvenli sorgu temizleme yardimcilari."""

from __future__ import annotations

import re
import sqlite3

from app.core.text import normalize_tr

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
MAX_FTS_QUERY_LENGTH: int = 500
MAX_FTS_TOKENS: int = 32


def sanitize_fts_query(query: str) -> str:
    """Kullanici sorgusunu FTS5 MATCH sozdizimi icin guvenli hale getirir.

    Ozel FTS5 operatorleri (*, OR, AND, NEAR, tirnaklar) etkisizlestirilir;
    cok uzun sorgular sinirlanir.
    """
    normalized = normalize_tr(query[:MAX_FTS_QUERY_LENGTH])
    tokens = _TOKEN_RE.findall(normalized)[:MAX_FTS_TOKENS]
    if not tokens:
        return ""
    return " ".join(f'"{token}"' for token in tokens)


def delete_fts(conn: sqlite3.Connection, item_id: int) -> None:
    """Verilen item_id icin FTS5 indeks satirini siler."""
    conn.execute("DELETE FROM memory_fts WHERE item_id = ?;", (item_id,))


def reindex_fts(conn: sqlite3.Connection, item_id: int) -> None:
    """memory_items ve ocr_extractions verisini birlestirip FTS5 satirini yeniler."""
    row = conn.execute(
        """
        SELECT
            m.id AS item_id,
            m.title AS title,
            m.content_text AS content_text,
            m.user_note AS user_note,
            COALESCE(o.extracted_text, '') AS ocr_text
        FROM memory_items AS m
        LEFT JOIN ocr_extractions AS o ON o.item_id = m.id
        WHERE m.id = ?;
        """,
        (item_id,),
    ).fetchone()

    delete_fts(conn, item_id)
    if row is None:
        return

    conn.execute(
        """
        INSERT INTO memory_fts (item_id, title, content_text, user_note, ocr_text)
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            int(row["item_id"]),
            normalize_tr(str(row["title"])),
            normalize_tr(str(row["content_text"])),
            normalize_tr(str(row["user_note"])),
            normalize_tr(str(row["ocr_text"])),
        ),
    )
