"""Dijital Hafiza Dedektifi — Streamlit giris noktasi (Faz 01 iskeleti)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import APP_TITLE  # noqa: E402

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=":material/search:",
    layout="wide",
)

st.title(f":material/manage_search: {APP_TITLE}")
st.caption(
    "Ekran görüntülerini, kısa notları ve web bağlantılarını %100 yerel olarak "
    "günlük konuşma diliyle arayın."
)

with st.container(border=True):
    st.badge("Faz 01 · Geliştirme İskeleti", icon=":material/check_circle:", color="green")
    st.write(
        "Uygulama yalnızca yerel makinede (`127.0.0.1`) çalışır. "
        "Veritabanı, OCR ve anlamsal arama modülleri sonraki fazlarda eklenecektir."
    )
