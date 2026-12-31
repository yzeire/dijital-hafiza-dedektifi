"""Tasarim sistemi token sabitleri, coklu tema (koyu/acik/sistem) ve ozel arka plan."""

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
from app.core.models import UserProfile

STYLES_PATH: Path = Path(__file__).resolve().parent / "styles.css"
NOIR_BG_PATH: Path = Path(__file__).resolve().parent / "assets" / "noir_bg.jpg"

PRESET_BACKGROUNDS: dict[str, tuple[str, str]] = {
    "noir-desk": ("Noir Dedektif Masası", "noir_bg"),
    "midnight-library": (
        "Gece Kütüphanesi",
        "linear-gradient(145deg, #0F1324 0%, #1B1E36 55%, #12111D 100%)",
    ),
    "warm-parchment": (
        "Sıcak Parşömen",
        "linear-gradient(145deg, #F3EAE0 0%, #E7D8C5 100%)",
    ),
    "emerald-study": (
        "Zümrüt Çalışma Odası",
        "linear-gradient(145deg, #0D1F1B 0%, #14332C 55%, #0B1412 100%)",
    ),
    "minimal-slate": (
        "Minimalist Arduvaz",
        "linear-gradient(145deg, #161922 0%, #232836 100%)",
    ),
}

_LIGHT_THEME_VARS = """
  --color-bg: #F6F2EC;
  --color-surface: #FFFFFF;
  --color-surface-elevated: #FFFDF9;
  --color-surface-muted: #EFE7DC;
  --color-text: #1E1516;
  --color-text-muted: #5F4E49;
  --color-border: rgba(110, 52, 58, 0.20);
  --color-border-strong: rgba(110, 52, 58, 0.42);
  --color-privacy-bg: rgba(246, 238, 228, 0.92);
  --color-privacy-border: rgba(110, 52, 58, 0.22);
  --color-mark-bg: rgba(217, 107, 39, 0.24);
"""

_LIGHT_SURFACE_OVERRIDES = """
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #F8F3EC 0%, #EFE6DA 100%) !important;
  color: #1E1516 !important;
}
[data-testid="stSidebarNav"] a { color: #5F4E49 !important; }
[data-testid="stSidebarNav"] a[aria-current="page"] { color: #FFF7F2 !important; }
.dhd-hero__title, .dhd-page-header__title, .dhd-action-card__title,
.dhd-stats-card__title, .dhd-result-title, .dhd-sidebar-brand__title,
.dhd-empty-state__title, .dhd-stats-num, h1, h2, h3, h4 {
  color: #1E1516 !important;
}
.dhd-hero__subtitle, .dhd-action-card__desc, .dhd-result-snippet,
.dhd-sidebar-status, .dhd-stats-row, .dhd-privacy-compact {
  color: #4D3D38 !important;
}
.dhd-card, .dhd-action-card, .dhd-stats-card, .dhd-privacy-panel,
.dhd-sidebar-status, .dhd-detail-box, .dhd-empty-state {
  background: rgba(255, 253, 249, 0.92) !important;
  color: #1E1516 !important;
}
.stTextInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"] > div {
  background-color: #FFFFFF !important;
  color: #1E1516 !important;
}
.stButton > button, .stDownloadButton > button {
  background-color: #FFFFFF;
  color: #1E1516;
}
"""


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


@st.cache_data(max_entries=8)
def _load_bg_data_uri(path_str: str) -> str:
    """Yerel arka plan gorselini cevrimdisi data URI (base64) olarak hazirlar."""
    bg_file = Path(path_str)
    if not bg_file.exists():
        return ""
    encoded = base64.b64encode(bg_file.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _build_background_css(
    user: UserProfile | None,
    custom_bg_path: Path | None,
    theme_mode: str,
) -> str:
    bg_type = user.bg_type if user else "default"
    bg_value = user.bg_value if user else ""
    scrim = (
        "linear-gradient(180deg, rgba(246,242,236,0.72) 0%, rgba(240,233,223,0.78) 100%)"
        if theme_mode == "light"
        else "linear-gradient(180deg, rgba(16,10,11,0.36) 0%, rgba(14,9,10,0.52) 100%)"
    )

    if bg_type == "solid" and bg_value:
        return (
            '\n[data-testid="stAppViewContainer"] {\n'
            f"  background-color: {bg_value} !important;\n"
            "  background-image: none !important;\n"
            "}\n"
        )
    if bg_type == "gradient" and bg_value:
        return (
            '\n[data-testid="stAppViewContainer"] {\n'
            f"  background-image: {bg_value} !important;\n"
            "}\n"
        )
    if bg_type == "preset" and bg_value in PRESET_BACKGROUNDS:
        _, spec = PRESET_BACKGROUNDS[bg_value]
        if spec != "noir_bg":
            return (
                '\n[data-testid="stAppViewContainer"] {\n'
                f"  background-image: {spec} !important;\n"
                "}\n"
            )
    if bg_type == "custom" and custom_bg_path is not None and custom_bg_path.exists():
        uri = _load_bg_data_uri(str(custom_bg_path))
        if uri:
            return (
                '\n[data-testid="stAppViewContainer"] {\n'
                f'  background-image: {scrim}, url("{uri}") !important;\n'
                "  background-size: cover !important;\n"
                "  background-position: center center !important;\n"
                "  background-attachment: fixed !important;\n"
                "}\n"
            )

    bg_uri = _load_bg_data_uri(str(NOIR_BG_PATH))
    if bg_uri:
        return (
            '\n[data-testid="stAppViewContainer"] {\n'
            f'  background-image: {scrim}, url("{bg_uri}") !important;\n'
            "  background-size: cover !important;\n"
            "  background-position: center center !important;\n"
            "  background-attachment: fixed !important;\n"
            "}\n"
        )
    return ""


def inject_styles(
    user: UserProfile | None = None,
    *,
    custom_bg_path: Path | None = None,
) -> None:
    """Tasarim token'larini, secili temayi (koyu/acik/sistem) ve arka plani uygular."""
    css = load_css()
    theme_mode = user.theme_mode if user else "dark"

    theme_override = ""
    if theme_mode == "light":
        theme_override = f"\n:root {{{_LIGHT_THEME_VARS}}}\n{_LIGHT_SURFACE_OVERRIDES}\n"
    elif theme_mode == "system":
        theme_override = (
            f"\n@media (prefers-color-scheme: light) {{\n"
            f"  :root {{{_LIGHT_THEME_VARS}}}\n"
            f"  {_LIGHT_SURFACE_OVERRIDES}\n"
            f"}}\n"
        )

    bg_css = _build_background_css(user, custom_bg_path, theme_mode)
    st.markdown(f"<style>{css}{theme_override}{bg_css}</style>", unsafe_allow_html=True)
