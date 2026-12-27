"""Dijital Hafiza Dedektifi — Cok sayfali Noir Dedektif Streamlit kabugu."""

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
from app.core.exceptions import ModelNotReadyError  # noqa: E402
from app.services.embedding import (  # noqa: E402
    MODEL_DOWNLOAD_INFO_TR,
    ModelStatus,
    SentenceTransformerEmbedder,
)
from app.ui.components import privacy_notice  # noqa: E402
from app.ui.theme import inject_styles  # noqa: E402

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=":material/manage_search:",
    layout="wide",
)

inject_styles()
container = get_container()

home_page = st.Page(
    "pages/home_page.py",
    title="Ana Sayfa",
    icon=":material/home:",
    default=True,
)
search_page = st.Page(
    "pages/search_page.py",
    title="Ara",
    icon=":material/search:",
)
add_page = st.Page(
    "pages/add_page.py",
    title="İçerik Ekle",
    icon=":material/add_box:",
)
archive_page = st.Page(
    "pages/archive_page.py",
    title="Arşiv & Gizlilik",
    icon=":material/folder:",
)

nav_sections: dict[str, list[st.Page]] = {
    "GEZİNME": [home_page, search_page, add_page, archive_page],
}
if os.getenv("DHD_SHOW_GALLERY", "1") != "0":
    gallery_page = st.Page(
        "pages/_galeri.py",
        title="Bileşen Galerisi",
        icon=":material/grid_view:",
    )
    nav_sections["GELİŞTİRME"] = [gallery_page]

st.session_state["_nav_pages"] = {
    "home": home_page,
    "search": search_page,
    "add": add_page,
    "archive": archive_page,
}

with st.sidebar:
    st.markdown(
        """
        <div class="dhd-sidebar-brand">
            <svg width="36" height="24" viewBox="0 0 64 40" fill="none" aria-hidden="true">
                <path d="M4 10 C18 2, 27 14, 32 16 C37 14, 46 2, 60 10
                         C58 26, 46 36, 36 30 C33 28, 31 28, 28 30
                         C18 36, 6 26, 4 10 Z"
                      fill="#C98A86" fill-opacity="0.22"
                      stroke="#DFC4BA" stroke-width="2.4"/>
                <ellipse cx="20" cy="19" rx="7" ry="4" fill="#140D0E"/>
                <ellipse cx="44" cy="19" rx="7" ry="4" fill="#140D0E"/>
            </svg>
            <div class="dhd-sidebar-brand__title">Dijital Hafıza<br/>Dedektifi</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

pg = st.navigation(nav_sections)

with st.sidebar:
    model_status = container.get_model_status()
    total_count = container.items_service.count_items()
    dot_cls = "dhd-dot-green" if model_status == ModelStatus.READY else "dhd-dot-amber"
    status_label = "Hazır" if model_status == ModelStatus.READY else "Yedek (TF-IDF)"

    st.markdown(
        f"""
        <div class="dhd-sidebar-status">
            <div class="dhd-sidebar-status__line">
                <span class="{dot_cls}"></span>
                <strong>Model: {status_label}</strong>
            </div>
            <div class="dhd-sidebar-status__line">🗄️ SQLite • {total_count} kayıt</div>
            <div class="dhd-sidebar-status__line">🖥️ 127.0.0.1 (Yalnızca Yerel)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if isinstance(container.embedder, SentenceTransformerEmbedder) and model_status in (
        ModelStatus.NOT_DOWNLOADED,
        ModelStatus.FAILED,
    ):
        st.info(MODEL_DOWNLOAD_INFO_TR, title="Anlamsal arama modeli")
        if st.button("Modeli Hazırla", width="stretch", key="btn_prepare_embedding_model"):
            with st.status("Yerel model indiriliyor ve doğrulanıyor...", expanded=True) as status:
                try:
                    container.embedder.load(allow_download=True)
                    status.update(
                        label="Model hazır! Bundan sonra tamamen çevrimdışı çalışır.",
                        state="complete",
                    )
                    st.rerun()
                except ModelNotReadyError as exc:
                    status.update(label=exc.user_message, state="error")

    privacy_notice(compact=True)

pg.run()
