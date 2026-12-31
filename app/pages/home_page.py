"""Dijital Hafiza Dedektifi — Noir Dedektif Ana Sayfasi."""

from __future__ import annotations

import html
from datetime import date

import streamlit as st

from app.core.container import get_container
from app.core.models import MemoryItem, SearchFilters

HOME_EXAMPLE_QUERIES: tuple[str, ...] = (
    "uygun fiyatlı kafe",
    "vize çalışma notu",
    "sqlite arama",
    "proje fikri",
)

_TR_MONTHS: tuple[str, ...] = (
    "Oca",
    "Şub",
    "Mar",
    "Nis",
    "May",
    "Haz",
    "Tem",
    "Ağu",
    "Eyl",
    "Eki",
    "Kas",
    "Ara",
)


def _format_tr_date(iso_date: str) -> str:
    if not iso_date:
        return "-"
    try:
        dt = date.fromisoformat(iso_date[:10])
        return f"{dt.day} {_TR_MONTHS[dt.month - 1]} {dt.year}"
    except ValueError:
        return iso_date


def _type_icon_symbol(item_type: str) -> str:
    if item_type == "screenshot":
        return "🖼️"
    if item_type == "link":
        return "🔗"
    if item_type == "drawing":
        return "🎨"
    return "📝"


def _render_hero() -> None:
    st.markdown(
        """
        <div class="dhd-hero">
            <h1 class="dhd-hero__title">
                Dijital Hafıza
                <span class="dhd-hero__accent">
                    Dedektifi
                    <svg class="dhd-hero__accent-ring" viewBox="0 0 260 76" fill="none"
                         aria-hidden="true">
                        <ellipse cx="130" cy="39" rx="122" ry="30"
                                 stroke="#B84B55" stroke-width="1.6"
                                 stroke-opacity="0.72"
                                 transform="rotate(-3 130 39)"/>
                        <ellipse cx="132" cy="41" rx="116" ry="26"
                                 stroke="#D2767D" stroke-width="0.9"
                                 stroke-opacity="0.45"
                                 transform="rotate(2 132 41)"/>
                    </svg>
                </span>
            </h1>
            <p class="dhd-hero__subtitle">
                Notlarının izini sür, kaybolan bilgileri yeniden bul.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_notebook_html(items: list[MemoryItem]) -> str:
    if not items:
        rows_html = (
            '<div class="dhd-notebook__row">'
            '<span class="dhd-notebook__item-title">'
            "Henüz kayıt eklenmedi — ilk ipucunu ekleyerek başla."
            "</span>"
            "</div>"
        )
    else:
        parts: list[str] = []
        for item in items:
            safe_title = html.escape(item.title, quote=True)
            safe_date = html.escape(_format_tr_date(item.record_date), quote=True)
            icon = _type_icon_symbol(item.item_type)
            parts.append(
                '<div class="dhd-notebook__row">'
                f'<span class="dhd-notebook__item-title">{icon} &nbsp;{safe_title}</span>'
                f'<span class="dhd-notebook__item-meta">{safe_date} &nbsp;↗</span>'
                "</div>"
            )
        rows_html = "".join(parts)

    return (
        '<div class="dhd-notebook">'
        '<div class="dhd-notebook__header">'
        '<h3 class="dhd-notebook__title">📌 Son Eklenenler</h3>'
        '<span class="dhd-notebook__sub">Yerel Defter</span>'
        "</div>"
        f"{rows_html}"
        "</div>"
    )


def _render_stats_html(counts: dict[str, int]) -> str:
    c_ss = counts.get("screenshot", 0)
    c_note = counts.get("note", 0)
    c_link = counts.get("link", 0)
    c_draw = counts.get("drawing", 0)
    total = c_ss + c_note + c_link + c_draw

    circumference = 2 * 3.14159 * 44
    fill_ratio = min(1.0, total / max(1, total)) if total > 0 else 0.12
    dash_filled = round(circumference * (0.72 * fill_ratio + 0.15), 1)
    dash_rest = round(circumference - dash_filled, 1)

    return (
        '<div class="dhd-stats-card">'
        '<h3 class="dhd-stats-card__title">📊 Kayıt İstatistikleri</h3>'
        '<div class="dhd-stats-body">'
        '<svg width="118" height="118" viewBox="0 0 118 118" aria-label="Toplam kayıt halkası">'
        '<circle cx="59" cy="59" r="44" fill="none" '
        'stroke="rgba(255,255,255,0.08)" stroke-width="11"/>'
        f'<circle cx="59" cy="59" r="44" fill="none" stroke="#9B3D47" '
        f'stroke-width="11" stroke-linecap="round" '
        f'stroke-dasharray="{dash_filled} {dash_rest}" '
        'transform="rotate(-90 59 59)"/>'
        f'<text x="59" y="56" text-anchor="middle" fill="#F6EFE8" '
        'font-size="24" font-weight="700" font-family="Georgia, serif">'
        f"{total}</text>"
        '<text x="59" y="75" text-anchor="middle" fill="#B6A39B" '
        'font-size="11">Toplam Kayıt</text>'
        "</svg>"
        '<div class="dhd-stats-list">'
        '<div class="dhd-stats-row">'
        "<span>🖼️ Ekran Görüntüsü</span>"
        f'<span class="dhd-stats-num">{c_ss}</span>'
        "</div>"
        '<div class="dhd-stats-row">'
        "<span>📝 Kısa Not</span>"
        f'<span class="dhd-stats-num">{c_note}</span>'
        "</div>"
        '<div class="dhd-stats-row">'
        "<span>🔗 Web Bağlantısı</span>"
        f'<span class="dhd-stats-num">{c_link}</span>'
        "</div>"
        '<div class="dhd-stats-row">'
        "<span>🎨 Çizim</span>"
        f'<span class="dhd-stats-num">{c_draw}</span>'
        "</div>"
        "</div>"
        "</div>"
        "</div>"
    )


def render_home_page() -> None:
    """Noir Dedektif ana kontrol panelini cizer."""
    container = get_container()
    svc = container.items_service
    pages = st.session_state.get("_nav_pages", {})

    _render_hero()

    # Ortalanmis hap (pill) arama cubugu
    _, col_center, _ = st.columns([0.8, 4.4, 0.8])
    with col_center:
        with st.form("home_search_form", border=False):
            c_in, c_go = st.columns([4.4, 1.1])
            with c_in:
                home_q = st.text_input(
                    "Arama ipucu",
                    placeholder="🔍 Hatırladığın bir ipucunu yaz...",
                    label_visibility="collapsed",
                    key="home_query_input",
                )
            with c_go:
                go = st.form_submit_button("Ara →", type="primary", width="stretch")

        if go and home_q.strip():
            st.session_state["search_query_active"] = home_q.strip()
            st.session_state["search_page_num"] = 1
            if "search" in pages:
                st.switch_page(pages["search"])

        chip_cols = st.columns(len(HOME_EXAMPLE_QUERIES))
        for idx, ex in enumerate(HOME_EXAMPLE_QUERIES):
            with chip_cols[idx]:
                if st.button(ex, key=f"home_chip_{idx}", width="stretch"):
                    st.session_state["search_query_active"] = ex
                    st.session_state["search_page_num"] = 1
                    if "search" in pages:
                        st.switch_page(pages["search"])

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # 3 ozellik aksiyon karti
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            """
            <div class="dhd-action-card">
                <div class="dhd-action-card__row">
                    <div class="dhd-action-card__icon">🔍</div>
                    <div>
                        <p class="dhd-action-card__title">Akıllı Arama</p>
                        <p class="dhd-action-card__desc">
                            Doğal dil ile notlarında anlamsal eşleşmeler bul.
                        </p>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Aramaya Git →", key="home_go_search", width="stretch"):
            if "search" in pages:
                st.switch_page(pages["search"])

    with c2:
        st.markdown(
            """
            <div class="dhd-action-card">
                <div class="dhd-action-card__row">
                    <div class="dhd-action-card__icon">＋</div>
                    <div>
                        <p class="dhd-action-card__title">İçerik Ekle</p>
                        <p class="dhd-action-card__desc">
                            Ekran görüntüsü, kısa not veya web bağlantısı kaydet.
                        </p>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Yeni Kayıt Ekle →", key="home_go_add", width="stretch"):
            if "add" in pages:
                st.switch_page(pages["add"])

    with c3:
        st.markdown(
            """
            <div class="dhd-action-card">
                <div class="dhd-action-card__row">
                    <div class="dhd-action-card__icon">🗂️</div>
                    <div>
                        <p class="dhd-action-card__title">Arşivini Gör</p>
                        <p class="dhd-action-card__desc">
                            Tüm kayıtlarına, dışa aktarma ve gizlilik ayarlarına ulaş.
                        </p>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Arşivi Aç →", key="home_go_archive", width="stretch"):
            if "archive" in pages:
                st.switch_page(pages["archive"])

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # Alt panel: Sol = Parsomen Defter (Son Eklenenler), Sag = Kayit Istatistikleri
    current_user = st.session_state.get("current_user")
    user_id = current_user.id if current_user is not None else None
    counts = svc.count_by_type(user_id=user_id)
    total_items = sum(counts.values())
    recent_items = svc.list_items(
        filters=SearchFilters(user_id=user_id) if user_id is not None else None,
        limit=4,
    )

    col_nb, col_st = st.columns([1.45, 1.0], gap="large")
    with col_nb:
        st.markdown(_render_notebook_html(recent_items), unsafe_allow_html=True)
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        if total_items == 0:
            if st.button("Örnek Veri Yükle (Demo)", type="primary", key="home_load_demo"):
                with st.spinner("Örnek kayıtlar yerel hafızaya ekleniyor..."):
                    svc.add_note(
                        "Selin'in önerdiği Moda kafesi",
                        "Moda Kahve Atölyesi • Öğrencilere filtre kahve 65 TL, "
                        "uygun fiyatlı ve sakin çalışma masaları var.",
                        user_note="Arkadaş önerisi, vize haftası gidilebilir.",
                        tags=["kafe", "öneri"],
                        user_id=user_id,
                    )
                    svc.add_note(
                        "Vize çalışma notu — Lineer Cebir",
                        "Simetrik matrislerin özvektörleri birbirine diktir.",
                        tags=["ders", "not"],
                        user_id=user_id,
                    )
                    svc.add_link(
                        "SQLite FTS5 resmi dokümantasyonu",
                        "https://www.sqlite.org/fts5.html",
                        content_text="Tam metin arama ve BM25 sıralama referansı.",
                        tags=["sqlite", "arama"],
                        user_id=user_id,
                    )
                st.rerun()
        else:
            if st.button("Tümünü Gör →", key="home_view_all"):
                if "archive" in pages:
                    st.switch_page(pages["archive"])

    with col_st:
        st.markdown(_render_stats_html(counts), unsafe_allow_html=True)


if st.runtime.exists():
    render_home_page()
