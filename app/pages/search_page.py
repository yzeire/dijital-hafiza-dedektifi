"""Anlamsal Arama sayfasi (Faz 05 kabuk; tam arama Faz 09-10'da eklenecek)."""

from __future__ import annotations

import streamlit as st

from app.core.container import get_container
from app.ui.components import empty_state, page_header, result_card

container = get_container()

page_header(
    "Anlamsal Arama",
    "Ekran görüntülerini, kısa notları ve web bağlantılarını günlük konuşma diliyle arayın.",
    badge="Faz 05 Kabuk",
)

st.text_input(
    "Ne arıyorsun?",
    placeholder="Örn: geçen hafta arkadaşımın önerdiği uygun fiyatlı kafe...",
    disabled=True,
    help="Doğal dilde hibrit arama motoru Faz 09–10'da aktifleşecektir.",
)

total = container.items_service.count_items()
if total == 0:
    empty_state(
        "Henüz kayıt yok — ilk ekran görüntünü ekle",
        "Yerel hafızanda henüz hiç kayıt bulunmuyor. Hemen ilk ekran görüntünü, "
        "kısa notunu veya web bağlantını ekleyebilirsin.",
    )
    pages = st.session_state.get("_nav_pages", {})
    if "add" in pages and st.button("İçerik Ekle", type="primary"):
        st.switch_page(pages["add"])
else:
    st.info(
        f"Yerel hafızada şu anda **{total}** kayıt bulunuyor. "
        "Tam anlamsal arama Faz 09–10 ile açılacaktır; son eklenen kayıtlar aşağıdadır."
    )
    for item in container.items_service.list_items(limit=5):
        result_card(item)
