"""normalize_tr() Turkce metin normalizasyonu birim testleri."""

from __future__ import annotations

import unicodedata

from app.core.text import normalize_tr


def test_normalize_tr_handles_turkish_i_and_dotless_i() -> None:
    """Buyuk I -> ı ve buyuk İ -> i donusumu dogru calismalidir."""
    assert normalize_tr("İSTANBUL") == "istanbul"
    assert normalize_tr("IĞDIR") == "ığdır"
    assert normalize_tr("Isparta İle İzmir") == "ısparta ile izmir"


def test_normalize_tr_handles_decomposed_unicode_and_whitespace() -> None:
    """NFD bicimindeki birlesik karakterler NFC'ye donusmeli ve bosluklar duzenlenmelidir."""
    decomposed = unicodedata.normalize("NFD", "İğne   Şişli\tÇay")
    assert normalize_tr(decomposed) == "iğne şişli çay"


def test_normalize_tr_empty_string() -> None:
    """Bos metin bos dondurulmelidir."""
    assert normalize_tr("") == ""
    assert normalize_tr("   ") == ""
