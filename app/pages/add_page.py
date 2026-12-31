"""Icerik Ekle ekrani: Ekran Goruntusu (Canli OCR), Kisa Not ve Web Baglantisi (FR-01, FR-02)."""

from __future__ import annotations

import hashlib
from datetime import date
from io import BytesIO
from urllib.parse import urlparse

import streamlit as st
from PIL import Image, UnidentifiedImageError

from app.core.config import MAX_UPLOAD_BYTES
from app.core.container import get_container
from app.core.contracts import IOCREngine
from app.core.exceptions import AppError, StorageError, ValidationError
from app.core.models import MemoryItem, OcrResult
from app.core.text import parse_tags
from app.db.repositories.tags import MAX_TAGS_PER_ITEM
from app.services.items_service import MAX_TEXT_LEN, MAX_TITLE_LEN
from app.services.link_fetcher import LinkSummary, fetch_summary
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
OCR_ENGINE_OPTIONS: tuple[str, ...] = ("easyocr", "tesseract")
OCR_CACHE_MAX_ENTRIES: int = 20


def compute_image_hash(image_bytes: bytes) -> str:
    """Yuklenen gorsel baytlari icin deterministik SHA-256 ozeti dondurur."""
    return hashlib.sha256(image_bytes).hexdigest()


def make_ocr_cache_key(image_bytes: bytes, engine_key: str) -> str:
    """Gorsel ozeti ve OCR motoru seciminden onbellek anahtari uretir."""
    return f"{compute_image_hash(image_bytes)}:{engine_key}"


def get_or_run_ocr(
    cache: dict[str, OcrResult],
    image_bytes: bytes,
    *,
    engine_key: str,
    ocr_service: IOCREngine,
    force: bool = False,
) -> tuple[OcrResult, bool]:
    """Ayni gorsel ve motor icin OCR sonucunu onbellekten dondurur, yoksa calistirir."""
    cache_key = make_ocr_cache_key(image_bytes, engine_key)
    if not force and cache_key in cache:
        return cache[cache_key], True

    with Image.open(BytesIO(image_bytes)) as img:
        result = ocr_service.extract(img)
    cache[cache_key] = result
    while len(cache) > OCR_CACHE_MAX_ENTRIES:
        oldest_key = next(iter(cache))
        cache.pop(oldest_key, None)
    return result, False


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
    ocr_text: str = "",
) -> dict[str, str]:
    """Ekran goruntusu formu icin alan bazli Turkce dogrulama hatalarini dondurur."""
    errors = _validate_common(title, user_note, tags)
    if not image_bytes:
        errors["file"] = "Lütfen bir ekran görüntüsü dosyası (PNG, JPG veya WEBP) seçin."
    elif len(image_bytes) > MAX_UPLOAD_BYTES:
        errors["file"] = ERR_INVALID_IMAGE
    if len(ocr_text) > MAX_TEXT_LEN:
        errors["ocr_text"] = ERR_TEXT_TOO_LONG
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
            if kind == "link":
                st.session_state.pop("link_fetch_feedback", None)
            st.rerun()
    with col_archive:
        pages = st.session_state.get("_nav_pages", {})
        if "archive" in pages and st.button(
            "Arşivde gör",
            type="primary",
            key=f"btn_archive_{kind}",
        ):
            st.switch_page(pages["archive"])


def _clear_text_key(state_key: str) -> None:
    st.session_state[state_key] = ""


def _request_ocr_rerun(flag_key: str) -> None:
    st.session_state[flag_key] = True


def _current_user_id() -> int | None:
    user = st.session_state.get("current_user")
    return user.id if user is not None else None


def _render_screenshot_tab() -> None:
    container = get_container()
    reset_idx = st.session_state.get("add_reset_screenshot", 0)
    ocr_cache: dict[str, OcrResult] = st.session_state.setdefault("ocr_preview_cache", {})

    ocr_text_key = f"ocr_text_area_{reset_idx}"
    ocr_sig_key = f"ocr_loaded_sig_{reset_idx}"
    ocr_force_key = f"ocr_force_rerun_{reset_idx}"
    st.session_state.setdefault(ocr_text_key, "")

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
        with st.container(horizontal=True, vertical_alignment="bottom"):
            selected_engine = st.segmented_control(
                "OCR Motoru",
                options=list(OCR_ENGINE_OPTIONS),
                format_func=lambda opt: "EasyOCR" if opt == "easyocr" else "Tesseract",
                default="easyocr",
                key=f"ocr_engine_choice_{reset_idx}",
            )
            st.button(
                "Yeniden oku",
                icon=":material/refresh:",
                key=f"btn_ocr_rerun_{reset_idx}",
                disabled=image_bytes is None,
                on_click=_request_ocr_rerun,
                args=(ocr_force_key,),
            )
            st.button(
                "Metni temizle",
                icon=":material/delete_sweep:",
                key=f"btn_ocr_clear_{reset_idx}",
                disabled=image_bytes is None and not st.session_state.get(ocr_text_key),
                on_click=_clear_text_key,
                args=(ocr_text_key,),
            )
        engine_choice = selected_engine if selected_engine in OCR_ENGINE_OPTIONS else "easyocr"
        engine_label = "EasyOCR" if engine_choice == "easyocr" else "Tesseract"

        ocr_result: OcrResult | None = None
        if image_bytes is not None:
            cache_key = make_ocr_cache_key(image_bytes, engine_choice)
            force_rerun = bool(st.session_state.pop(ocr_force_key, False))
            if force_rerun or cache_key not in ocr_cache:
                ocr_service = container.get_ocr_service(engine_choice)
                with st.status("Görsel hazırlanıyor...", expanded=True) as status:
                    st.write("Görsel hazırlanıyor...")
                    status.update(label="Yazılar okunuyor...", state="running")
                    st.write(f"Yazılar okunuyor ({engine_label})...")
                    try:
                        ocr_result, _ = get_or_run_ocr(
                            ocr_cache,
                            image_bytes,
                            engine_key=engine_choice,
                            ocr_service=ocr_service,
                            force=force_rerun,
                        )
                        status.update(label="Bitti", state="complete", expanded=False)
                    except AppError as exc:
                        ocr_result = OcrResult(
                            text="",
                            confidence=0.0,
                            engine=engine_choice,
                            lang="tr+en",
                            low_confidence=True,
                            warning=exc.user_message,
                        )
                        ocr_cache[cache_key] = ocr_result
                        status.update(label="Tamamlandı (uyarı)", state="complete", expanded=False)
                st.session_state[ocr_text_key] = ocr_result.text
                st.session_state[ocr_sig_key] = cache_key
            else:
                ocr_result = ocr_cache[cache_key]
                if st.session_state.get(ocr_sig_key) != cache_key:
                    st.session_state[ocr_text_key] = ocr_result.text
                    st.session_state[ocr_sig_key] = cache_key

        badge_html = ocr_confidence_badge_html(
            ocr_result.confidence if ocr_result is not None else None,
            engine=ocr_result.engine if ocr_result is not None else engine_choice,
        )
        duration_hint = ""
        if ocr_result is not None and ocr_result.duration_ms > 0:
            duration_hint = (
                f" <span style='font-size:12px; color:var(--color-text-muted);'>"
                f"({ocr_result.duration_ms / 1000:.2f} sn)</span>"
            )
        elif ocr_result is None:
            duration_hint = (
                " <span style='font-size:12px; color:var(--color-text-muted);'>"
                "Görsel seçtiğinizde yazılar otomatik okunur.</span>"
            )
        st.markdown(badge_html + duration_hint, unsafe_allow_html=True)

        if ocr_result is not None and ocr_result.warning:
            st.warning(ocr_result.warning)

        with st.form(f"form_screenshot_{reset_idx}"):
            ocr_text = st.text_area(
                "OCR Çıktısı (Düzenlenebilir)",
                key=ocr_text_key,
                placeholder=(
                    "Görsel yüklendiğinde çıkarılan metin burada görünür; "
                    "kaydetmeden önce düzeltebilirsin."
                ),
                max_chars=MAX_TEXT_LEN,
                height=130,
            )
            ocr_err_slot = st.empty()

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
                height=90,
            )
            note_err_slot = st.empty()
            file_err_slot = st.empty()

            submitted = st.form_submit_button(
                "Kaydet ve İndekse Ekle",
                type="primary",
                width="stretch",
            )

        if submitted:
            tags = parse_tags(raw_tags)
            errors = validate_screenshot_inputs(
                image_bytes,
                title,
                user_note,
                tags,
                ocr_text=ocr_text,
            )
            if "file" in errors:
                file_err_slot.error(errors["file"])
            if "ocr_text" in errors:
                ocr_err_slot.error(errors["ocr_text"])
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
                            ocr_text_override=ocr_text,
                            ocr_result=ocr_result,
                            user_id=_current_user_id(),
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
            width="stretch",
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
                        user_id=_current_user_id(),
                    )
                st.session_state["add_saved_note"] = saved
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))

    if "add_saved_note" in st.session_state:
        _render_post_save_actions("note", st.session_state["add_saved_note"])


def _apply_link_summary_to_state(
    summary: LinkSummary,
    *,
    title_key: str,
    desc_key: str,
) -> tuple[str, str]:
    """Cekilen baglanti ozetini form durumuna yansitir ve (durum_turu, mesaj) dondurur."""
    if not summary.ok:
        return "warning", summary.error or "Bağlantı özeti çekilemedi. Başlığı elle girebilirsin."
    if summary.title:
        st.session_state[title_key] = summary.title
    if summary.description:
        st.session_state[desc_key] = summary.description
    if summary.title or summary.description:
        return "success", "Başlık ve özet otomatik dolduruldu; kaydetmeden önce düzenleyebilirsin."
    return "info", "Sayfada başlık veya açıklama bulunamadı. Başlığı elle girebilirsin."


def _render_link_tab() -> None:
    container = get_container()
    reset_idx = st.session_state.get("add_reset_link", 0)

    url_key = f"link_url_{reset_idx}"
    title_key = f"link_title_{reset_idx}"
    desc_key = f"link_desc_{reset_idx}"
    st.session_state.setdefault(url_key, "")
    st.session_state.setdefault(title_key, "")
    st.session_state.setdefault(desc_key, "")

    col_url, col_fetch = st.columns([3.2, 1], vertical_alignment="bottom")
    with col_url:
        source_url = st.text_input(
            "Web Bağlantısı *",
            key=url_key,
            placeholder="https://ornek.com/makale",
        )
    with col_fetch:
        fetch_clicked = st.button(
            "Özeti Çek",
            icon=":material/travel_explore:",
            key=f"btn_fetch_link_{reset_idx}",
            width="stretch",
        )

    if fetch_clicked:
        if not source_url.strip():
            st.session_state["link_fetch_feedback"] = ("warning", ERR_INVALID_URL)
        else:
            with st.spinner("Bağlantı başlığı ve özeti çekiliyor..."):
                summary = fetch_summary(source_url)
            st.session_state["link_fetch_feedback"] = _apply_link_summary_to_state(
                summary,
                title_key=title_key,
                desc_key=desc_key,
            )

    feedback = st.session_state.get("link_fetch_feedback")
    if isinstance(feedback, tuple) and len(feedback) == 2:
        level, msg = feedback
        if level == "success":
            st.success(msg)
        elif level == "info":
            st.info(msg)
        else:
            st.warning(msg)

    with st.form(f"form_link_{reset_idx}"):
        url_err_slot = st.empty()

        title = st.text_input(
            "Kısa Başlık *",
            key=title_key,
            placeholder="Örn: SQLite FTS5 resmi dokümantasyonu",
            max_chars=MAX_TITLE_LEN,
        )
        title_err_slot = st.empty()

        content_text = st.text_area(
            "Kısa Özet / Açıklama",
            key=desc_key,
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
            width="stretch",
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
                        user_id=_current_user_id(),
                    )
                st.session_state["add_saved_link"] = saved
                st.session_state.pop("link_fetch_feedback", None)
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))

    if "add_saved_link" in st.session_state:
        _render_post_save_actions("link", st.session_state["add_saved_link"])


def render_add_page() -> None:
    """Icerik Ekle sayfasini cizer (dinamik sekmelerle gereksiz rerun engellenir)."""
    page_header(
        "Yeni Kişisel Kayıt Ekle",
        "Ekran görüntüsü, kısa not veya web bağlantısını %100 yerel hafızana ekle.",
        badge="FR-01",
    )
    tab_ss, tab_note, tab_link = st.tabs(
        ["Ekran Görüntüsü (OCR)", "Kısa Not", "Web Bağlantısı"],
        on_change="rerun",
    )
    if tab_ss.open:
        with tab_ss:
            _render_screenshot_tab()
    if tab_note.open:
        with tab_note:
            _render_note_tab()
    if tab_link.open:
        with tab_link:
            _render_link_tab()


if st.runtime.exists():
    render_add_page()
