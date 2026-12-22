"""Kisisel Arsiv, Kayit Detayi ve Gizlilik ekrani (Faz 10 iskeleti, mockup: fig6)."""

from __future__ import annotations

import html

import streamlit as st

from app.core.container import get_container
from app.core.models import ItemType, SearchFilters
from app.ui.components import (
    empty_state,
    ocr_confidence_badge_html,
    page_header,
    privacy_notice,
    result_card,
    safe_external_link_html,
    tag_chips_html,
    type_badge_html,
)


def render_archive_page() -> None:
    """Etiket/tur filtreli arsiv listesi ve salt-okunur detay panelini cizer."""
    container = get_container()
    svc = container.items_service

    page_header(
        "Kişisel Arşiv, Kayıt Detayı ve Veri Kontrolü",
        "Yerel hafızanızdaki kayıtları etiketlere göre inceleyin. "
        "Düzenleme ve kalıcı silme Faz 11'de eklenecektir.",
        badge="Yalnızca Yerel",
    )

    privacy_notice(compact=False)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    tag_counts = svc.list_tag_counts()
    tag_options = ["Tümü"] + [f"{name} ({cnt})" for name, cnt in tag_counts]
    tag_lookup = {f"{name} ({cnt})": name for name, cnt in tag_counts}

    f_col1, f_col2 = st.columns([1.4, 1.6])
    with f_col1:
        selected_tag_label = st.selectbox("Etiket Grubu", tag_options, key="arch_tag")
    with f_col2:
        type_choices = st.multiselect(
            "İçerik Türü",
            options=["screenshot", "note", "link"],
            default=["screenshot", "note", "link"],
            format_func=lambda t: {
                "screenshot": "Ekran Görüntüsü",
                "note": "Kısa Not",
                "link": "Web Bağlantısı",
            }[t],
            key="arch_types",
        )

    safe_types: tuple[ItemType, ...] = tuple(
        t for t in type_choices if t in ("screenshot", "note", "link")
    )
    selected_tags = (tag_lookup[selected_tag_label],) if selected_tag_label in tag_lookup else ()
    items = (
        svc.list_items(
            filters=SearchFilters(types=safe_types, tags=selected_tags),
            limit=100,
        )
        if safe_types
        else []
    )

    if not items:
        empty_state(
            "Seçili filtrelerde kayıt bulunamadı",
            "Yeni içerik ekleyebilir veya etiket/tür filtrelerini genişletebilirsin.",
            icon="🗂️",
        )
        pages = st.session_state.get("_nav_pages", {})
        if "add" in pages and st.button("İlk Kaydı Ekle", type="primary"):
            st.switch_page(pages["add"])
        return

    col_list, col_detail = st.columns([1, 1.2], gap="large")

    if "arch_selected_id" not in st.session_state or all(
        it.id != st.session_state["arch_selected_id"] for it in items
    ):
        st.session_state["arch_selected_id"] = items[0].id

    with col_list:
        st.subheader(f"Kayıtlar ({len(items)})")
        for item in items:
            result_card(item)
            if st.button(
                "Detayı Göster",
                key=f"arch_sel_{item.id}",
                use_container_width=True,
            ):
                st.session_state["arch_selected_id"] = item.id

    selected = next(
        (it for it in items if it.id == st.session_state["arch_selected_id"]),
        items[0],
    )
    ocr_res = svc.get_ocr_result(selected.id) if selected.id is not None else None
    image_path = svc.resolve_image_path(selected)

    with col_detail:
        st.subheader("Seçili Kayıt Detayı")
        badges = [type_badge_html(selected.item_type)]
        if ocr_res is not None:
            badges.append(ocr_confidence_badge_html(ocr_res.confidence, engine=ocr_res.engine))
        st.markdown(
            f'<div class="dhd-card">'
            f'<div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:8px;">'
            f"{''.join(badges)}"
            f'<span class="dhd-result-date">'
            f"Tarih: {html.escape(selected.record_date or '-', quote=True)}</span>"
            f"</div>"
            f'<h3 style="margin-top:0;">{html.escape(selected.title, quote=True)}</h3>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if image_path is not None:
            st.image(str(image_path), caption="Kayıtlı Ekran Görüntüsü", width="stretch")

        if ocr_res is not None and ocr_res.text:
            st.markdown("**İndekslenmiş OCR Metni**")
            st.markdown(
                f'<div class="dhd-detail-box">{html.escape(ocr_res.text, quote=True)}</div>',
                unsafe_allow_html=True,
            )

        if selected.content_text:
            st.markdown("**İçerik / Özet**")
            safe_content = html.escape(selected.content_text, quote=True)
            st.markdown(
                f'<div class="dhd-detail-box">{safe_content}</div>',
                unsafe_allow_html=True,
            )

        if selected.user_note:
            st.markdown("**Kişisel İpucu Notu**")
            st.markdown(
                f'<div class="dhd-detail-box">{html.escape(selected.user_note, quote=True)}</div>',
                unsafe_allow_html=True,
            )

        if selected.source_url:
            st.markdown(
                f"**Web Bağlantısı:** {safe_external_link_html(selected.source_url)}",
                unsafe_allow_html=True,
            )

        if selected.tags:
            st.markdown(tag_chips_html(selected.tags), unsafe_allow_html=True)


if st.runtime.exists():
    render_archive_page()
