"""item_embeddings tablosu BLOB okuma/yazma repository islemleri."""

from __future__ import annotations

import sqlite3

import numpy as np
from numpy.typing import NDArray

from app.core.config import EMBEDDING_DIM

FLOAT32_BYTES: int = 4


def vector_to_blob(
    vector: NDArray[np.float32],
    *,
    expected_dim: int = EMBEDDING_DIM,
) -> bytes:
    """1B float32 vektoru dogrular ve SQLite BLOB baytlarina donusturur."""
    arr = np.asarray(vector, dtype=np.float32)
    if arr.ndim != 1 or arr.shape[0] != expected_dim:
        raise ValueError(f"Beklenen vektor boyutu ({expected_dim},), gelen: {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Vektor NaN veya sonsuz deger iceremez.")
    return arr.tobytes()


def blob_to_vector(
    blob: bytes,
    *,
    expected_dim: int = EMBEDDING_DIM,
) -> NDArray[np.float32] | None:
    """SQLite BLOB baytlarini dogrulayarak 1B float32 vektore cozer.

    BLOB boyutu beklenen `expected_dim * 4` bayt ile uyusmuyorsa veya gecersiz
    (NaN/Inf) deger iceriyorsa None dondurur (bozuk veri -> yeniden indeksle).
    """
    expected_bytes = expected_dim * FLOAT32_BYTES
    if not isinstance(blob, (bytes, bytearray, memoryview)) or len(blob) != expected_bytes:
        return None
    arr = np.frombuffer(blob, dtype=np.float32).copy()
    if arr.shape != (expected_dim,) or not np.all(np.isfinite(arr)):
        return None
    return arr


def is_valid_blob(blob: bytes, *, expected_dim: int = EMBEDDING_DIM) -> bool:
    """BLOB baytlarinin gecerli bir float32 vektor temsil edip etmedigini dondurur."""
    return blob_to_vector(blob, expected_dim=expected_dim) is not None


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

    def upsert_vector(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        model_name: str,
        vector: NDArray[np.float32],
        text_hash: str,
        updated_at: str,
        *,
        expected_dim: int = EMBEDDING_DIM,
    ) -> None:
        """NumPy float32 vektorunu dogrular, BLOB'a cevirir ve kaydeder."""
        blob = vector_to_blob(vector, expected_dim=expected_dim)
        self.upsert(
            conn,
            item_id=item_id,
            model_name=model_name,
            vector_dim=expected_dim,
            embedding_blob=blob,
            text_hash=text_hash,
            updated_at=updated_at,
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

    def get_vector(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        model_name: str,
        *,
        expected_dim: int = EMBEDDING_DIM,
    ) -> tuple[NDArray[np.float32], str] | None:
        """Kaydin dogrulanmis float32 vektorunu ve text_hash degerini dondurur.

        Bozuk BLOB tespit edilirse None dondurur.
        """
        row = self.get_by_item_id(conn, item_id, model_name)
        if row is None:
            return None
        vec = blob_to_vector(row[0], expected_dim=expected_dim)
        if vec is None:
            return None
        return vec, row[1]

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

    def load_all_valid_vectors(
        self,
        conn: sqlite3.Connection,
        model_name: str,
        *,
        expected_dim: int = EMBEDDING_DIM,
    ) -> tuple[list[int], NDArray[np.float32], list[int]]:
        """Gecerli vektorleri (item_ids, matris, bozuk_item_ids) olarak yukler."""
        rows = self.load_all_vectors(conn, model_name)
        valid_ids: list[int] = []
        valid_vecs: list[NDArray[np.float32]] = []
        corrupt_ids: list[int] = []

        for item_id, blob in rows:
            vec = blob_to_vector(blob, expected_dim=expected_dim)
            if vec is None:
                corrupt_ids.append(item_id)
            else:
                valid_ids.append(item_id)
                valid_vecs.append(vec)

        if not valid_vecs:
            return [], np.empty((0, expected_dim), dtype=np.float32), corrupt_ids

        matrix = np.ascontiguousarray(np.vstack(valid_vecs), dtype=np.float32)
        return valid_ids, matrix, corrupt_ids

    def delete_by_item_id(self, conn: sqlite3.Connection, item_id: int) -> None:
        """Kayda ait tum embedding satirlarini siler."""
        conn.execute("DELETE FROM item_embeddings WHERE item_id = ?;", (item_id,))

    def count_by_model(self, conn: sqlite3.Connection, model_name: str) -> int:
        """Belirtilen model icin indekslenmis kayit sayisini dondurur."""
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM item_embeddings WHERE model_name = ?;",
            (model_name,),
        ).fetchone()
        return int(row["cnt"]) if row is not None else 0
