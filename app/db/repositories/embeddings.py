"""item_embeddings tablosu BLOB okuma/yazma repository islemleri."""

from __future__ import annotations

import sqlite3


class EmbeddingRepository:
    """384-D float32 vektor BLOB'larini saklar ve okur."""

    def upsert(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        model_name: str,
        vector_dim: int,
        embedding_blob: bytes,
        text_hash: str,
        updated_at: str,
    ) -> None:
        """Kaydin belirli bir modele ait vektor BLOB'unu ekler veya gunceller."""
        conn.execute(
            """
            INSERT INTO item_embeddings (
                item_id, model_name, vector_dim, embedding_blob, text_hash, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (item_id, model_name) DO UPDATE SET
                vector_dim = excluded.vector_dim,
                embedding_blob = excluded.embedding_blob,
                text_hash = excluded.text_hash,
                updated_at = excluded.updated_at;
            """,
            (item_id, model_name, vector_dim, embedding_blob, text_hash, updated_at),
        )

    def get_by_item_id(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        model_name: str,
    ) -> tuple[bytes, str] | None:
        """Kaydin BLOB vektorunu ve text_hash degerini dondurur."""
        row = conn.execute(
            """
            SELECT embedding_blob, text_hash
            FROM item_embeddings
            WHERE item_id = ? AND model_name = ?;
            """,
            (item_id, model_name),
        ).fetchone()
        if row is None:
            return None
        return bytes(row["embedding_blob"]), str(row["text_hash"])

    def load_all_vectors(
        self,
        conn: sqlite3.Connection,
        model_name: str,
    ) -> list[tuple[int, bytes]]:
        """Belirtilen modele ait tum (item_id, embedding_blob) ciftlerini dondurur."""
        rows = conn.execute(
            """
            SELECT item_id, embedding_blob
            FROM item_embeddings
            WHERE model_name = ?
            ORDER BY item_id ASC;
            """,
            (model_name,),
        ).fetchall()
        return [(int(r["item_id"]), bytes(r["embedding_blob"])) for r in rows]
