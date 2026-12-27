"""ocr_extractions tablosu repository islemleri."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

from app.core.models import OcrResult


class OcrRepository:
    """OCR ciktilarini saklar ve okur."""

    def upsert(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        ocr_result: OcrResult,
        processed_at: str,
    ) -> None:
        """Kayda ait OCR sonucunu ekler veya gunceller."""
        conn.execute(
            """
            INSERT INTO ocr_extractions (
                item_id, ocr_engine, extracted_text,
                confidence_score, language_code, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (item_id) DO UPDATE SET
                ocr_engine = excluded.ocr_engine,
                extracted_text = excluded.extracted_text,
                confidence_score = excluded.confidence_score,
                language_code = excluded.language_code,
                processed_at = excluded.processed_at;
            """,
            (
                item_id,
                ocr_result.engine,
                ocr_result.text,
                float(ocr_result.confidence),
                ocr_result.lang,
                processed_at,
            ),
        )

    def get_by_item_id(
        self,
        conn: sqlite3.Connection,
        item_id: int,
    ) -> OcrResult | None:
        """Verilen kaydin OCR ciktisini dondurur."""
        row = conn.execute(
            """
            SELECT extracted_text, confidence_score, ocr_engine, language_code
            FROM ocr_extractions
            WHERE item_id = ?;
            """,
            (item_id,),
        ).fetchone()
        if row is None:
            return None
        return OcrResult(
            text=str(row["extracted_text"]),
            confidence=float(row["confidence_score"]),
            engine=str(row["ocr_engine"]),
            lang=str(row["language_code"]),
        )

    def get_texts_for_items(
        self,
        conn: sqlite3.Connection,
        item_ids: Sequence[int],
    ) -> dict[int, str]:
        """Verilen item_id listesinin OCR metinlerini tek sorguda dondurur."""
        unique_ids = list(dict.fromkeys(int(i) for i in item_ids))
        if not unique_ids:
            return {}
        placeholders = ",".join("?" for _ in unique_ids)
        rows = conn.execute(
            f"""
            SELECT item_id, extracted_text
            FROM ocr_extractions
            WHERE item_id IN ({placeholders});
            """,  # nosec B608  # noqa: S608
            tuple(unique_ids),
        ).fetchall()
        return {int(r["item_id"]): str(r["extracted_text"]) for r in rows}

    def get_results_for_items(
        self,
        conn: sqlite3.Connection,
        item_ids: Sequence[int],
    ) -> dict[int, OcrResult]:
        """Verilen item_id listesinin tam OCR sonuclarini tek sorguda (N+1'siz) dondurur."""
        unique_ids = list(dict.fromkeys(int(i) for i in item_ids))
        if not unique_ids:
            return {}
        placeholders = ",".join("?" for _ in unique_ids)
        rows = conn.execute(
            f"""
            SELECT item_id, extracted_text, confidence_score, ocr_engine, language_code
            FROM ocr_extractions
            WHERE item_id IN ({placeholders});
            """,  # nosec B608  # noqa: S608
            tuple(unique_ids),
        ).fetchall()
        return {
            int(r["item_id"]): OcrResult(
                text=str(r["extracted_text"]),
                confidence=float(r["confidence_score"]),
                engine=str(r["ocr_engine"]),
                lang=str(r["language_code"]),
            )
            for r in rows
        }
