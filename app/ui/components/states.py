"""Bos durum ve yerel gizlilik bildirimi bilesenleri."""

from __future__ import annotations

import html

import streamlit as st


def empty_state_html(
    title: str,
    description: str,
    icon: str = "🔎",
) -> str:
    """Bos durum karti icin escape edilmis HTML dondurur."""
    safe_icon = html.escape(icon, quote=True)
    safe_title = html.escape(title, quote=True)
    safe_desc = html.escape(description, quote=True)
    return (
        '<div class="dhd-empty-state">'
        f'<div class="dhd-empty-state__icon">{safe_icon}</div>'
        f'<h3 class="dhd-empty-state__title">{safe_title}</h3>'
        f'<p class="dhd-empty-state__desc">{safe_desc}</p>'
        "</div>"
    )


def empty_state(
    title: str,
    description: str,
    icon: str = "🔎",
) -> None:
    """Bos durum ekranini Streamlit arayuzune cizer."""
    st.markdown(empty_state_html(title, description, icon), unsafe_allow_html=True)


def privacy_notice_html(*, compact: bool = False) -> str:
    """Yerel gizlilik guvencesi bildirimi icin HTML dondurur."""
    if compact:
        return (
            '<div class="dhd-privacy-compact">'
            "<strong>Kullanıcı Kontrolü</strong><br/>"
            "Uygulama galeriyi veya dosyaları otomatik taramaz. "
            "Yalnızca burada seçip eklediğiniz kayıtlar yerel cihazda işlenir."
            "</div>"
        )
    return (
        '<div class="dhd-privacy-bar">'
        "<strong>Yerel Gizlilik Güvencesi:</strong> Uygulama yalnızca "
        "<code>127.0.0.1</code> üzerinde çalışır; otomatik tarama kapalıdır ve "
        "buluta veri gönderilmez."
        "</div>"
    )


def privacy_notice(*, compact: bool = False) -> None:
    """Yerel gizlilik bildirimini Streamlit arayuzune cizer."""
    st.markdown(privacy_notice_html(compact=compact), unsafe_allow_html=True)
