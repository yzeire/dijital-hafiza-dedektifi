"""Bellek ici N x 384 float32 vektor indeksi (tembel yukleme ve surum gecersiz kilma)."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from app.core.config import EMBEDDING_DIM, EMBEDDING_MODEL_NAME
from app.db.repositories.embeddings import EmbeddingRepository


class VectorIndex:
    """Tum kayit vektorlerini tek N x 384 float32 matriste tutar.

    - Tembel yukleme: ilk arama cagrildiginda SQLite'dan yuklenir.
    - Surum sayaci + DB imzasi (kayit sayisi, son guncelleme): ekleme/guncelleme/silme
      sonrasi indeks otomatik yenilenir.
    - Aday kume puanlamasi: tam matris kopyasi yapmadan indeks dizisiyle dilimler.
    """

    def __init__(
        self,
        *,
        model_name: str = EMBEDDING_MODEL_NAME,
        expected_dim: int = EMBEDDING_DIM,
        embedding_repo: EmbeddingRepository | None = None,
    ) -> None:
        self._model_name = model_name
        self._expected_dim = expected_dim
        self._repo = embedding_repo or EmbeddingRepository()

        self._matrix: NDArray[np.float32] = np.empty((0, expected_dim), dtype=np.float32)
        self._item_ids: list[int] = []
        self._id_to_row: dict[int, int] = {}
        self._version: int = 0
        self._loaded_version: int = -1
        self._db_signature: tuple[int, str] | None = None

    @property
    def version(self) -> int:
        """Indeks gecersiz kilma surum sayaci."""
        return self._version

    @property
    def size(self) -> int:
        """Bellekte yuklu gecerli vektor sayisi."""
        return len(self._item_ids)

    @property
    def is_loaded(self) -> bool:
        """Indeksin bellege yuklenip yuklenmedigini dondurur."""
        return self._loaded_version == self._version and self._db_signature is not None

    def invalidate(self) -> None:
        """Surum sayacini artirarak bir sonraki aramada yeniden yuklemeyi tetikler."""
        self._version += 1

    def _read_db_signature(self, conn: sqlite3.Connection) -> tuple[int, str]:
        row = conn.execute(
            """
            SELECT COUNT(*) AS cnt, COALESCE(MAX(updated_at), '') AS max_ts
            FROM item_embeddings
            WHERE model_name = ?;
            """,
            (self._model_name,),
        ).fetchone()
        if row is None:
            return 0, ""
        return int(row["cnt"]), str(row["max_ts"])

    def ensure_loaded(self, conn: sqlite3.Connection) -> int:
        """Indeks bos, eski veya DB degismisse SQLite'dan tek seferde yukler."""
        sig = self._read_db_signature(conn)
        if self._loaded_version == self._version and self._db_signature == sig:
            return len(self._item_ids)

        valid_ids, matrix, _ = self._repo.load_all_valid_vectors(
            conn,
            self._model_name,
            expected_dim=self._expected_dim,
        )
        self._item_ids = valid_ids
        self._matrix = np.ascontiguousarray(matrix, dtype=np.float32)
        self._id_to_row = {item_id: idx for idx, item_id in enumerate(valid_ids)}
        self._loaded_version = self._version
        self._db_signature = sig
        return len(self._item_ids)

    def score_candidates(
        self,
        conn: sqlite3.Connection,
        query_vector: NDArray[np.float32],
        candidate_ids: Sequence[int],
        *,
        top_k: int | None = None,
        assume_loaded: bool = False,
    ) -> dict[int, float]:
        """Yalnizca aday item_id'ler icin kosinus benzerligi (matris @ q) hesaplar.

        `top_k` verilirse aday kume icinden yalnizca en yuksek `top_k` skoru
        O(N) `np.argpartition` ile dilimleyip dondurur.
        """
        if not candidate_ids:
            return {}
        if not assume_loaded:
            if self.ensure_loaded(conn) == 0:
                return {}
        elif not self._item_ids:
            return {}

        q = np.ascontiguousarray(query_vector, dtype=np.float32).reshape(-1)
        if q.shape[0] != self._expected_dim:
            raise ValueError(
                f"Sorgu vektor boyutu hatali: beklenen {self._expected_dim}, gelen {q.shape[0]}"
            )

        id_to_row = self._id_to_row
        total_loaded = len(self._item_ids)

        # Hizli yol: tum yuklu kayitlar aday kume icindeyse kopyasiz dogrudan BLAS carpimi
        if len(candidate_ids) == total_loaded and all(cid in id_to_row for cid in candidate_ids):
            sims = self._matrix @ q
            np.clip(sims, 0.0, 1.0, out=sims)
            if top_k is not None and 0 < top_k < total_loaded:
                top_idx = np.argpartition(sims, -top_k)[-top_k:]
                return {self._item_ids[int(i)]: float(sims[int(i)]) for i in top_idx}
            return dict(zip(self._item_ids, sims.tolist(), strict=True))

        matched_ids: list[int] = []
        row_indices: list[int] = []
        for cid in candidate_ids:
            row_idx = id_to_row.get(cid)
            if row_idx is not None:
                matched_ids.append(cid)
                row_indices.append(row_idx)

        if not row_indices:
            return {}

        idx_arr = np.asarray(row_indices, dtype=np.intp)
        sims = self._matrix[idx_arr] @ q
        np.clip(sims, 0.0, 1.0, out=sims)
        n_matched = len(matched_ids)
        if top_k is not None and 0 < top_k < n_matched:
            top_idx = np.argpartition(sims, -top_k)[-top_k:]
            return {matched_ids[int(i)]: float(sims[int(i)]) for i in top_idx}
        return dict(zip(matched_ids, sims.tolist(), strict=True))
