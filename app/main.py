"""Dijital Hafiza Dedektifi — Streamlit giris noktasi (Faz 02 tema iskeleti)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import APP_TITLE  # noqa: E402
from app.db.migrate import run_migrations  # noqa: E402
from app.ui.theme import inject_styles  # noqa: E402


@st.cache_resource
def _init_database() -> int:
    """Uygulama acilisinda veritabani migrasyonlarini tek sefer calistirir."""
    return run_migrations()


_init_database()

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=":material/search:",
    layout="wide",
)

inject_styles()

st.title(f":material/manage_search: {APP_TITLE}")
st.caption(
    "Ekran görüntülerini, kısa notları ve web bağlantılarını %100 yerel olarak "
    "günlük konuşma diliyle arayın."
)

st.markdown(
    """
    <div class="dhd-card" style="margin-bottom: 16px;">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
            <span class="dhd-badge dhd-badge--secondary">Faz 02 · Tasarım Sistemi Hazır</span>
            <span class="dhd-badge dhd-badge--primary">Çevrimdışı • Yerel</span>
        </div>
        <p style="margin: 0; color: var(--color-text);">
            Tasarım token'ları, katman sözleşmeleri ve sahte servisler yüklendi.
            Veritabanı, OCR ve anlamsal arama modülleri sonraki fazlarda eklenecektir.
        </p>
    </div>
    <div class="dhd-privacy-bar">
        <strong>Yerel Gizlilik Güvencesi:</strong> Uygulama yalnızca
        <code>127.0.0.1</code> üzerinde çalışır; otomatik tarama kapalıdır ve
        buluta veri gönderilmez.
    </div>
    """,
    unsafe_allow_html=True,
)
