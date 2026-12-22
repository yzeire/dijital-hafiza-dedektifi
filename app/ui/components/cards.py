"""Sonuc, arsiv karti ve salt-okunur detay gorunumu bilesenleri."""

from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

from app.core.models import MemoryItem, OcrResult
from app.ui.components.badges import (
    ocr_confidence_badge_html,
    similarity_pill_html,
    tag_chips_html,
    type_badge_html,
)


def safe_external_link_html(url: str | None) -> str:
    """Yalnizca http/https baglantilar icin rel=noopener noreferrer HTML linki uretir."""
    if not url:
        return ""
    clean = url.strip()
    parsed = urlparse(clean)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return html.escape(clean, quote=True)
    safe_url = html.escape(clean, quote=True)
    return f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_url}</a>'


def highlight_snippet_html(snippet: str, query: str = "") -> str:
    """Ozet metni once HTML-escape eder, ardindan eslesen terimleri vurgular."""
    safe_text = html.escape(snippet, quote=True)
    if not query.strip() or not safe_text:
        return safe_text

    tokens = [
        re.escape(html.escape(tok, quote=True))
        for tok in re.findall(r"[^\W_]+", query, re.UNICODE)
        if len(tok) >= 2
    ]
    if not tokens:
        return safe_text

    pattern = re.compile(r"(" + "|".join(dict.fromkeys(tokens)) + r")", re.IGNORECASE)
    return pattern.sub(r'<mark class="dhd-mark">\1</mark>', safe_text)


def result_card_html(
    item: MemoryItem,
    *,
    snippet: str = "",
    query: str = "",
    score: float | None = None,
    ocr_confidence: float | None = None,
    ocr_engine: str = "fake",
) -> str:
    """Tek bir MemoryItem icin escape edilmis sonuc karti HTML'i uretir."""
    safe_title = html.escape(item.title, quote=True)
    safe_date = html.escape(item.record_date or "-", quote=True)

    preview_raw = snippet or item.user_note or item.content_text or item.source_url or ""
    highlighted_preview = highlight_snippet_html(preview_raw, query)

    badges = [type_badge_html(item.item_type)]
    if item.item_type == "screenshot" and ocr_confidence is not None:
        badges.append(ocr_confidence_badge_html(ocr_confidence, engine=ocr_engine))
    if score is not None:
        badges.append(similarity_pill_html(score))

    tags_block = tag_chips_html(item.tags)
    preview_block = (
        f'<p class="dhd-result-snippet dhd-line-clamp-2">{highlighted_preview}</p>'
        if highlighted_preview
        else ""
    )
    url_block = (
        f'<p class="dhd-result-date" style="margin: 4px 0 0 0;">'
        f"{safe_external_link_html(item.source_url)}</p>"
        if item.source_url and item.source_url != preview_raw
        else ""
    )
    accent_cls = f"dhd-card--{item.item_type}"

    return (
        f'<div class="dhd-card {accent_cls}" style="margin-bottom: 12px;">'
        '<div class="dhd-result-meta">'
        f'<div style="display:flex; flex-wrap:wrap; gap:6px;">{"".join(badges)}</div>'
        f'<span class="dhd-result-date">{safe_date}</span>'
        "</div>"
        f'<h4 class="dhd-result-title">{safe_title}</h4>'
        f"{preview_block}"
        f"{url_block}"
        f"{tags_block}"
        "</div>"
    )


def result_card(
    item: MemoryItem,
    *,
    snippet: str = "",
    query: str = "",
    score: float | None = None,
    ocr_confidence: float | None = None,
    ocr_engine: str = "fake",
) -> None:
    """Sonuc kartini Streamlit arayuzune cizer."""
    st.markdown(
        result_card_html(
            item,
            snippet=snippet,
            query=query,
            score=score,
            ocr_confidence=ocr_confidence,
            ocr_engine=ocr_engine,
        ),
        unsafe_allow_html=True,
    )


@st.dialog("Kayıt Detayı", width="large")
def show_item_detail_dialog(
    item: MemoryItem,
    *,
    ocr_result: OcrResult | None = None,
    image_path: Path | None = None,
) -> None:
    """Secili kaydin salt-okunur detay gorunumunu acar (duzenle/sil Faz 11'de)."""
    badges = [type_badge_html(item.item_type)]
    if ocr_result is not None:
        badges.append(ocr_confidence_badge_html(ocr_result.confidence, engine=ocr_result.engine))
    safe_date = html.escape(item.record_date or "-", quote=True)
    st.markdown(
        '<div style="display:flex; flex-wrap:wrap; gap:8px; '
        'align-items:center; margin-bottom:8px;">'
        f"{''.join(badges)}"
        f'<span class="dhd-result-date">Tarih: {safe_date}</span>'
        "</div>"
        f'<h3 style="margin-top:0;">{html.escape(item.title, quote=True)}</h3>',
        unsafe_allow_html=True,
    )

    if image_path is not None and image_path.exists():
        st.image(str(image_path), caption="Kayıtlı Ekran Görüntüsü", width="stretch")

    if ocr_result is not None and ocr_result.text:
        st.markdown("**İndekslenmiş OCR Metni**")
        st.markdown(
            f'<div class="dhd-detail-box">{html.escape(ocr_result.text, quote=True)}</div>',
            unsafe_allow_html=True,
        )

    if item.content_text:
        st.markdown("**İçerik / Özet**")
        st.markdown(
            f'<div class="dhd-detail-box">{html.escape(item.content_text, quote=True)}</div>',
            unsafe_allow_html=True,
        )

    if item.user_note:
        st.markdown("**Kişisel İpucu Notu**")
        st.markdown(
            f'<div class="dhd-detail-box">{html.escape(item.user_note, quote=True)}</div>',
            unsafe_allow_html=True,
        )

    if item.source_url:
        st.markdown(
            f"**Web Bağlantısı:** {safe_external_link_html(item.source_url)}",
            unsafe_allow_html=True,
        )

    if item.tags:
        st.markdown(tag_chips_html(item.tags), unsafe_allow_html=True)
