"""Icerik Ekle ekrani: Ekran Goruntusu (OCR), Kisa Not ve Web Baglantisi (FR-01)."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from urllib.parse import urlparse

import streamlit as st
from PIL import Image, UnidentifiedImageError

from app.core.config import MAX_UPLOAD_BYTES
from app.core.container import get_container
from app.core.exceptions import StorageError, ValidationError
from app.core.models import MemoryItem
from app.db.repositories.tags import MAX_TAGS_PER_ITEM
from app.services.items_service import MAX_TEXT_LEN, MAX_TITLE_LEN
from app.ui.components import ocr_confidence_badge_html, page_header
from app.ui.messages import (
    ERR_INVALID_IMAGE,
    ERR_INVALID_URL,
    ERR_TEXT_TOO_LONG,
    ERR_TITLE_REQUIRED,
    ERR_TITLE_TOO_LONG,
    ERR_TOO_MANY_TAGS,
    MSG_ITEM_SAVED,
)

PREVIEW_MAX_SIZE: tuple[int, int] = (480, 480)


def parse_tags(raw_tags: str) -> list[str]:
    """Virgul veya boslukla ayrilmis etiket metnini temiz listeye cevirir."""
    seen: set[str] = set()
    result: list[str] = []
    for token in raw_tags.replace(",", " ").split():
        clean = token.strip().lstrip("#").strip()
        if clean and clean.casefold() not in seen:
            seen.add(clean.casefold())
            result.append(clean)
    return result


def make_preview_image(image_bytes: bytes) -> Image.Image:
    """Onizleme icin hafif kucuk resim olusturur (bellek/performans dostu)."""
    with Image.open(BytesIO(image_bytes)) as img:
        preview = img.copy()
    preview.thumbnail(PREVIEW_MAX_SIZE)
    return preview


def _validate_common(title: str, user_note: str, tags: list[str]) -> dict[str, str]:
    errors: dict[str, str] = {}
    clean_title = title.strip()
    if not clean_title:
        errors["title"] = ERR_TITLE_REQUIRED
    elif len(clean_title) > MAX_TITLE_LEN:
        errors["title"] = ERR_TITLE_TOO_LONG
    if len(user_note) > MAX_TEXT_LEN:
        errors["user_note"] = ERR_TEXT_TOO_LONG
    if len(tags) > MAX_TAGS_PER_ITEM:
        errors["tags"] = ERR_TOO_MANY_TAGS
    return errors


def validate_screenshot_inputs(
    image_bytes: bytes | None,
    title: str,
    user_note: str,
    tags: list[str],
) -> dict[str, str]:
    """Ekran goruntusu formu icin alan bazli Turkce dogrulama hatalarini dondurur."""
    errors = _validate_common(title, user_note, tags)
    if not image_bytes:
        errors["file"] = "Lütfen bir ekran görüntüsü dosyası (PNG, JPG veya WEBP) seçin."
    elif len(image_bytes) > MAX_UPLOAD_BYTES:
        errors["file"] = ERR_INVALID_IMAGE
    return errors


def validate_note_inputs(
    title: str,
    content_text: str,
    user_note: str,
    tags: list[str],
) -> dict[str, str]:
    """Kisa not formu icin alan bazli Turkce dogrulama hatalarini dondurur."""
    errors = _validate_common(title, user_note, tags)
    if not content_text.strip():
        errors["content_text"] = "Not içeriği boş bırakılamaz."
    elif len(content_text) > MAX_TEXT_LEN:
        errors["content_text"] = ERR_TEXT_TOO_LONG
    return errors


def validate_link_inputs(
    source_url: str,
    title: str,
    content_text: str,
    user_note: str,
    tags: list[str],
) -> dict[str, str]:
    """Web baglantisi formu icin alan bazli Turkce dogrulama hatalarini dondurur."""
    errors = _validate_common(title, user_note, tags)
    parsed = urlparse(source_url.strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        errors["source_url"] = ERR_INVALID_URL
    if len(content_text) > MAX_TEXT_LEN:
        errors["content_text"] = ERR_TEXT_TOO_LONG
    return errors


def _render_post_save_actions(kind: str, saved_item: MemoryItem) -> None:
    st.success(f"{MSG_ITEM_SAVED} (**{saved_item.title}**)")
    col_again, col_archive, _ = st.columns([1.2, 1.2, 2])
    with col_again:
        if st.button("Bir tane daha ekle", key=f"btn_again_{kind}"):
            st.session_state[f"add_reset_{kind}"] = st.session_state.get(f"add_reset_{kind}", 0) + 1
            st.session_state.pop(f"add_saved_{kind}", None)
            st.rerun()
    with col_archive:
        pages = st.session_state.get("_nav_pages", {})
        if "archive" in pages and st.button(
            "Arşivde gör",
            type="primary",
            key=f"btn_archive_{kind}",
        ):
            st.switch_page(pages["archive"])


def _render_screenshot_tab() -> None:
    container = get_container()
    reset_idx = st.session_state.get("add_reset_screenshot", 0)

    col_left, col_right = st.columns([1, 1.15], gap="large")
    image_bytes: bytes | None = None
    filename = ""

    with col_left:
        uploaded = st.file_uploader(
            "Ekran Görüntüsü Seç (PNG, JPG, WEBP • en çok 10 MB)",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"upload_screenshot_{reset_idx}",
        )
        if uploaded is not None:
            image_bytes = uploaded.getvalue()
            filename = uploaded.name
            st.caption(f"Dosya: {filename} ({len(image_bytes) / 1024:.1f} KB)")
            try:
                preview_img = make_preview_image(image_bytes)
                st.image(preview_img, caption="Görsel Önizleme", width="stretch")
            except (UnidentifiedImageError, OSError):
                st.error(ERR_INVALID_IMAGE)
                image_bytes = None
        else:
            st.markdown(
                '<div class="dhd-empty-state" style="padding: 24px 16px;">'
                '<div class="dhd-empty-state__icon">🖼️</div>'
                '<p class="dhd-empty-state__desc">'
                "Görsel önizleme seçtiğiniz anda burada görünür."
                "</p></div>",
                unsafe_allow_html=True,
            )

    with col_right:
        st.markdown(
            ocr_confidence_badge_html(None, engine="fake")
            + " <span style='font-size:12px; color:var(--color-text-muted);'>"
            "Kaydettiğinizde sahte OCR metni otomatik indekslenir.</span>",
            unsafe_allow_html=True,
        )
        with st.form(f"form_screenshot_{reset_idx}"):
            title = st.text_input(
                "Kısa Başlık *",
                placeholder="Örn: Selin'in önerdiği Moda kafesi",
                max_chars=MAX_TITLE_LEN,
            )
            title_err_slot = st.empty()

            c_date, c_tags = st.columns(2)
            with c_date:
                rec_date = st.date_input("Kayıt Tarihi", value=date.today())
            with c_tags:
                raw_tags = st.text_input(
                    "Etiketler",
                    placeholder="#kafe, #öneri",
                )
                tags_err_slot = st.empty()

            user_note = st.text_area(
                "Kişisel İpucu Notu",
                placeholder="Arkadaş önerisi, uygun fiyatlı çalışma yeri.",
                max_chars=MAX_TEXT_LEN,
                height=100,
            )
            note_err_slot = st.empty()
            file_err_slot = st.empty()

            submitted = st.form_submit_button(
                "Kaydet ve İndekse Ekle",
                type="primary",
                use_container_width=True,
            )

        if submitted:
            tags = parse_tags(raw_tags)
            errors = validate_screenshot_inputs(image_bytes, title, user_note, tags)
            if "file" in errors:
                file_err_slot.error(errors["file"])
            if "title" in errors:
                title_err_slot.error(errors["title"])
            if "tags" in errors:
                tags_err_slot.error(errors["tags"])
            if "user_note" in errors:
                note_err_slot.error(errors["user_note"])

            if not errors and image_bytes is not None:
                try:
                    with st.spinner("Yerel hafızaya kaydediliyor..."):
                        saved = container.items_service.add_screenshot(
                            image_bytes,
                            filename=filename,
                            title=title,
                            user_note=user_note,
                            record_date=rec_date.isoformat(),
                            tags=tags,
                        )
                    st.session_state["add_saved_screenshot"] = saved
                except (ValidationError, StorageError) as exc:
                    st.error(str(exc))

    if "add_saved_screenshot" in st.session_state:
        _render_post_save_actions("screenshot", st.session_state["add_saved_screenshot"])


def _render_note_tab() -> None:
    container = get_container()
    reset_idx = st.session_state.get("add_reset_note", 0)

    with st.form(f"form_note_{reset_idx}"):
        title = st.text_input(
            "Kısa Başlık *",
            placeholder="Örn: Vize haftası çalışma notu",
            max_chars=MAX_TITLE_LEN,
        )
        title_err_slot = st.empty()

        content_text = st.text_area(
            "Not İçeriği *",
            placeholder="Hatırlamak istediğin kısa metni buraya yaz...",
            max_chars=MAX_TEXT_LEN,
            height=140,
        )
        content_err_slot = st.empty()

        c_date, c_tags = st.columns(2)
        with c_date:
            rec_date = st.date_input("Kayıt Tarihi", value=date.today())
        with c_tags:
            raw_tags = st.text_input("Etiketler", placeholder="#ders, #not")
            tags_err_slot = st.empty()

        user_note = st.text_input(
            "Kişisel İpucu Notu",
            placeholder="İsteğe bağlı ek hatırlatma...",
            max_chars=MAX_TEXT_LEN,
        )
        note_err_slot = st.empty()

        submitted = st.form_submit_button(
            "Notu Kaydet",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        tags = parse_tags(raw_tags)
        errors = validate_note_inputs(title, content_text, user_note, tags)
        if "title" in errors:
            title_err_slot.error(errors["title"])
        if "content_text" in errors:
            content_err_slot.error(errors["content_text"])
        if "tags" in errors:
            tags_err_slot.error(errors["tags"])
        if "user_note" in errors:
            note_err_slot.error(errors["user_note"])

        if not errors:
            try:
                with st.spinner("Yerel hafızaya kaydediliyor..."):
                    saved = container.items_service.add_note(
                        title,
                        content_text,
                        user_note=user_note,
                        record_date=rec_date.isoformat(),
                        tags=tags,
                    )
                st.session_state["add_saved_note"] = saved
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))

    if "add_saved_note" in st.session_state:
        _render_post_save_actions("note", st.session_state["add_saved_note"])


def _render_link_tab() -> None:
    container = get_container()
    reset_idx = st.session_state.get("add_reset_link", 0)

    with st.form(f"form_link_{reset_idx}"):
        source_url = st.text_input(
            "Web Bağlantısı *",
            placeholder="https://ornek.com/makale",
        )
        url_err_slot = st.empty()

        title = st.text_input(
            "Kısa Başlık *",
            placeholder="Örn: SQLite FTS5 resmi dokümantasyonu",
            max_chars=MAX_TITLE_LEN,
        )
        title_err_slot = st.empty()

        content_text = st.text_area(
            "Kısa Özet / Açıklama",
            placeholder="Bağlantının ne hakkında olduğunu kısaca yazabilirsin...",
            max_chars=MAX_TEXT_LEN,
            height=100,
        )
        content_err_slot = st.empty()

        c_date, c_tags = st.columns(2)
        with c_date:
            rec_date = st.date_input("Kayıt Tarihi", value=date.today())
        with c_tags:
            raw_tags = st.text_input("Etiketler", placeholder="#kaynak, #okuma")
            tags_err_slot = st.empty()

        user_note = st.text_input(
            "Kişisel İpucu Notu",
            placeholder="Neden kaydettiğini hatırlatacak kısa not...",
            max_chars=MAX_TEXT_LEN,
        )
        note_err_slot = st.empty()

        submitted = st.form_submit_button(
            "Bağlantıyı Kaydet",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        tags = parse_tags(raw_tags)
        errors = validate_link_inputs(source_url, title, content_text, user_note, tags)
        if "source_url" in errors:
            url_err_slot.error(errors["source_url"])
        if "title" in errors:
            title_err_slot.error(errors["title"])
        if "content_text" in errors:
            content_err_slot.error(errors["content_text"])
        if "tags" in errors:
            tags_err_slot.error(errors["tags"])
        if "user_note" in errors:
            note_err_slot.error(errors["user_note"])

        if not errors:
            try:
                with st.spinner("Yerel hafızaya kaydediliyor..."):
                    saved = container.items_service.add_link(
                        title,
                        source_url,
                        content_text=content_text,
                        user_note=user_note,
                        record_date=rec_date.isoformat(),
                        tags=tags,
                    )
                st.session_state["add_saved_link"] = saved
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))

    if "add_saved_link" in st.session_state:
        _render_post_save_actions("link", st.session_state["add_saved_link"])


def render_add_page() -> None:
    """Icerik Ekle sayfasini cizer."""
    page_header(
        "Yeni Kişisel Kayıt Ekle",
        "Ekran görüntüsü, kısa not veya web bağlantısını %100 yerel hafızana ekle.",
        badge="FR-01",
    )
    tab_ss, tab_note, tab_link = st.tabs(["Ekran Görüntüsü (OCR)", "Kısa Not", "Web Bağlantısı"])
    with tab_ss:
        _render_screenshot_tab()
    with tab_note:
        _render_note_tab()
    with tab_link:
        _render_link_tab()


if st.runtime.exists():
    render_add_page()
