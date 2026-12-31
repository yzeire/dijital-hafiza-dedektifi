"""Katmanlar arasi tasinan degismez (frozen) veri modelleri."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ItemType = Literal["screenshot", "note", "link", "drawing"]
ThemeMode = Literal["dark", "light", "system"]
BackgroundType = Literal["default", "preset", "solid", "gradient", "custom"]


@dataclass(frozen=True)
class UserPreferences:
    """Kullanicinin hesabina kayitli tema ve arka plan tercihleri."""

    theme_mode: ThemeMode = "dark"
    bg_type: BackgroundType = "default"
    bg_value: str = ""


@dataclass(frozen=True)
class UserProfile:
    """Kimligi dogrulanmis kullanici profili (parola hash'i icermez)."""

    id: int
    full_name: str
    email: str
    theme_mode: ThemeMode = "dark"
    bg_type: BackgroundType = "default"
    bg_value: str = ""
    created_at: str = ""
    updated_at: str = ""

    @property
    def preferences(self) -> UserPreferences:
        """Kullanicinin gorunum tercihlerini dondurur."""
        return UserPreferences(
            theme_mode=self.theme_mode,
            bg_type=self.bg_type,
            bg_value=self.bg_value,
        )


@dataclass(frozen=True)
class AuthSession:
    """Basarili giris/kayit sonrasi donen oturum bilgisi."""

    token: str
    user: UserProfile
    expires_at: str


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
    user_id: int | None = None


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
    """Arama sorgusuna uygulanan tarih, tur, etiket ve kullanici filtreleri."""

    date_from: str | None = None
    date_to: str | None = None
    types: tuple[ItemType, ...] = ()
    tags: tuple[str, ...] = ()
    user_id: int | None = None


@dataclass(frozen=True)
class SearchHit:
    """Hibrit veya sozcuksel arama sonucundaki tek bir eslesme."""

    item: MemoryItem
    score: float
    semantic: float
    lexical: float
    snippet: str
    matched_in: str = ""
