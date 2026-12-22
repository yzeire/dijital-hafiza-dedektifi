"""Sayfa basligi bileseni."""

from __future__ import annotations

import html

import streamlit as st


def page_header_html(
    title: str,
    subtitle: str = "",
    badge: str | None = None,
) -> str:
    """Sayfa basligi icin escape edilmis HTML uretir."""
    safe_title = html.escape(title, quote=True)
    sub_html = (
        f'<p class="dhd-page-header__subtitle">{html.escape(subtitle, quote=True)}</p>'
        if subtitle
        else ""
    )
    badge_html = (
        f'<span class="dhd-badge dhd-badge--secondary">{html.escape(badge, quote=True)}</span>'
        if badge
        else ""
    )
    return (
        '<div class="dhd-page-header">'
        f'<div><h1 class="dhd-page-header__title">{safe_title}</h1>{sub_html}</div>'
        f"{badge_html}"
        "</div>"
    )


def page_header(
    title: str,
    subtitle: str = "",
    badge: str | None = None,
) -> None:
    """Sayfa basligini Streamlit arayuzune cizer."""
    st.markdown(page_header_html(title, subtitle, badge), unsafe_allow_html=True)
