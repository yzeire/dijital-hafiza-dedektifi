"""Dijital Hafiza Dedektifi — Cok sayfali Streamlit uygulama kabugu (Faz 05)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import APP_TITLE  # noqa: E402
from app.core.container import get_container  # noqa: E402
from app.ui.components import privacy_notice  # noqa: E402
from app.ui.theme import inject_styles  # noqa: E402

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=":material/manage_search:",
    layout="wide",
)

inject_styles()
container = get_container()

search_page = st.Page(
    "pages/search_page.py",
    title="Ara",
    icon=":material/search:",
)
add_page = st.Page(
    "pages/add_page.py",
    title="İçerik Ekle",
    icon=":material/add_circle:",
    default=True,
)
archive_page = st.Page(
    "pages/archive_page.py",
    title="Arşiv & Gizlilik",
    icon=":material/inventory_2:",
)

nav_sections: dict[str, list[st.Page]] = {
    "GEZİNME": [search_page, add_page, archive_page],
}
if os.getenv("DHD_SHOW_GALLERY", "1") != "0":
    gallery_page = st.Page(
        "pages/_galeri.py",
        title="Bileşen Galerisi",
        icon=":material/palette:",
    )
    nav_sections["GELİŞTİRME"] = [gallery_page]

st.session_state["_nav_pages"] = {
    "search": search_page,
    "add": add_page,
    "archive": archive_page,
}

with st.sidebar:
    st.markdown(
        f"""
        <div class="dhd-sidebar-brand">
            <div class="dhd-sidebar-brand__title">🔎 {APP_TITLE}</div>
            <span class="dhd-badge dhd-badge--secondary">Yalnızca Yerel</span>
            <span class="dhd-badge dhd-badge--muted">127.0.0.1</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

pg = st.navigation(nav_sections)

with st.sidebar:
    privacy_notice(compact=True)
    total_count = container.items_service.count_items()
    st.caption(f"SQLite 3 • {total_count} kayıt • Mod: {container.mode}")

pg.run()
