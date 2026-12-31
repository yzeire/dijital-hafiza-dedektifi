"""Etiket normalizasyonu ve tags / item_tags repository islemleri."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

from app.core.exceptions import ValidationError
from app.core.text import normalize_tr
from app.ui.messages import ERR_TOO_MANY_TAGS

MAX_TAGS_PER_ITEM: int = 10


def normalize_tags(raw_tags: Sequence[str]) -> tuple[str, ...]:
    """Etiketleri '#kafe' biciminde kucuk harfli, tekrarsiz ve en cok 10 adet dondurur."""
    seen: set[str] = set()
    result: list[str] = []
    for raw in raw_tags:
        cleaned = normalize_tr(raw).lstrip("#").strip()
        if not cleaned:
            continue
        cleaned = cleaned.replace(" ", "-")
        tag = f"#{cleaned}"
        if tag not in seen:
            seen.add(tag)
            result.append(tag)
    if len(result) > MAX_TAGS_PER_ITEM:
        raise ValidationError(ERR_TOO_MANY_TAGS)
    return tuple(result)


class TagRepository:
    """tags ve item_tags tablolari uzerinde CRUD islemleri."""

    def sync_item_tags(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        tags: Sequence[str],
        assigned_at: str,
    ) -> tuple[str, ...]:
        """Kaydin etiketlerini normalize edip item_tags tablosuyla esitler."""
        normalized = normalize_tags(tags)
        conn.execute("DELETE FROM item_tags WHERE item_id = ?;", (item_id,))
        for tag_name in normalized:
            conn.execute(
                """
                INSERT OR IGNORE INTO tags (name, color_hex, created_at)
                VALUES (?, '#2D2A5E', ?);
                """,
                (tag_name, assigned_at),
            )
            row = conn.execute(
                "SELECT id FROM tags WHERE name = ?;",
                (tag_name,),
            ).fetchone()
            if row is not None:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO item_tags (item_id, tag_id, assigned_at)
                    VALUES (?, ?, ?);
                    """,
                    (item_id, int(row["id"]), assigned_at),
                )
        return normalized

    def get_tags_for_items(
        self,
        conn: sqlite3.Connection,
        item_ids: Sequence[int],
    ) -> dict[int, tuple[str, ...]]:
        """Verilen kayit ID'leri icin etiketleri tek sorguda (N+1 olmadan) getirir."""
        if not item_ids:
            return {}
        placeholders = ",".join("?" for _ in item_ids)
        rows = conn.execute(
            f"""
            SELECT it.item_id, t.name
            FROM item_tags AS it
            JOIN tags AS t ON t.id = it.tag_id
            WHERE it.item_id IN ({placeholders})
            ORDER BY it.item_id ASC, t.name ASC;
            """,  # nosec B608 - placeholders yalniz '?' icerir  # noqa: S608
            tuple(item_ids),
        ).fetchall()
        grouped: dict[int, list[str]] = {int(iid): [] for iid in item_ids}
        for row in rows:
            grouped[int(row["item_id"])].append(str(row["name"]))
        return {iid: tuple(names) for iid, names in grouped.items()}

    def list_tag_counts(
        self,
        conn: sqlite3.Connection,
        *,
        user_id: int | None = None,
    ) -> list[tuple[str, int]]:
        """Tum etiketleri (veya belirli kullanicinin etiketlerini) kullanim sayisiyla dondurur."""
        if user_id is not None:
            rows = conn.execute(
                """
                SELECT t.name, COUNT(it.item_id) AS cnt
                FROM tags AS t
                JOIN item_tags AS it ON it.tag_id = t.id
                JOIN memory_items AS m ON m.id = it.item_id
                WHERE m.user_id = ?
                GROUP BY t.id, t.name
                ORDER BY cnt DESC, t.name ASC;
                """,
                (int(user_id),),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT t.name, COUNT(it.item_id) AS cnt
                FROM tags AS t
                JOIN item_tags AS it ON it.tag_id = t.id
                GROUP BY t.id, t.name
                ORDER BY cnt DESC, t.name ASC;
                """
            ).fetchall()
        return [(str(r["name"]), int(r["cnt"])) for r in rows]

    def list_all_with_counts(
        self,
        conn: sqlite3.Connection,
    ) -> list[tuple[str, str, int]]:
        """Tum etiketleri kayit sayisiyla birlikte dondurur."""
        rows = conn.execute(
            """
            SELECT t.name, t.color_hex, COUNT(it.item_id) AS item_count
            FROM tags AS t
            LEFT JOIN item_tags AS it ON it.tag_id = t.id
            GROUP BY t.id
            HAVING item_count > 0
            ORDER BY item_count DESC, t.name ASC;
            """
        ).fetchall()
        return [(str(r["name"]), str(r["color_hex"]), int(r["item_count"])) for r in rows]
