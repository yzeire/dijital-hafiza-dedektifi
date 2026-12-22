"""Turkce metin normalizasyonu yardimcilari."""

from __future__ import annotations

import unicodedata


def normalize_tr(text: str) -> str:
    """Turkce I/i duyarli casefold ve Unicode NFC normalizasyonu uygular.

    Arama ve indeksleme katmanlarinin tamami ayni fonksiyonu kullanir.
    """
    if not text:
        return ""
    nfc = unicodedata.normalize("NFC", text)
    mapped = nfc.replace("İ", "i").replace("I", "ı")
    folded = mapped.casefold()
    normalized = unicodedata.normalize("NFC", folded)
    return " ".join(normalized.split())


def parse_tags(raw_tags: str) -> list[str]:
    """Virgul veya boslukla ayrilmis etiket metnini temiz listeye cevirir."""
    seen: set[str] = set()
    result: list[str] = []
    for token in raw_tags.replace(",", " ").split():
        clean = token.strip().lstrip("#").strip()
        if clean and clean.casefold() not in seen:
            seen.add(clean.casefold())
            result.append(clean)
    return result
