"""Gelistirme asamasinda tum arayuz bilesenlerini ve durumlarini gosteren galeri."""

from __future__ import annotations

import streamlit as st

from app.core.models import MemoryItem
from app.ui.components import (
    empty_state,
    ocr_confidence_badge_html,
    page_header,
    privacy_notice,
    result_card,
    tag_chips_html,
    type_badge_html,
)

page_header(
    "Bileşen Galerisi (Geliştirme)",
    "Tasarım sistemindeki tüm bileşenler ve durumlar yan yana.",
    badge="Yalnızca Geliştirme",
)

st.subheader("1. Tür Rozetleri ve Etiketler")
col1, col2 = st.columns(2)
with col1:
    st.markdown(
        type_badge_html("screenshot")
        + " "
        + type_badge_html("note")
        + " "
        + type_badge_html("link"),
        unsafe_allow_html=True,
    )
    st.markdown(
        tag_chips_html(["kafe", "öneri", "vize", "yerel"]),
        unsafe_allow_html=True,
    )
with col2:
    st.markdown(
        ocr_confidence_badge_html(0.94, engine="easyocr")
        + " "
        + ocr_confidence_badge_html(0.62, engine="tesseract")
        + " "
        + ocr_confidence_badge_html(0.35, engine="fake")
        + " "
        + ocr_confidence_badge_html(None, engine="fake"),
        unsafe_allow_html=True,
    )

st.subheader("2. Gizlilik Bildirimleri")
c_norm, c_comp = st.columns([2, 1])
with c_norm:
    privacy_notice(compact=False)
with c_comp:
    privacy_notice(compact=True)

st.subheader("3. Boş Durum")
empty_state(
    "Henüz kayıt yok",
    "İlk ekran görüntünü, kısa notunu veya web bağlantını ekleyerek başla.",
)

st.subheader("4. Sonuç Kartları (Statik)")
sample_items = [
    MemoryItem(
        id=1,
        item_type="screenshot",
        title="Selin'in önerdiği Moda kafesi",
        user_note="Arkadaş önerisi, uygun fiyatlı çalışma yeri.",
        record_date="2026-11-14",
        tags=("kafe", "öneri"),
    ),
    MemoryItem(
        id=2,
        item_type="note",
        title="Lineer Cebir özdeğer hatırlatması",
        content_text="Simetrik matrislerin özvektörleri birbirine diktir.",
        record_date="2026-12-01",
        tags=("ders", "matematik"),
    ),
    MemoryItem(
        id=3,
        item_type="link",
        title="SQLite FTS5 resmi dokümantasyonu",
        source_url="https://www.sqlite.org/fts5.html",
        user_note="Türkçe tokenizer ve BM25 sıralama referansı.",
        record_date="2026-12-10",
        tags=("sqlite", "arama"),
    ),
]

c_s, c_n, c_l = st.columns(3)
with c_s:
    result_card(sample_items[0], score=0.91, ocr_confidence=0.94, ocr_engine="easyocr")
with c_n:
    result_card(sample_items[1], score=0.78)
with c_l:
    result_card(sample_items[2], score=0.65)
