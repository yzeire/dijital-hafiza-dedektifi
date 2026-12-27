"""Katmanlar arasi tasinan degismez (frozen) veri modelleri."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ItemType = Literal["screenshot", "note", "link"]


@dataclass(frozen=True)
class MemoryItem:
    """Kullanicinin kaydettigi tek bir dijital hafiza ogesi."""

    id: int | None
    item_type: ItemType
    title: str
    content_text: str = ""
    source_url: str | None = None
    file_path: str | None = None
    user_note: str = ""
    record_date: str = ""
    created_at: str = ""
    updated_at: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class OcrResult:
    """OCR motorundan donen metin cikarma sonucu."""

    text: str
    confidence: float
    engine: str
    lang: str
    duration_ms: float = 0.0
    low_confidence: bool = False
    warning: str | None = None


@dataclass(frozen=True)
class SearchFilters:
    """Arama sorgusuna uygulanan tarih, tur ve etiket filtreleri."""

    date_from: str | None = None
    date_to: str | None = None
    types: tuple[ItemType, ...] = ()
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class SearchHit:
    """Hibrit veya sozcuksel arama sonucundaki tek bir eslesme."""

    item: MemoryItem
    score: float
    semantic: float
    lexical: float
    snippet: str
    matched_in: str = ""
