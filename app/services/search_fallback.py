"""Faz 09 oncesi arayuz gelistirmesi ve testler icin yerel FTS5 + sozcuksel arama motoru."""

from __future__ import annotations

import re
from pathlib import Path

from app.core.config import DB_PATH
from app.core.models import MemoryItem, SearchFilters, SearchHit
from app.core.text import normalize_tr
from app.db.connection import db_session
from app.db.fts import sanitize_fts_query
from app.db.repositories import ItemRepository, OcrRepository

_STOP_WORDS_TR: frozenset[str] = frozenset(
    {
        "ve",
        "veya",
        "ile",
        "icin",
        "için",
        "bir",
        "bu",
        "su",
        "şu",
        "o",
        "da",
        "de",
        "ki",
        "mi",
        "mu",
        "gecen",
        "geçen",
        "ay",
        "hafta",
        "dun",
        "dün",
        "bugun",
        "bugün",
        "arkadasimin",
        "arkadaşımın",
        "onerdigi",
        "önerdiği",
        "ilgili",
        "hakkinda",
        "hakkında",
    }
)
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def extract_query_tokens(query: str) -> list[str]:
    """Sorgudan Turkce stop-word'ler arindirilmis anlamsal terimleri cikarir."""
    normalized = normalize_tr(query)
    tokens = [t for t in _TOKEN_RE.findall(normalized) if len(t) >= 2]
    meaningful = [t for t in tokens if t not in _STOP_WORDS_TR]
    return meaningful or tokens


def _build_snippet(item: MemoryItem, ocr_text: str, tokens: list[str]) -> str:
    candidates = [
        ocr_text,
        item.content_text,
        item.user_note,
        item.title,
        item.source_url or "",
    ]
    for raw in candidates:
        text = " ".join(raw.split())
        if not text:
            continue
        norm = normalize_tr(text)
        if any(tok in norm for tok in tokens):
            return text[:180] + ("..." if len(text) > 180 else "")
    for raw in candidates:
        text = " ".join(raw.split())
        if text:
            return text[:180] + ("..." if len(text) > 180 else "")
    return ""


class LocalSearchEngine:
    """ISearchEngine sozlesmesini gercekleyen yerel FTS5 + terim eslestirme motoru."""

    def __init__(self, *, db_path: Path | str = DB_PATH) -> None:
        self._db_path = db_path
        self._items = ItemRepository()
        self._ocr = OcrRepository()

    def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        k: int = 10,
    ) -> list[SearchHit]:
        """Filtreleri uygular ve FTS5 + terim ortusmesine gore en alakali k sonucu dondurur."""
        tokens = extract_query_tokens(query)
        if not tokens:
            return []

        with db_session(self._db_path) as conn:
            candidates = self._items.list(conn, filters=filters, limit=500, offset=0)
            if not candidates:
                return []

            fts_scores = self._query_fts_scores(conn, tokens)
            hits: list[SearchHit] = []
            for item in candidates:
                if item.id is None:
                    continue
                ocr_res = self._ocr.get_by_item_id(conn, item.id)
                ocr_text = ocr_res.text if ocr_res else ""
                combined_norm = normalize_tr(
                    " ".join(
                        [
                            item.title,
                            item.content_text,
                            item.user_note,
                            ocr_text,
                            " ".join(item.tags),
                        ]
                    )
                )
                matched = sum(
                    1 for tok in tokens if tok in combined_norm or tok[:4] in combined_norm
                )
                token_score = matched / len(tokens)
                fts_score = fts_scores.get(item.id, 0.0)
                if matched == 0 and fts_score <= 0.0:
                    continue

                score = min(1.0, 0.65 * token_score + 0.35 * fts_score)
                if item.title and any(t in normalize_tr(item.title) for t in tokens):
                    score = min(1.0, score + 0.12)

                hits.append(
                    SearchHit(
                        item=item,
                        score=round(score, 4),
                        semantic=round(token_score, 4),
                        lexical=round(fts_score, 4),
                        snippet=_build_snippet(item, ocr_text, tokens),
                    )
                )

        hits.sort(key=lambda h: (h.score, h.item.record_date), reverse=True)
        return hits[:k]

    def _query_fts_scores(self, conn, tokens: list[str]) -> dict[int, float]:
        fts_expr = sanitize_fts_query(" ".join(tokens))
        if not fts_expr:
            return {}
        # OR ile genis eslesme sagla ki sorgudaki terimlerden biri gecse bile skorlansin
        or_expr = " OR ".join(fts_expr.split())
        rows = conn.execute(
            """
            SELECT item_id, bm25(memory_fts) AS rank
            FROM memory_fts
            WHERE memory_fts MATCH ?
            ORDER BY rank ASC
            LIMIT 100;
            """,
            (or_expr,),
        ).fetchall()
        if not rows:
            return {}
        raw_ranks = [abs(float(r["rank"])) for r in rows]
        max_rank = max(raw_ranks) or 1.0
        # bm25() negatif doner; 0'a yakin veya daha kucuk mutlak deger daha iyi eslesmedir
        scores: dict[int, float] = {}
        for row in rows:
            val = abs(float(row["rank"]))
            norm = 1.0 - (val / (max_rank + 1e-6)) * 0.5
            scores[int(row["item_id"])] = max(0.2, min(1.0, norm))
        return scores
