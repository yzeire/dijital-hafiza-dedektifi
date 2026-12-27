"""Kosinus (384-D) + SQLite FTS5 hibrit arama motoru ve otomatik TF-IDF yedekleme."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

from app.core.config import (
    DB_PATH,
    EMBEDDING_DIM,
    EMBEDDING_MODEL_NAME,
    HYBRID_LEXICAL_WEIGHT,
    HYBRID_SCORE_THRESHOLD,
    HYBRID_SEMANTIC_WEIGHT,
)
from app.core.contracts import IEmbedder
from app.core.exceptions import ModelNotReadyError
from app.core.models import SearchFilters, SearchHit
from app.db.connection import db_session
from app.db.repositories import ItemRepository, OcrRepository
from app.services.search.query import (
    extract_date_hint,
    extract_lexical_tokens,
    is_valid_query,
    snippet,
)
from app.services.search.tfidf import (
    MODE_LABEL_TFIDF,
    TfidfSearchEngine,
    query_fts_bm25_scores,
)
from app.services.search.vector_index import VectorIndex

_LOGGER = logging.getLogger(__name__)

MODE_LABEL_HYBRID: str = "Anlamsal (Hibrit)"
SearchMode = Literal["auto", "hybrid", "tfidf"]
_DATE_HINT_BOOST: float = 0.04


class HybridSearchEngine:
    """ISearchEngine sozlesmesini gercekleyen hibrit (0.75 anlamsal + 0.25 FTS5) motor.

    Embedding modeli kapali, indirilmemis veya veritabaninda vektor yoksa
    kullaniciyi kesintiye ugratmadan otomatik olarak TfidfSearchEngine'e duser.
    """

    def __init__(
        self,
        *,
        db_path: Path | str = DB_PATH,
        embedder: IEmbedder | None = None,
        vector_index: VectorIndex | None = None,
        tfidf_engine: TfidfSearchEngine | None = None,
        semantic_weight: float = HYBRID_SEMANTIC_WEIGHT,
        lexical_weight: float = HYBRID_LEXICAL_WEIGHT,
        score_threshold: float = HYBRID_SCORE_THRESHOLD,
        model_name: str = EMBEDDING_MODEL_NAME,
        expected_dim: int = EMBEDDING_DIM,
    ) -> None:
        self._db_path = db_path
        self._embedder = embedder
        self._vector_index = vector_index or VectorIndex(
            model_name=model_name,
            expected_dim=expected_dim,
        )
        self._tfidf = tfidf_engine or TfidfSearchEngine(
            db_path=db_path,
            score_threshold=score_threshold,
        )
        self._semantic_weight = float(semantic_weight)
        self._lexical_weight = float(lexical_weight)
        self._score_threshold = float(score_threshold)
        self._items = ItemRepository()
        self._ocr = OcrRepository()
        self._last_mode: str = MODE_LABEL_HYBRID

    @property
    def last_mode(self) -> str:
        """Son aramada gercekte kullanilan mod bilgisini dondurur."""
        return self._last_mode

    @property
    def vector_index(self) -> VectorIndex:
        """Bellek ici vektor indeksine salt erisim saglar."""
        return self._vector_index

    def invalidate(self) -> None:
        """Vektor ve TF-IDF indekslerini bir sonraki aramada yenilenmek uzere isaretler."""
        self._vector_index.invalidate()
        self._tfidf.invalidate()

    def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        k: int = 10,
        *,
        offset: int = 0,
        mode: SearchMode = "auto",
    ) -> list[SearchHit]:
        """Sorguyu on filtreli aday kume uzerinde hibrit (veya yedek TF-IDF) skorlar."""
        if not is_valid_query(query) or k <= 0:
            return []

        if mode == "tfidf" or self._embedder is None:
            self._last_mode = MODE_LABEL_TFIDF
            return self._tfidf.search(query, filters=filters, k=k, offset=offset)

        # Sorgu embedding'ini uret; model hazir degilse/hata verirse TF-IDF yedegine dus
        try:
            q_matrix = self._embedder.embed([query])
            if q_matrix.shape[0] == 0:
                self._last_mode = MODE_LABEL_TFIDF
                return self._tfidf.search(query, filters=filters, k=k, offset=offset)
            q_vec = q_matrix[0]
        except (ModelNotReadyError, Exception):
            _LOGGER.info("Embedding motoru kullanilamadi; TF-IDF yedek moduna gecildi.")
            self._last_mode = MODE_LABEL_TFIDF
            return self._tfidf.search(query, filters=filters, k=k, offset=offset)

        tokens = extract_lexical_tokens(query, strip_stopwords=True)
        date_hint = extract_date_hint(query)

        with db_session(self._db_path) as conn:
            if self._vector_index.ensure_loaded(conn) == 0:
                self._last_mode = MODE_LABEL_TFIDF
                return self._tfidf.search(query, filters=filters, k=k, offset=offset)

            candidates = self._items.list_candidate_ids(conn, filters=filters)
            if not candidates:
                self._last_mode = MODE_LABEL_HYBRID
                return []

            candidate_ids = [cid for cid, _ in candidates]
            candidate_dates = dict(candidates)
            candidate_set = set(candidate_ids)

            slice_limit = max(150, (max(0, offset) + k) * 5)
            sem_top_k = slice_limit if len(candidate_ids) > slice_limit else None
            sem_scores = self._vector_index.score_candidates(
                conn,
                q_vec,
                candidate_ids,
                top_k=sem_top_k,
                assume_loaded=True,
            )
            if not sem_scores:
                self._last_mode = MODE_LABEL_TFIDF
                return self._tfidf.search(query, filters=filters, k=k, offset=offset)

            fts_scores = query_fts_bm25_scores(conn, query, candidate_set, limit=slice_limit)
            self._last_mode = MODE_LABEL_HYBRID

            active_ids = sem_scores.keys() | fts_scores.keys()
            scored: list[tuple[float, str, int, float, float]] = []
            for cid in active_ids:
                sem = sem_scores.get(cid, 0.0)
                lex = fts_scores.get(cid, 0.0)
                total = self._semantic_weight * sem + self._lexical_weight * lex
                rec_date = candidate_dates.get(cid, "")
                if date_hint is not None and date_hint[0] <= rec_date <= date_hint[1]:
                    total = min(1.0, total + _DATE_HINT_BOOST)
                if total < self._score_threshold:
                    continue
                scored.append((total, rec_date, cid, sem, lex))

            if not scored:
                return []

            scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
            page_slice = scored[max(0, offset) : max(0, offset) + k]
            top_ids = [row[2] for row in page_slice]

            items_map = self._items.get_many(conn, top_ids)
            ocr_map = self._ocr.get_texts_for_items(conn, top_ids)

            hits: list[SearchHit] = []
            for total, _, cid, sem, lex in page_slice:
                item = items_map.get(cid)
                if item is None:
                    continue
                snip_text, matched_in = snippet(
                    item,
                    ocr_map.get(cid, ""),
                    tokens,
                    escape_html=False,
                )
                hits.append(
                    SearchHit(
                        item=item,
                        score=round(total, 4),
                        semantic=round(sem, 4),
                        lexical=round(lex, 4),
                        snippet=snip_text,
                        matched_in=matched_in,
                    )
                )
            return hits
