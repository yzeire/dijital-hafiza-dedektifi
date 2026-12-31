"""Kisisel Arsiv, Kayit Duzenleme, Disa Aktarma ve Kalici Silme (Faz 11)."""

from __future__ import annotations

import html
from datetime import date

import streamlit as st

from app.core.config import DB_PATH, UPLOADS_DIR
from app.core.container import get_container
from app.core.exceptions import StorageError, ValidationError
from app.core.models import ItemType, MemoryItem, OcrResult, SearchFilters
from app.core.text import parse_tags
from app.services.export import (
    default_export_filename,
    export_archive_json,
    export_archive_zip_bytes,
)
from app.services.items_service import MAX_TEXT_LEN, MAX_TITLE_LEN, ItemsService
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
from app.ui.messages import MSG_ITEM_DELETED, MSG_ITEM_UPDATED

ARCHIVE_PAGE_SIZE: int = 10


def _format_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _has_edit_changes(
    item: MemoryItem,
    ocr_res: OcrResult | None,
    *,
    title: str,
    content_text: str,
    user_note: str,
    record_date: str,
    tags_raw: str,
    ocr_text: str,
) -> bool:
    orig_tags = parse_tags(", ".join(item.tags))
    new_tags = parse_tags(tags_raw)
    orig_ocr = ocr_res.text if ocr_res else ""
    return (
        title.strip() != item.title
        or content_text.strip() != item.content_text
        or user_note.strip() != item.user_note
        or record_date != item.record_date
        or [t.lstrip("#").casefold() for t in new_tags]
        != [t.lstrip("#").casefold() for t in orig_tags]
        or (item.item_type == "screenshot" and ocr_text.strip() != orig_ocr.strip())
    )


def _render_edit_panel(svc: ItemsService, item: MemoryItem, ocr_res: OcrResult | None) -> None:
    st.markdown("**Kaydı Düzenle**")
    init_date = date.today()
    if item.record_date:
        try:
            init_date = date.fromisoformat(item.record_date)
        except ValueError:
            init_date = date.today()

    new_title = st.text_input(
        "Başlık *",
        value=item.title,
        max_chars=MAX_TITLE_LEN,
        key=f"edit_title_{item.id}",
    )
    c_d, c_t = st.columns(2)
    with c_d:
        new_date = st.date_input("Kayıt Tarihi", value=init_date, key=f"edit_date_{item.id}")
    with c_t:
        new_tags_raw = st.text_input(
            "Etiketler",
            value=", ".join(item.tags),
            key=f"edit_tags_{item.id}",
        )

    new_content = item.content_text
    if item.item_type in ("note", "link"):
        new_content = st.text_area(
            "İçerik / Özet",
            value=item.content_text,
            max_chars=MAX_TEXT_LEN,
            key=f"edit_content_{item.id}",
        )

    new_ocr = ocr_res.text if ocr_res else ""
    if item.item_type == "screenshot":
        new_ocr = st.text_area(
            "OCR Metni",
            value=new_ocr,
            max_chars=MAX_TEXT_LEN,
            key=f"edit_ocr_{item.id}",
        )

    new_note = st.text_area(
        "Kişisel İpucu Notu",
        value=item.user_note,
        max_chars=MAX_TEXT_LEN,
        key=f"edit_note_{item.id}",
    )

    changed = _has_edit_changes(
        item,
        ocr_res,
        title=new_title,
        content_text=new_content,
        user_note=new_note,
        record_date=new_date.isoformat(),
        tags_raw=new_tags_raw,
        ocr_text=new_ocr,
    )
    if changed:
        st.warning("Kaydedilmemiş değişiklikler var.")
    else:
        st.caption("Herhangi bir değişiklik yapılmadı.")

    b_save, b_cancel = st.columns(2)
    with b_save:
        if st.button(
            "Değişiklikleri Kaydet",
            type="primary",
            disabled=not changed,
            width="stretch",
            key=f"btn_save_edit_{item.id}",
        ):
            try:
                with st.spinner("Kayıt ve arama indeksi güncelleniyor..."):
                    svc.update_item(
                        int(item.id or 0),
                        title=new_title,
                        content_text=new_content,
                        user_note=new_note,
                        record_date=new_date.isoformat(),
                        tags=parse_tags(new_tags_raw),
                        ocr_text=new_ocr if item.item_type == "screenshot" else None,
                    )
                st.session_state.pop("arch_editing_id", None)
                st.session_state["arch_flash_msg"] = MSG_ITEM_UPDATED
                st.rerun()
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))
    with b_cancel:
        if st.button("Vazgeç", width="stretch", key=f"btn_cancel_edit_{item.id}"):
            st.session_state.pop("arch_editing_id", None)
            st.rerun()


def _current_user_id() -> int | None:
    user = st.session_state.get("current_user")
    return user.id if user is not None else None


@st.fragment
def _render_export_controls(total_count: int) -> None:
    """Disa aktarma dosyalarini yalnizca kullanici istediginde (tembel) uretir."""
    uid = _current_user_id()
    c_json, c_zip = st.columns(2)
    with c_json:
        st.download_button(
            f"JSON Olarak Dışa Aktar ({total_count} kayıt)",
            data=lambda: export_archive_json(DB_PATH, user_id=uid).encode("utf-8"),
            file_name=default_export_filename("json"),
            mime="application/json",
            width="stretch",
            disabled=total_count == 0,
            key="btn_dl_json",
        )
    with c_zip:
        st.download_button(
            "Görsellerle ZIP Dışa Aktar",
            data=lambda: export_archive_zip_bytes(
                db_path=DB_PATH, uploads_dir=UPLOADS_DIR, user_id=uid
            ),
            file_name=default_export_filename("zip"),
            mime="application/zip",
            width="stretch",
            disabled=total_count == 0,
            key="btn_dl_zip",
        )


def _render_privacy_and_export_section(svc: ItemsService, mode: str) -> None:
    st.divider()
    uid = _current_user_id()
    stats = svc.get_storage_stats(user_id=uid)
    total_count = int(stats["item_count"])

    st.markdown(
        f'<div class="dhd-privacy-panel">'
        f'<h3 style="margin-top:0;">Yerel Gizlilik, Veri Sahipliği ve Dışa Aktarma</h3>'
        f"<p><strong>Durum:</strong> Tüm veri bu cihazda • "
        f"<strong>Kayıt:</strong> {total_count} • "
        f"<strong>Disk:</strong> {_format_bytes(int(stats['total_bytes']))} • "
        f"<strong>Mod:</strong> {html.escape(mode, quote=True)}</p>"
        f"<p style='font-size:13px; color:var(--color-text-muted); margin-bottom:0;'>"
        f"Veri klasörü: <code>{html.escape(str(stats['data_dir']), quote=True)}</code> • "
        f"Ağ kullanımı: Yalnızca isteğe bağlı link özeti (telemetri yok).</p>"
        f"</div>",
        unsafe_allow_html=True,
    )

    with st.expander("KVKK Aydınlatma Özeti (5 Madde)"):
        st.markdown(
            "1. **Veri Sorumlusu Sizsiniz:** Tüm kayıtlar, görseller ve vektörler yalnızca "
            "kendi bilgisayarınızda (`data/`) saklanır.\n"
            "2. **Otomatik Tarama Yoktur:** Uygulama telefon galerisini veya disk klasörlerini "
            "izinsiz taramaz.\n"
            "3. **Bulut / Telemetri Yoktur:** Hiçbir görsel, not veya arama sorgusu dış "
            "sunuculara gönderilmez.\n"
            "4. **Taşınabilirlik Hakkı:** Aşağıdaki düğmelerle tüm arşivinizi istediğiniz an "
            "JSON veya ZIP olarak dışa aktarabilirsiniz.\n"
            "5. **Unutulma / Kalıcı Silme Hakkı:** Tek tek veya tüm arşivi diskten ve "
            "indeksten kalıcı olarak silebilirsiniz (`VACUUM` ile)."
        )

    _render_export_controls(total_count)

    st.markdown(
        f'<div class="dhd-danger-zone">'
        '<h4 style="color:var(--color-danger); margin-top:0;">'
        "Tehlike Bölgesi — Tüm Veriyi Sil</h4>"
        f"<p style='font-size:14px; margin-bottom:8px;'>"
        f"Bu işlem yerel veritabanındaki <strong>{total_count}</strong> kaydı, "
        f"arama indekslerini ve tüm görsel dosyalarını geri döndürülemez biçimde siler.</p>"
        f"</div>",
        unsafe_allow_html=True,
    )
    confirm_text = st.text_input(
        "Kalıcı silmeyi onaylamak için SİL yazın",
        placeholder="SİL",
        key="confirm_delete_all_input",
    )
    if st.button(
        "Tüm Arşivi Kalıcı Sil",
        disabled=confirm_text.strip() != "SİL" or total_count == 0,
        key="btn_delete_all",
    ):
        with st.status("Tüm veriler kalıcı olarak siliniyor...", expanded=True) as status:
            deleted_n = svc.delete_all_items(user_id=uid)
            status.update(
                label=f"{deleted_n} kayıt ve ilişkili dosyalar kalıcı olarak silindi.",
                state="complete",
            )
        st.session_state.pop("arch_selected_id", None)
        st.session_state.pop("arch_editing_id", None)
        st.rerun()


def render_archive_page() -> None:
    """Arsiv, duzenleme, tekil/toplu silme ve gizlilik panelini cizer."""
    container = get_container()
    svc = container.items_service

    page_header(
        "Kişisel Arşiv, Kayıt Detayı ve Veri Kontrolü",
        "Kayıtlarınızı düzenleyin, dışa aktarın veya kalıcı olarak silin.",
        badge="Yalnızca Yerel",
    )

    if flash := st.session_state.pop("arch_flash_msg", None):
        st.success(flash)

    privacy_notice(compact=False)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    uid = _current_user_id()
    tag_counts = svc.list_tag_counts(user_id=uid)
    tag_options = ["Tümü"] + [f"{name} ({cnt})" for name, cnt in tag_counts]
    tag_lookup = {f"{name} ({cnt})": name for name, cnt in tag_counts}

    f_col1, f_col2 = st.columns([1.4, 1.6])
    with f_col1:
        selected_tag_label = st.selectbox("Etiket Grubu", tag_options, key="arch_tag")
    with f_col2:
        type_choices = st.multiselect(
            "İçerik Türü",
            options=["screenshot", "note", "link", "drawing"],
            default=["screenshot", "note", "link", "drawing"],
            format_func=lambda t: {
                "screenshot": "Ekran Görüntüsü",
                "note": "Kısa Not",
                "link": "Web Bağlantısı",
                "drawing": "Çizim",
            }[t],
            key="arch_types",
        )

    safe_types: tuple[ItemType, ...] = tuple(
        t for t in type_choices if t in ("screenshot", "note", "link", "drawing")
    )
    selected_tags = (tag_lookup[selected_tag_label],) if selected_tag_label in tag_lookup else ()
    active_filters = SearchFilters(types=safe_types, tags=selected_tags, user_id=uid)
    total_filtered = svc.count_items(filters=active_filters) if safe_types else 0
    total_pages = max(1, (total_filtered + ARCHIVE_PAGE_SIZE - 1) // ARCHIVE_PAGE_SIZE)
    current_page = max(1, min(int(st.session_state.get("arch_page_num", 1)), total_pages))
    st.session_state["arch_page_num"] = current_page

    items = (
        svc.list_items(
            filters=active_filters,
            limit=ARCHIVE_PAGE_SIZE,
            offset=(current_page - 1) * ARCHIVE_PAGE_SIZE,
        )
        if safe_types and total_filtered > 0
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
    else:
        col_list, col_detail = st.columns([1, 1.2], gap="large")

        if "arch_selected_id" not in st.session_state or all(
            it.id != st.session_state["arch_selected_id"] for it in items
        ):
            st.session_state["arch_selected_id"] = items[0].id

        with col_list:
            st.subheader(f"Kayıtlar ({total_filtered})")
            for item in items:
                thumb = svc.resolve_thumb_path(item)
                if thumb is not None:
                    c_th, c_cd = st.columns([0.24, 0.76], gap="small")
                    with c_th:
                        st.image(str(thumb), width="stretch")
                    with c_cd:
                        result_card(item)
                else:
                    result_card(item)
                if st.button(
                    "Detayı Göster",
                    key=f"arch_sel_{item.id}",
                    width="stretch",
                ):
                    st.session_state["arch_selected_id"] = item.id
                    st.session_state.pop("arch_editing_id", None)
                    st.session_state.pop("arch_confirm_delete_id", None)

            if total_pages > 1:
                p_prev, p_info, p_next = st.columns([1, 1.5, 1])
                with p_prev:
                    if st.button(
                        "← Önceki",
                        disabled=current_page <= 1,
                        key="btn_arch_prev",
                        width="stretch",
                    ):
                        st.session_state["arch_page_num"] = current_page - 1
                        st.rerun()
                with p_info:
                    st.markdown(
                        f"<div style='text-align:center; padding-top:6px;'>"
                        f"Sayfa {current_page} / {total_pages}</div>",
                        unsafe_allow_html=True,
                    )
                with p_next:
                    if st.button(
                        "Sonraki →",
                        disabled=current_page >= total_pages,
                        key="btn_arch_next",
                        width="stretch",
                    ):
                        st.session_state["arch_page_num"] = current_page + 1
                        st.rerun()

        selected = next(
            (it for it in items if it.id == st.session_state["arch_selected_id"]),
            items[0],
        )
        ocr_res = svc.get_ocr_result(selected.id) if selected.id is not None else None
        image_path = svc.resolve_image_path(selected)

        with col_detail:
            st.subheader("Seçili Kayıt Detayı")
            if st.session_state.get("arch_editing_id") == selected.id:
                _render_edit_panel(svc, selected, ocr_res)
            else:
                badges = [type_badge_html(selected.item_type)]
                if ocr_res is not None:
                    badges.append(
                        ocr_confidence_badge_html(ocr_res.confidence, engine=ocr_res.engine)
                    )
                safe_date = html.escape(selected.record_date or "-", quote=True)
                st.markdown(
                    '<div class="dhd-card">'
                    '<div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:8px;">'
                    f"{''.join(badges)}"
                    f'<span class="dhd-result-date">Tarih: {safe_date}</span>'
                    "</div>"
                    f'<h3 style="margin-top:0;">{html.escape(selected.title, quote=True)}</h3>'
                    "</div>",
                    unsafe_allow_html=True,
                )

                if image_path is not None:
                    st.image(str(image_path), caption="Kayıtlı Ekran Görüntüsü", width="stretch")

                if ocr_res is not None and ocr_res.text:
                    st.markdown("**İndekslenmiş OCR Metni**")
                    safe_ocr = html.escape(ocr_res.text, quote=True)
                    st.markdown(
                        f'<div class="dhd-detail-box">{safe_ocr}</div>',
                        unsafe_allow_html=True,
                    )

                if selected.content_text:
                    st.markdown("**İçerik / Özet**")
                    safe_cnt = html.escape(selected.content_text, quote=True)
                    st.markdown(
                        f'<div class="dhd-detail-box">{safe_cnt}</div>',
                        unsafe_allow_html=True,
                    )

                if selected.user_note:
                    st.markdown("**Kişisel İpucu Notu**")
                    safe_note = html.escape(selected.user_note, quote=True)
                    st.markdown(
                        f'<div class="dhd-detail-box">{safe_note}</div>',
                        unsafe_allow_html=True,
                    )

                if selected.source_url:
                    st.markdown(
                        f"**Web Bağlantısı:** {safe_external_link_html(selected.source_url)}",
                        unsafe_allow_html=True,
                    )

                if selected.tags:
                    st.markdown(tag_chips_html(selected.tags), unsafe_allow_html=True)

                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                act_edit, act_del = st.columns(2)
                with act_edit:
                    if st.button(
                        "Düzenle",
                        width="stretch",
                        key=f"btn_edit_{selected.id}",
                    ):
                        st.session_state["arch_editing_id"] = selected.id
                        st.session_state.pop("arch_confirm_delete_id", None)
                        st.rerun()
                with act_del:
                    if st.button(
                        "Kaydı Sil",
                        width="stretch",
                        key=f"btn_del_{selected.id}",
                    ):
                        st.session_state["arch_confirm_delete_id"] = selected.id

                if st.session_state.get("arch_confirm_delete_id") == selected.id:
                    st.warning(
                        "Bu kaydı, OCR metnini ve ilişkili görsel dosyalarını kalıcı olarak "
                        "silmek istediğinize emin misiniz?"
                    )
                    c_yes, c_no = st.columns(2)
                    with c_yes:
                        if st.button(
                            "Evet, Kalıcı Sil",
                            type="primary",
                            width="stretch",
                            key=f"btn_yes_del_{selected.id}",
                        ):
                            svc.delete_item(int(selected.id or 0), user_id=uid)
                            st.session_state.pop("arch_confirm_delete_id", None)
                            st.session_state.pop("arch_selected_id", None)
                            st.session_state["arch_flash_msg"] = MSG_ITEM_DELETED
                            st.rerun()
                    with c_no:
                        if st.button(
                            "Vazgeç",
                            width="stretch",
                            key=f"btn_no_del_{selected.id}",
                        ):
                            st.session_state.pop("arch_confirm_delete_id", None)
                            st.rerun()

    _render_privacy_and_export_section(svc, container.mode)


if st.runtime.exists():
    render_archive_page()
