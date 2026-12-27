"""Model kapali/hatali iken devreye giren TF-IDF (word + char_wb 3-5) yedek arama motoru."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from scipy.sparse import csr_matrix
    from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import DB_PATH, HYBRID_SCORE_THRESHOLD
from app.core.models import SearchFilters, SearchHit
from app.core.text import normalize_tr
from app.db.connection import db_session
from app.db.repositories import ItemRepository, OcrRepository
from app.services.search.query import (
    extract_date_hint,
    extract_lexical_tokens,
    is_valid_query,
    sanitize_fts_query,
    snippet,
)

MODE_LABEL_TFIDF: str = "Hızlı yedek (TF-IDF)"
_TFIDF_WEIGHT: float = 0.70
_FTS_WEIGHT: float = 0.30
_DATE_HINT_BOOST: float = 0.04


def query_fts_bm25_scores(
    conn: sqlite3.Connection,
    query: str,
    candidate_id_set: set[int],
    *,
    limit: int = 200,
) -> dict[int, float]:
    """SQLite FTS5 bm25() skorlarini aday kume uzerinde min-max ile [0, 1]'e normalize eder."""
    fts_expr = sanitize_fts_query(query, strip_stopwords=True)
    if not fts_expr or not candidate_id_set:
        return {}

    # Turkce ekli sozcukler ("kafe" -> "kafesi") icin >=3 harfli FTS5 on-ek eslesmesi
    match_expr = " OR ".join(
        f"{term}*" if len(term.strip('"')) >= 3 else term for term in fts_expr.split(" OR ")
    )
    safe_limit = max(20, min(500, int(limit)))

    rows = conn.execute(
        """
        SELECT item_id, bm25(memory_fts) AS rank
        FROM memory_fts
        WHERE memory_fts MATCH ?
        ORDER BY rank ASC
        LIMIT ?;
        """,
        (match_expr, safe_limit),
    ).fetchall()

    filtered: list[tuple[int, float]] = [
        (int(r["item_id"]), float(r["rank"])) for r in rows if int(r["item_id"]) in candidate_id_set
    ]
    if not filtered:
        return {}

    # SQLite FTS5 bm25() daha iyi eslesmeler icin daha kucuk (daha negatif) deger dondurur.
    # Negatifini alarak "buyuk = daha iyi" yonune ceviriyoruz.
    strengths = [(-rank) for _, rank in filtered]
    min_s = min(strengths)
    max_s = max(strengths)

    if max_s - min_s < 1e-9:
        return {item_id: 1.0 for item_id, _ in filtered}

    span = max_s - min_s
    return {
        item_id: float(max(0.0, min(1.0, (strength - min_s) / span)))
        for (item_id, _), strength in zip(filtered, strengths, strict=True)
    }


class TfidfSearchEngine:
    """ISearchEngine sozlesmesini gercekleyen scikit-learn TF-IDF + FTS5 yedek motoru."""

    def __init__(
        self,
        *,
        db_path: Path | str = DB_PATH,
        score_threshold: float = HYBRID_SCORE_THRESHOLD,
    ) -> None:
        self._db_path = db_path
        self._score_threshold = float(score_threshold)
        self._items = ItemRepository()
        self._ocr = OcrRepository()

        self._word_vec: TfidfVectorizer | None = None
        self._char_vec: TfidfVectorizer | None = None
        self._matrix: csr_matrix | None = None
        self._item_ids: list[int] = []
        self._id_to_row: dict[int, int] = {}
        self._version: int = 0
        self._loaded_version: int = -1
        self._db_signature: tuple[int, str] | None = None
        self._last_mode: str = MODE_LABEL_TFIDF

    @property
    def mode(self) -> str:
        """Motorun arayuze bildirilen mod etiketi."""
        return MODE_LABEL_TFIDF

    @property
    def last_mode(self) -> str:
        """Son aramada kullanilan mod etiketi."""
        return self._last_mode

    def invalidate(self) -> None:
        """TF-IDF matrisini bir sonraki aramada yeniden kurmak uzere gecersiz kilar."""
        self._version += 1

    def _read_db_signature(self, conn: sqlite3.Connection) -> tuple[int, str]:
        row = conn.execute(
            """
            SELECT COUNT(*) AS cnt, COALESCE(MAX(updated_at), '') AS max_ts
            FROM memory_items;
            """
        ).fetchone()
        if row is None:
            return 0, ""
        return int(row["cnt"]), str(row["max_ts"])

    def _ensure_fitted(self, conn: sqlite3.Connection) -> int:
        sig = self._read_db_signature(conn)
        if (
            self._loaded_version == self._version
            and self._db_signature == sig
            and self._matrix is not None
        ):
            return len(self._item_ids)

        rows = conn.execute(
            """
            SELECT
                m.id AS item_id,
                m.title AS title,
                m.content_text AS content_text,
                m.user_note AS user_note,
                COALESCE(o.extracted_text, '') AS ocr_text,
                COALESCE(GROUP_CONCAT(t.name, ' '), '') AS tag_names
            FROM memory_items AS m
            LEFT JOIN ocr_extractions AS o ON o.item_id = m.id
            LEFT JOIN item_tags AS it ON it.item_id = m.id
            LEFT JOIN tags AS t ON t.id = it.tag_id
            GROUP BY m.id
            ORDER BY m.id ASC;
            """
        ).fetchall()

        self._item_ids = [int(r["item_id"]) for r in rows]
        self._id_to_row = {item_id: idx for idx, item_id in enumerate(self._item_ids)}
        self._loaded_version = self._version
        self._db_signature = sig

        if not rows:
            self._word_vec = None
            self._char_vec = None
            self._matrix = None
            return 0

        corpus = [
            normalize_tr(
                " ".join(
                    (
                        str(r["title"]),
                        str(r["content_text"]),
                        str(r["user_note"]),
                        str(r["ocr_text"]),
                        str(r["tag_names"]),
                    )
                )
            )
            for r in rows
        ]

        from scipy.sparse import hstack
        from sklearn.feature_extraction.text import TfidfVectorizer

        word_vec = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            sublinear_tf=True,
            preprocessor=normalize_tr,
            token_pattern=r"(?u)\b\w{2,}\b",  # nosec B106  # noqa: S106
        )
        char_vec = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            preprocessor=normalize_tr,
        )

        mats: list[Any] = []
        try:
            mats.append(word_vec.fit_transform(corpus))
            self._word_vec = word_vec
        except ValueError:
            self._word_vec = None

        try:
            mats.append(char_vec.fit_transform(corpus))
            self._char_vec = char_vec
        except ValueError:
            self._char_vec = None

        if not mats:
            self._matrix = None
            return 0

        combined = hstack(mats, format="csr").astype(np.float32)
        # Satir bazli L2 normalizasyon (word + char birlesiminde kosinus [0, 1] olsun)
        row_norms = np.sqrt(np.asarray(combined.multiply(combined).sum(axis=1)).ravel())
        inv_norms = np.where(row_norms > 0.0, 1.0 / row_norms, 0.0).astype(np.float32)
        self._matrix = combined.multiply(inv_norms[:, None]).tocsr()
        return len(self._item_ids)

    def _transform_query(self, query: str) -> csr_matrix | None:
        from scipy.sparse import hstack

        norm_q = normalize_tr(query)
        parts: list[Any] = []
        if self._word_vec is not None:
            parts.append(self._word_vec.transform([norm_q]))
        if self._char_vec is not None:
            parts.append(self._char_vec.transform([norm_q]))
        if not parts:
            return None
        q_mat = hstack(parts, format="csr").astype(np.float32)
        norm = float(np.sqrt(q_mat.multiply(q_mat).sum()))
        if norm <= 0.0:
            return None
        return (q_mat * (1.0 / norm)).tocsr()

    def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        k: int = 10,
        *,
        offset: int = 0,
    ) -> list[SearchHit]:
        """Filtrelenmis adaylar uzerinde TF-IDF + FTS5 skoru ile en alakali k sonucu dondurur."""
        self._last_mode = MODE_LABEL_TFIDF
        if not is_valid_query(query) or k <= 0:
            return []

        tokens = extract_lexical_tokens(query, strip_stopwords=True)
        date_hint = extract_date_hint(query)

        with db_session(self._db_path) as conn:
            candidates = self._items.list_candidate_ids(conn, filters=filters)
            if not candidates:
                return []

            if self._ensure_fitted(conn) == 0 or self._matrix is None:
                return []

            q_vec = self._transform_query(query)
            candidate_ids = [cid for cid, _ in candidates]
            candidate_dates = dict(candidates)
            candidate_set = set(candidate_ids)

            tfidf_scores: dict[int, float] = {}
            if q_vec is not None:
                id_to_row = self._id_to_row
                if len(candidate_ids) == len(self._item_ids) and all(
                    cid in id_to_row for cid in candidate_ids
                ):
                    sims = (self._matrix @ q_vec.T).toarray().ravel()
                    np.clip(sims, 0.0, 1.0, out=sims)
                    nz = np.flatnonzero(sims > 0.0)
                    for i in nz:
                        tfidf_scores[self._item_ids[int(i)]] = float(sims[int(i)])
                else:
                    matched_ids: list[int] = []
                    row_indices: list[int] = []
                    for cid in candidate_ids:
                        ridx = id_to_row.get(cid)
                        if ridx is not None:
                            matched_ids.append(cid)
                            row_indices.append(ridx)
                    if row_indices:
                        sub = self._matrix[row_indices]
                        sims = (sub @ q_vec.T).toarray().ravel()
                        np.clip(sims, 0.0, 1.0, out=sims)
                        nz = np.flatnonzero(sims > 0.0)
                        for i in nz:
                            tfidf_scores[matched_ids[int(i)]] = float(sims[int(i)])

            fts_limit = max(100, (max(0, offset) + k) * 5)
            fts_scores = query_fts_bm25_scores(conn, query, candidate_set, limit=fts_limit)

            active_ids = tfidf_scores.keys() | fts_scores.keys()
            scored: list[tuple[float, str, int, float, float]] = []
            for cid in active_ids:
                tf_score = tfidf_scores.get(cid, 0.0)
                lex_score = fts_scores.get(cid, 0.0)
                total = _TFIDF_WEIGHT * tf_score + _FTS_WEIGHT * lex_score
                rec_date = candidate_dates.get(cid, "")
                if date_hint is not None and date_hint[0] <= rec_date <= date_hint[1]:
                    total = min(1.0, total + _DATE_HINT_BOOST)
                if total < self._score_threshold:
                    continue
                scored.append((total, rec_date, cid, tf_score, lex_score))

            if not scored:
                return []

            scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
            page_slice = scored[max(0, offset) : max(0, offset) + k]
            top_ids = [row[2] for row in page_slice]

            items_map = self._items.get_many(conn, top_ids)
            ocr_map = self._ocr.get_texts_for_items(conn, top_ids)

            hits: list[SearchHit] = []
            for total, _, cid, tf_score, lex_score in page_slice:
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
                        semantic=round(tf_score, 4),
                        lexical=round(lex_score, 4),
                        snippet=snip_text,
                        matched_in=matched_in,
                    )
                )
            return hits
