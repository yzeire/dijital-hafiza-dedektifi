"""memory_items tablosu icin CRUD ve filtreli listeleme repository islemleri."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from typing import Any

from app.core.models import ItemType, MemoryItem, SearchFilters
from app.db.repositories.tags import TagRepository, normalize_tags


def _build_filter_sql(filters: SearchFilters | None) -> tuple[str, list[Any]]:
    """Tarih, tur ve etiket filtrelerinden parametreli WHERE/JOIN parcasi uretir."""
    clauses: list[str] = []
    params: list[Any] = []
    join_sql = ""

    if filters is not None:
        if filters.user_id is not None:
            clauses.append("m.user_id = ?")
            params.append(int(filters.user_id))
        if filters.date_from:
            clauses.append("m.record_date >= ?")
            params.append(filters.date_from)
        if filters.date_to:
            clauses.append("m.record_date <= ?")
            params.append(filters.date_to)
        if filters.types:
            placeholders = ",".join("?" for _ in filters.types)
            clauses.append(f"m.item_type IN ({placeholders})")
            params.extend(filters.types)
        if filters.tags:
            norm_tags = normalize_tags(filters.tags)
            if norm_tags:
                placeholders = ",".join("?" for _ in norm_tags)
                join_sql = (
                    "JOIN item_tags AS it ON it.item_id = m.id JOIN tags AS t ON t.id = it.tag_id "
                )
                clauses.append(f"t.name IN ({placeholders})")
                params.extend(norm_tags)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return f"{join_sql}{where_sql}", params


def _row_to_item(row: sqlite3.Row, tags: tuple[str, ...] = ()) -> MemoryItem:
    item_type: ItemType = row["item_type"]  # type: ignore[assignment]
    raw_uid = row["user_id"] if "user_id" in row.keys() else None
    return MemoryItem(
        id=int(row["id"]),
        item_type=item_type,
        title=str(row["title"]),
        content_text=str(row["content_text"]),
        source_url=str(row["source_url"]) if row["source_url"] is not None else None,
        file_path=str(row["file_path"]) if row["file_path"] is not None else None,
        user_note=str(row["user_note"]),
        record_date=str(row["record_date"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
        tags=tags,
        user_id=int(raw_uid) if raw_uid is not None else None,
    )


class ItemRepository:
    """memory_items tablosu CRUD ve filtreli sorgular."""

    def __init__(self, tag_repo: TagRepository | None = None) -> None:
        self._tag_repo = tag_repo or TagRepository()

    def create(
        self,
        conn: sqlite3.Connection,
        *,
        item_type: ItemType,
        title: str,
        content_text: str,
        source_url: str | None,
        file_path: str | None,
        user_note: str,
        record_date: str,
        created_at: str,
        user_id: int | None = None,
    ) -> int:
        """Yeni kayit ekler ve olusan item_id'yi dondurur."""
        cur = conn.execute(
            """
            INSERT INTO memory_items (
                user_id, item_type, title, content_text, source_url, file_path,
                user_note, record_date, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                int(user_id) if user_id is not None else None,
                item_type,
                title,
                content_text,
                source_url,
                file_path,
                user_note,
                record_date,
                created_at,
                created_at,
            ),
        )
        return int(cur.lastrowid)

    def get(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        *,
        user_id: int | None = None,
    ) -> MemoryItem | None:
        """Verilen ID'ye sahip kaydi etiketleriyle birlikte dondurur."""
        if user_id is not None:
            row = conn.execute(
                "SELECT * FROM memory_items WHERE id = ? AND user_id = ?;",
                (item_id, int(user_id)),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM memory_items WHERE id = ?;",
                (item_id,),
            ).fetchone()
        if row is None:
            return None
        tags_map = self._tag_repo.get_tags_for_items(conn, [item_id])
        return _row_to_item(row, tags_map.get(item_id, ()))

    def list(
        self,
        conn: sqlite3.Connection,
        filters: SearchFilters | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[MemoryItem]:
        """Filtrelere gore kayitlari sayfali ve N+1 olmadan listeler."""
        filter_sql, params = _build_filter_sql(filters)
        distinct_kw = "DISTINCT " if (filters is not None and filters.tags) else ""
        rows = conn.execute(
            f"""
            SELECT {distinct_kw}m.*
            FROM memory_items AS m
            {filter_sql}
            ORDER BY m.record_date DESC, m.id DESC
            LIMIT ? OFFSET ?;
            """,  # nosec B608 - filter_sql yalniz ? yer tutuculari icerir  # noqa: S608
            (*params, limit, offset),
        ).fetchall()
        item_ids = [int(r["id"]) for r in rows]
        tags_map = self._tag_repo.get_tags_for_items(conn, item_ids)
        return [_row_to_item(r, tags_map.get(int(r["id"]), ())) for r in rows]

    def count(
        self,
        conn: sqlite3.Connection,
        filters: SearchFilters | None = None,
    ) -> int:
        """Filtrelere uyan toplam kayit sayisini tek sorguda dondurur."""
        filter_sql, params = _build_filter_sql(filters)
        count_expr = (
            "COUNT(DISTINCT m.id)" if (filters is not None and filters.tags) else "COUNT(*)"
        )
        row = conn.execute(
            f"""
            SELECT {count_expr} AS cnt
            FROM memory_items AS m
            {filter_sql};
            """,  # nosec B608 - filter_sql yalniz ? yer tutuculari icerir  # noqa: S608
            tuple(params),
        ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def count_by_type(
        self,
        conn: sqlite3.Connection,
        *,
        user_id: int | None = None,
    ) -> dict[str, int]:
        """Tum icerik turleri icin kayit sayilarini tek GROUP BY sorgusunda dondurur."""
        if user_id is not None:
            rows = conn.execute(
                """
                SELECT item_type, COUNT(*) AS cnt
                FROM memory_items
                WHERE user_id = ?
                GROUP BY item_type;
                """,
                (int(user_id),),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT item_type, COUNT(*) AS cnt FROM memory_items GROUP BY item_type;"
            ).fetchall()
        counts = {"screenshot": 0, "note": 0, "link": 0, "drawing": 0}
        for row in rows:
            counts[str(row["item_type"])] = int(row["cnt"])
        return counts

    def list_candidate_ids(
        self,
        conn: sqlite3.Connection,
        filters: SearchFilters | None = None,
    ) -> list[tuple[int, str]]:
        """On filtreyi SQL'de uygulayarak (item_id, record_date) aday ciftlerini dondurur."""
        filter_sql, params = _build_filter_sql(filters)
        distinct_kw = "DISTINCT " if (filters is not None and filters.tags) else ""
        rows = conn.execute(
            f"""
            SELECT {distinct_kw}m.id, m.record_date
            FROM memory_items AS m
            {filter_sql}
            ORDER BY m.id ASC;
            """,  # nosec B608 - filter_sql yalniz ? yer tutuculari icerir  # noqa: S608
            tuple(params),
        ).fetchall()
        return [(int(r["id"]), str(r["record_date"])) for r in rows]

    def get_many(
        self,
        conn: sqlite3.Connection,
        item_ids: Sequence[int],
    ) -> dict[int, MemoryItem]:
        """Verilen item_id listesi icin kayitlari etiketleriyle tek seferde (N+1'siz) yukler."""
        unique_ids = list(dict.fromkeys(int(i) for i in item_ids))
        if not unique_ids:
            return {}
        placeholders = ",".join("?" for _ in unique_ids)
        rows = conn.execute(
            f"SELECT * FROM memory_items WHERE id IN ({placeholders});",  # nosec B608  # noqa: S608
            tuple(unique_ids),
        ).fetchall()
        tags_map = self._tag_repo.get_tags_for_items(conn, unique_ids)
        return {int(r["id"]): _row_to_item(r, tags_map.get(int(r["id"]), ())) for r in rows}

    def update(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        *,
        title: str,
        content_text: str,
        user_note: str,
        record_date: str,
        updated_at: str,
        user_id: int | None = None,
    ) -> bool:
        """Kaydin duzenlenebilir alanlarini gunceller."""
        if user_id is not None:
            cur = conn.execute(
                """
                UPDATE memory_items
                SET title = ?, content_text = ?, user_note = ?,
                    record_date = ?, updated_at = ?
                WHERE id = ? AND user_id = ?;
                """,
                (title, content_text, user_note, record_date, updated_at, item_id, int(user_id)),
            )
        else:
            cur = conn.execute(
                """
                UPDATE memory_items
                SET title = ?, content_text = ?, user_note = ?,
                    record_date = ?, updated_at = ?
                WHERE id = ?;
                """,
                (title, content_text, user_note, record_date, updated_at, item_id),
            )
        return cur.rowcount > 0

    def delete(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        *,
        user_id: int | None = None,
    ) -> tuple[bool, str | None]:
        """Kaydi siler; (silindi_mi, varsa_eski_file_path) ciftini dondurur."""
        if user_id is not None:
            row = conn.execute(
                "SELECT file_path FROM memory_items WHERE id = ? AND user_id = ?;",
                (item_id, int(user_id)),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT file_path FROM memory_items WHERE id = ?;",
                (item_id,),
            ).fetchone()
        if row is None:
            return False, None
        file_path = str(row["file_path"]) if row["file_path"] is not None else None
        if user_id is not None:
            conn.execute(
                "DELETE FROM memory_items WHERE id = ? AND user_id = ?;",
                (item_id, int(user_id)),
            )
        else:
            conn.execute("DELETE FROM memory_items WHERE id = ?;", (item_id,))
        return True, file_path
