"""Tasarim sistemi token sabitleri ve Streamlit stil enjeksiyonu."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from app.core.config import (
    COLOR_ACCENT_AMBER,
    COLOR_BACKGROUND,
    COLOR_PRIMARY_INDIGO,
    COLOR_SECONDARY_SAGE,
    COLOR_SURFACE,
    COLOR_TEXT,
)

STYLES_PATH: Path = Path(__file__).resolve().parent / "styles.css"
NOIR_BG_PATH: Path = Path(__file__).resolve().parent / "assets" / "noir_bg.jpg"


@dataclass(frozen=True)
class ThemeTokens:
    """Uygulama genelinde kullanilan tek kaynak tasarim token'lari."""

    primary: str = COLOR_PRIMARY_INDIGO
    accent: str = COLOR_ACCENT_AMBER
    secondary: str = COLOR_SECONDARY_SAGE
    background: str = COLOR_BACKGROUND
    surface: str = COLOR_SURFACE
    surface_muted: str = "#F0EEF8"
    text: str = COLOR_TEXT
    text_muted: str = "#5B5A73"
    border: str = "#E3E1F0"
    warning: str = "#B7791F"
    danger: str = "#C0392B"

    font_family: str = 'ui-sans-serif, system-ui, "Segoe UI", Roboto, sans-serif'
    font_xs: str = "12px"
    font_sm: str = "14px"
    font_base: str = "16px"
    font_lg: str = "20px"
    font_xl: str = "28px"
    font_2xl: str = "36px"

    space_1: str = "4px"
    space_2: str = "8px"
    space_3: str = "12px"
    space_4: str = "16px"
    space_6: str = "24px"
    space_8: str = "32px"
    space_12: str = "48px"

    radius_card: str = "12px"
    radius_control: str = "8px"
    radius_pill: str = "999px"

    shadow_card: str = "0 1px 2px rgba(45, 42, 94, 0.08), 0 4px 12px rgba(45, 42, 94, 0.06)"


TOKENS = ThemeTokens()

ITEM_TYPE_COLORS: dict[str, str] = {
    "screenshot": TOKENS.primary,
    "note": TOKENS.secondary,
    "link": TOKENS.accent,
}


def load_css() -> str:
    """Yerel styles.css icerigini okur."""
    return STYLES_PATH.read_text(encoding="utf-8")


@st.cache_data(max_entries=2)
def _load_bg_data_uri(path_str: str) -> str:
    """Yerel arka plan gorselini cevrimdisi data URI (base64) olarak hazirlar."""
    bg_file = Path(path_str)
    if not bg_file.exists():
        return ""
    encoded = base64.b64encode(bg_file.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def inject_styles() -> None:
    """Tasarim token'larini, temel stilleri ve yerel Noir arka plani uygular."""
    css = load_css()
    bg_uri = _load_bg_data_uri(str(NOIR_BG_PATH))
    bg_override = ""
    if bg_uri:
        bg_override = (
            '\n[data-testid="stAppViewContainer"] {\n'
            f"  background-image: linear-gradient(180deg, rgba(16, 10, 11, 0.36) 0%, "
            f'rgba(14, 9, 10, 0.50) 100%), url("{bg_uri}") !important;\n'
            "  background-size: cover !important;\n"
            "  background-position: center center !important;\n"
            "  background-attachment: fixed !important;\n"
            "  background-repeat: no-repeat !important;\n"
            "}\n"
        )
    st.markdown(f"<style>{css}{bg_override}</style>", unsafe_allow_html=True)
