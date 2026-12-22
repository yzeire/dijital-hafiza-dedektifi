"""Arsiv ve Gizlilik sayfasi (Faz 05 kabuk; duzenleme/disa aktarma/silme Faz 11'de)."""

from __future__ import annotations

import streamlit as st

from app.core.container import get_container
from app.ui.components import empty_state, page_header, privacy_notice, result_card

container = get_container()

page_header(
    "Arşiv & Gizlilik",
    "Yerel hafızanızdaki tüm kayıtları görüntüleyin ve gizlilik durumunu inceleyin.",
    badge="Yalnızca Yerel",
)

privacy_notice(compact=False)
st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

items = container.items_service.list_items(limit=50)
if not items:
    empty_state(
        "Arşivde henüz kayıt yok",
        "Eklediğin ekran görüntüleri, notlar ve bağlantılar burada listelenir.",
        icon="🗂️",
    )
    pages = st.session_state.get("_nav_pages", {})
    if "add" in pages and st.button("İlk Kaydı Ekle", type="primary"):
        st.switch_page(pages["add"])
else:
    st.caption(f"Toplam **{len(items)}** kayıt gösteriliyor (en yeni üstte).")
    for item in items:
        result_card(item)
