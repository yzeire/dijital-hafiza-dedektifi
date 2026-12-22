"""Tasarim sistemi token'lari ve yerel CSS dosyasi icin birim testleri."""

from __future__ import annotations

from app.ui.theme import ITEM_TYPE_COLORS, TOKENS, load_css


def test_theme_tokens_match_design_spec() -> None:
    """Ana renk token'lari tasarim dokumani ile eslesmelidir."""
    assert TOKENS.primary == "#2D2A5E"
    assert TOKENS.accent == "#D96B27"
    assert TOKENS.secondary == "#1D7A5F"
    assert TOKENS.background == "#F6F5FB"
    assert set(ITEM_TYPE_COLORS.keys()) == {"screenshot", "note", "link"}


def test_styles_css_has_no_external_cdn_or_fonts() -> None:
    """Gizlilik geregi CSS icinde harici URL veya CDN bulunmamalidir."""
    css = load_css()
    assert "--color-primary: #2D2A5E;" in css
    assert "http://" not in css
    assert "https://" not in css
