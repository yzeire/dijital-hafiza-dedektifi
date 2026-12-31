"""Hatirladigin Ipucuyla Ara — Ana arama ekrani, filtreler ve detay gorunumu (Faz 10)."""

from __future__ import annotations

import time
from datetime import date, timedelta

import streamlit as st

from app.core.container import get_container
from app.core.models import ItemType, SearchFilters, SearchHit
from app.services.search import HybridSearchEngine
from app.ui.components import (
    empty_state,
    page_header,
    result_card,
    show_item_detail_dialog,
)

PAGE_SIZE: int = 10
EXAMPLE_QUERIES: tuple[str, ...] = (
    "uygun fiyatlı kafe",
    "vize çalışma notu",
    "sqlite arama",
)
DATE_RANGE_OPTIONS: tuple[str, ...] = (
    "Tüm Zamanlar",
    "Son 7 Gün",
    "Son 30 Gün",
    "Son 60 Gün",
    "Özel Aralık",
)
ALLOWED_ITEM_TYPES: tuple[ItemType, ...] = ("screenshot", "note", "link", "drawing")


def resolve_date_range(
    preset: str,
    *,
    today: date | None = None,
    custom_from: date | None = None,
    custom_to: date | None = None,
) -> tuple[str | None, str | None]:
    """Secilen tarih araligi seceneginden ISO-8601 baslangic/bitis tarihlerini uretir."""
    ref = today or date.today()
    if preset == "Son 7 Gün":
        return (ref - timedelta(days=7)).isoformat(), ref.isoformat()
    if preset == "Son 30 Gün":
        return (ref - timedelta(days=30)).isoformat(), ref.isoformat()
    if preset == "Son 60 Gün":
        return (ref - timedelta(days=60)).isoformat(), ref.isoformat()
    if preset == "Özel Aralık":
        d_from = custom_from.isoformat() if custom_from else None
        d_to = custom_to.isoformat() if custom_to else None
        return d_from, d_to
    return None, None


def build_search_filters(
    *,
    selected_types: list[ItemType],
    date_preset: str,
    selected_tags: list[str],
    custom_from: date | None = None,
    custom_to: date | None = None,
    user_id: int | None = None,
) -> SearchFilters:
    """Izin listesi dogrulamali SearchFilters nesnesi olusturur."""
    safe_types = tuple(t for t in selected_types if t in ALLOWED_ITEM_TYPES)
    date_from, date_to = resolve_date_range(
        date_preset,
        custom_from=custom_from,
        custom_to=custom_to,
    )
    safe_tags = tuple(t.strip() for t in selected_tags if t.strip())
    return SearchFilters(
        date_from=date_from,
        date_to=date_to,
        types=safe_types,
        tags=safe_tags,
        user_id=user_id,
    )


def paginate_hits(
    hits: list[SearchHit],
    page: int,
    page_size: int = PAGE_SIZE,
) -> tuple[list[SearchHit], int, int]:
    """Sonuc listesini sayfalar ve (dilim, gecerli_sayfa, toplam_sayfa) dondurur."""
    if not hits:
        return [], 1, 1
    total_pages = max(1, (len(hits) + page_size - 1) // page_size)
    current = max(1, min(page, total_pages))
    start = (current - 1) * page_size
    return hits[start : start + page_size], current, total_pages


def _format_filter_summary(filters: SearchFilters, mode_label: str) -> str:
    parts: list[str] = []
    if filters.types and len(filters.types) < 3:
        labels = {"screenshot": "Ekran Görüntüsü", "note": "Kısa Not", "link": "Web Bağlantısı"}
        parts.append(", ".join(labels[t] for t in filters.types))
    else:
        parts.append("Tüm Türler")
    if filters.date_from or filters.date_to:
        parts.append(f"{filters.date_from or '...'} → {filters.date_to or '...'}")
    if filters.tags:
        parts.append("Etiket: " + " ".join(filters.tags))
    parts.append(f"Mod: {mode_label}")
    return " • ".join(parts)


def _render_sidebar_filters(
    type_counts: dict[str, int],
    *,
    user_id: int | None = None,
) -> tuple[SearchFilters, str]:
    container = get_container()
    svc = container.items_service

    with st.sidebar:
        st.divider()
        st.markdown("**FİLTRELEME**")

        c_ss = type_counts.get("screenshot", 0)
        c_note = type_counts.get("note", 0)
        c_link = type_counts.get("link", 0)
        c_draw = type_counts.get("drawing", 0)

        st.caption("İçerik Türü")
        f_ss = st.checkbox(f"Ekran Görüntüsü ({c_ss})", value=True, key="flt_ss")
        f_note = st.checkbox(f"Kısa Not ({c_note})", value=True, key="flt_note")
        f_link = st.checkbox(f"Web Bağlantısı ({c_link})", value=True, key="flt_link")
        f_draw = st.checkbox(f"Çizim ({c_draw})", value=True, key="flt_draw")

        selected_types: list[ItemType] = []
        if f_ss:
            selected_types.append("screenshot")
        if f_note:
            selected_types.append("note")
        if f_link:
            selected_types.append("link")
        if f_draw:
            selected_types.append("drawing")

        date_preset = st.selectbox("Tarih Aralığı", DATE_RANGE_OPTIONS, key="flt_date_preset")
        custom_from: date | None = None
        custom_to: date | None = None
        if date_preset == "Özel Aralık":
            c1, c2 = st.columns(2)
            with c1:
                custom_from = st.date_input("Başlangıç", value=date.today() - timedelta(days=30))
            with c2:
                custom_to = st.date_input("Bitiş", value=date.today())

        available_tags = [name for name, _ in svc.list_tag_counts(user_id=user_id)]
        selected_tags = st.multiselect(
            "Etiketler",
            options=available_tags,
            placeholder="Etiket seç...",
            key="flt_tags",
        )

        search_mode = st.radio(
            "Arama Modu",
            ["Anlamsal (Hibrit)", "Hızlı (Kelime)"],
            key="flt_mode",
        )

        if st.button("Filtreleri temizle", width="stretch", key="btn_clear_filters"):
            for k in ("flt_ss", "flt_note", "flt_link", "flt_draw"):
                st.session_state[k] = True
            st.session_state["flt_date_preset"] = "Tüm Zamanlar"
            st.session_state["flt_tags"] = []
            st.session_state["search_page_num"] = 1
            st.rerun()

    filters = build_search_filters(
        selected_types=selected_types,
        date_preset=date_preset,
        selected_tags=selected_tags,
        custom_from=custom_from,
        custom_to=custom_to,
        user_id=user_id,
    )
    return filters, search_mode


@st.fragment
def _render_paginated_hits(
    hits: list[SearchHit],
    *,
    active_query: str,
) -> None:
    """Sonuc listesini ve sayfalama dugmelerini tum sayfayi yeniden calistirmadan cizer."""
    svc = get_container().items_service
    page_hits, current_page, total_pages = paginate_hits(
        hits,
        st.session_state.get("search_page_num", 1),
        PAGE_SIZE,
    )
    page_ids = [hit.item.id for hit in page_hits if hit.item.id is not None]
    ocr_map = svc.get_ocr_results_for_items(page_ids) if page_ids else {}

    for hit in page_hits:
        item = hit.item
        thumb_path = svc.resolve_thumb_path(item)
        ocr_res = ocr_map.get(item.id) if item.id is not None else None

        if thumb_path is not None:
            col_thumb, col_card = st.columns([0.22, 0.78], gap="medium")
            with col_thumb:
                st.image(str(thumb_path), width="stretch")
            with col_card:
                result_card(
                    item,
                    snippet=hit.snippet,
                    query=active_query,
                    score=hit.score,
                    ocr_confidence=ocr_res.confidence if ocr_res else None,
                    ocr_engine=ocr_res.engine if ocr_res else "fake",
                )
        else:
            result_card(
                item,
                snippet=hit.snippet,
                query=active_query,
                score=hit.score,
            )

        if st.button("Kaydı Aç →", key=f"open_hit_{item.id}"):
            img_path = svc.resolve_image_path(item)
            show_item_detail_dialog(item, ocr_result=ocr_res, image_path=img_path)

    if total_pages > 1:
        c_prev, c_info, c_next = st.columns([1, 2, 1])
        with c_prev:
            if st.button("← Önceki", disabled=current_page <= 1, key="btn_search_prev"):
                st.session_state["search_page_num"] = current_page - 1
                st.rerun(scope="fragment")
        with c_info:
            st.markdown(
                f"<div style='text-align:center; padding-top:6px;'>"
                f"Sayfa {current_page} / {total_pages}</div>",
                unsafe_allow_html=True,
            )
        with c_next:
            if st.button("Sonraki →", disabled=current_page >= total_pages, key="btn_search_next"):
                st.session_state["search_page_num"] = current_page + 1
                st.rerun(scope="fragment")


def render_search_page() -> None:
    """Ana arama ekranini cizer."""
    container = get_container()
    svc = container.items_service
    current_user = st.session_state.get("current_user")
    user_id = current_user.id if current_user is not None else None
    type_counts = svc.count_by_type(user_id=user_id)
    total_items = sum(type_counts.values())
    filters, search_mode = _render_sidebar_filters(type_counts, user_id=user_id)

    page_header(
        "Hatırladığın İpucuyla Ara",
        "Dosya adını bilmene gerek yok — ne aradığını günlük cümleyle tarif et.",
        badge="MVP",
    )

    if "search_query_active" not in st.session_state:
        st.session_state["search_query_active"] = ""
    if "search_page_num" not in st.session_state:
        st.session_state["search_page_num"] = 1

    with st.form("search_form"):
        col_q, col_btn = st.columns([5, 1])
        with col_q:
            query_input = st.text_input(
                "Arama sorgusu",
                value=st.session_state["search_query_active"],
                placeholder="Örn: Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe...",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Ara", type="primary", width="stretch")

    if submitted:
        st.session_state["search_query_active"] = query_input.strip()
        st.session_state["search_page_num"] = 1

    # Ornek sorgu cipleri
    chip_cols = st.columns(len(EXAMPLE_QUERIES) + 1)
    with chip_cols[0]:
        st.caption("Örnek sorgular:")
    for idx, ex in enumerate(EXAMPLE_QUERIES):
        with chip_cols[idx + 1]:
            if st.button(ex, key=f"ex_query_{idx}", width="stretch"):
                st.session_state["search_query_active"] = ex
                st.session_state["search_page_num"] = 1
                st.rerun()

    active_query = st.session_state["search_query_active"]

    if total_items == 0:
        empty_state(
            "Henüz kayıt yok — ilk ekran görüntünü ekle",
            "Yerel hafızanda henüz hiç kayıt bulunmuyor. Aşağıdaki 3 adımla "
            "hemen başlayabilir veya örnek verilerle aramayı deneyebilirsin.",
        )
        st.markdown(
            """
            <div class="dhd-onboarding-grid">
                <div class="dhd-onboarding-step">
                    <strong>1. Ekle</strong><br/>
                    <span style="font-size:13px; color:var(--color-text-muted);">
                        Ekran görüntüsü, kısa not veya web bağlantısını seçip kaydet.
                    </span>
                </div>
                <div class="dhd-onboarding-step">
                    <strong>2. Ara</strong><br/>
                    <span style="font-size:13px; color:var(--color-text-muted);">
                        Dosya adını değil, aklında kalan günlük ipucunu yaz.
                    </span>
                </div>
                <div class="dhd-onboarding-step">
                    <strong>3. Bul</strong><br/>
                    <span style="font-size:13px; color:var(--color-text-muted);">
                        Tür, tarih ve etiketlerle filtrele; detayı tek tıkla aç.
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_add, c_demo, _ = st.columns([1.2, 1.4, 2])
        pages = st.session_state.get("_nav_pages", {})
        with c_add:
            if "add" in pages and st.button("İçerik Ekle", type="primary", width="stretch"):
                st.switch_page(pages["add"])
        with c_demo:
            if st.button("Örnek Veri Yükle (Demo)", width="stretch"):
                with st.spinner("Örnek kayıtlar yerel hafızaya ekleniyor..."):
                    svc.add_note(
                        "Selin'in önerdiği Moda kafesi",
                        "Moda Kahve Atölyesi • Öğrencilere filtre kahve 65 TL, "
                        "uygun fiyatlı ve sakin çalışma masaları var.",
                        user_note="Arkadaş önerisi, vize haftası gidilebilir.",
                        tags=["kafe", "öneri"],
                    )
                    svc.add_note(
                        "Vize çalışma notu — Lineer Cebir",
                        "Simetrik matrislerin özvektörleri birbirine diktir.",
                        tags=["ders", "not"],
                    )
                    svc.add_link(
                        "SQLite FTS5 resmi dokümantasyonu",
                        "https://www.sqlite.org/fts5.html",
                        content_text="Tam metin arama ve BM25 sıralama referansı.",
                        tags=["sqlite", "arama"],
                    )
                st.rerun()
        return

    if not active_query:
        st.caption(
            f"Yerel hafızada **{total_items}** kayıt var. "
            "Yukarıya bir ipucu yazıp **Ara** düğmesine basabilir "
            "veya örnek sorgulardan birini seçebilirsin."
        )
        recent = svc.list_items(filters=filters if filters.types else None, limit=5)
        for item in recent:
            result_card(item)
        return

    if not filters.types:
        empty_state(
            "Hiç içerik türü seçili değil",
            "Sol menüden en az bir içerik türü (Ekran Görüntüsü, "
            "Kısa Not veya Web Bağlantısı) seçin.",
            icon="🎛️",
        )
        return

    engine = container.search_engine
    cache_sig = (active_query, filters, search_mode, total_items)
    cached_entry = st.session_state.get("_search_result_cache")
    if cached_entry is not None and cached_entry[0] == cache_sig:
        hits, active_mode_label, elapsed = cached_entry[1], cached_entry[2], cached_entry[3]
    else:
        spinner_msg = (
            "Yerel anlamsal model hazırlanıyor ve aranıyor..."
            if isinstance(engine, HybridSearchEngine) and not engine.vector_index.is_loaded
            else "Yerel hafızada aranıyor..."
        )
        t0 = time.perf_counter()
        with st.spinner(spinner_msg):
            if isinstance(engine, HybridSearchEngine):
                req_mode = "tfidf" if search_mode == "Hızlı (Kelime)" else "auto"
                hits = engine.search(active_query, filters=filters, k=100, mode=req_mode)
                active_mode_label = engine.last_mode
            else:
                hits = engine.search(active_query, filters=filters, k=100)
                active_mode_label = search_mode
        elapsed = time.perf_counter() - t0
        st.session_state["_search_result_cache"] = (cache_sig, hits, active_mode_label, elapsed)
        st.session_state["search_page_num"] = 1

    summary = _format_filter_summary(filters, active_mode_label)
    st.caption(f"**{len(hits)} sonuç** · {elapsed:.2f} sn • {summary}")

    if not hits:
        empty_state(
            "Eşleşen kayıt bulunamadı…",
            "Daha genel bir ifade deneyebilir veya sol menüdeki filtreleri temizleyebilirsin.",
            icon="🕵️",
        )
        return

    _render_paginated_hits(hits, active_query=active_query)


if st.runtime.exists():
    render_search_page()
