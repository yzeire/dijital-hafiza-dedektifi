"""Sonuc ve arsiv karti bileseni."""

from __future__ import annotations

import html

import streamlit as st

from app.core.models import MemoryItem
from app.ui.components.badges import (
    ocr_confidence_badge_html,
    tag_chips_html,
    type_badge_html,
)


def result_card_html(
    item: MemoryItem,
    *,
    snippet: str = "",
    score: float | None = None,
    ocr_confidence: float | None = None,
    ocr_engine: str = "fake",
) -> str:
    """Tek bir MemoryItem icin escape edilmis statik sonuc karti HTML'i uretir."""
    safe_title = html.escape(item.title, quote=True)
    safe_date = html.escape(item.record_date or "-", quote=True)

    preview_raw = snippet or item.user_note or item.content_text or item.source_url or ""
    safe_preview = html.escape(preview_raw, quote=True)

    badges = [type_badge_html(item.item_type)]
    if item.item_type == "screenshot" and ocr_confidence is not None:
        badges.append(ocr_confidence_badge_html(ocr_confidence, engine=ocr_engine))
    if score is not None:
        pct = max(0, min(100, round(score * 100)))
        badges.append(f'<span class="dhd-badge dhd-badge--muted">Eşleşme %{pct}</span>')

    tags_block = tag_chips_html(item.tags)
    preview_block = (
        f'<p class="dhd-result-snippet dhd-line-clamp-2">{safe_preview}</p>' if safe_preview else ""
    )
    url_block = (
        f'<p class="dhd-result-date" style="margin: 4px 0 0 0;">'
        f"{html.escape(item.source_url, quote=True)}</p>"
        if item.source_url and item.source_url != preview_raw
        else ""
    )

    return (
        '<div class="dhd-card" style="margin-bottom: 12px;">'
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
    score: float | None = None,
    ocr_confidence: float | None = None,
    ocr_engine: str = "fake",
) -> None:
    """Statik sonuc kartini Streamlit arayuzune cizer."""
    st.markdown(
        result_card_html(
            item,
            snippet=snippet,
            score=score,
            ocr_confidence=ocr_confidence,
            ocr_engine=ocr_engine,
        ),
        unsafe_allow_html=True,
    )
