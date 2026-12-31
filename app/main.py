"""Dijital Hafiza Dedektifi — Cok sayfali, hesap sistemli ve coklu temali Streamlit kabugu."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import APP_TITLE  # noqa: E402
from app.core.container import get_container  # noqa: E402
from app.core.exceptions import ModelNotReadyError, ValidationError  # noqa: E402
from app.core.models import SearchFilters, UserProfile  # noqa: E402
from app.services.embedding import (  # noqa: E402
    MODEL_DOWNLOAD_INFO_TR,
    ModelStatus,
    SentenceTransformerEmbedder,
)
from app.ui.components import privacy_notice  # noqa: E402
from app.ui.theme import inject_styles  # noqa: E402

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=":material/manage_search:",
    layout="wide",
)

container = get_container()
auth_svc = container.auth_service

# Oturum belirtecini dogrula
current_user: UserProfile | None = None
if auth_svc is not None:
    token = st.session_state.get("auth_token")
    if token:
        current_user = auth_svc.verify_token(token)
        if current_user is None:
            st.session_state.pop("auth_token", None)
            st.session_state.pop("current_user", None)
        else:
            st.session_state["current_user"] = current_user

custom_bg_path = (
    auth_svc.resolve_custom_background_path(current_user)
    if (auth_svc is not None and current_user is not None)
    else None
)
inject_styles(current_user, custom_bg_path=custom_bg_path)


def _render_auth_gate() -> None:
    """Giris, yeni hesap olusturma ve durust sifre sifirlama ekranini cizer."""
    st.markdown(
        """
        <div class="dhd-hero" style="padding-bottom:8px;">
            <h1 class="dhd-hero__title">
                Dijital Hafıza
                <span class="dhd-hero__accent">Dedektifi</span>
            </h1>
            <p class="dhd-hero__subtitle">
                Kişisel hafızanıza erişmek için giriş yapın veya yeni bir hesap oluşturun.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, col_mid, _ = st.columns([1.2, 2.2, 1.2])
    with col_mid:
        t_login, t_reg, t_forgot = st.tabs(
            ["Giriş Yap", "Yeni Hesap Oluştur", "Şifremi Unuttum"],
            on_change="rerun",
        )
        if t_login.open:
            with t_login, st.form("web_login_form"):
                email = st.text_input("E-posta", placeholder="ornek@eposta.com")
                password = st.text_input("Şifre", type="password")
                if st.form_submit_button("Giriş Yap", type="primary", width="stretch"):
                    if auth_svc is None:
                        st.error("Kimlik doğrulama servisi başlatılamadı.")
                    else:
                        try:
                            session = auth_svc.login(
                                email=email,
                                password=password,
                                device_label="streamlit-web",
                            )
                            st.session_state["auth_token"] = session.token
                            st.session_state["current_user"] = session.user
                            st.rerun()
                        except ValidationError as exc:
                            st.error(str(exc))

        if t_reg.open:
            with t_reg, st.form("web_register_form"):
                full_name = st.text_input("Ad Soyad", placeholder="Beyza Betül Demir")
                reg_email = st.text_input("E-posta", placeholder="ornek@eposta.com")
                reg_pw = st.text_input("Şifre (en az 8 karakter)", type="password")
                reg_pw2 = st.text_input("Şifre (Tekrar)", type="password")
                if st.form_submit_button("Hesap Oluştur", type="primary", width="stretch"):
                    if auth_svc is None:
                        st.error("Kimlik doğrulama servisi başlatılamadı.")
                    else:
                        try:
                            session = auth_svc.register(
                                full_name=full_name,
                                email=reg_email,
                                password=reg_pw,
                                password_confirm=reg_pw2,
                                device_label="streamlit-web",
                            )
                            st.session_state["auth_token"] = session.token
                            st.session_state["current_user"] = session.user
                            st.success("Hesabınız oluşturuldu! Hoş geldiniz.")
                            st.rerun()
                        except ValidationError as exc:
                            st.error(str(exc))

        if t_forgot.open:
            with t_forgot:
                st.info(
                    "Bu yerel gizlilik sürümünde harici e-posta (SMTP) sunucusu "
                    "yapılandırılmamıştır; otomatik şifre sıfırlama e-postası gönderilemez. "
                    "Şifrenizi hatırlamıyorsanız yeni bir hesap oluşturabilir veya yerel "
                    "yöneticinizden destek alabilirsiniz.",
                    title="Yerel ve Çevrimdışı Gizlilik Notu",
                )


if current_user is None:
    _render_auth_gate()
    st.stop()

home_page = st.Page("pages/home_page.py", title="Ana Sayfa", icon=":material/home:", default=True)
search_page = st.Page("pages/search_page.py", title="Ara", icon=":material/search:")
add_page = st.Page("pages/add_page.py", title="İçerik Ekle", icon=":material/add_box:")
archive_page = st.Page("pages/archive_page.py", title="Hafızam & Arşiv", icon=":material/folder:")
drawing_page = st.Page("pages/drawing_page.py", title="Çizim Defterim", icon=":material/draw:")
profile_page = st.Page("pages/profile_page.py", title="Profilim", icon=":material/person:")

nav_sections: dict[str, list[st.Page]] = {
    "GEZİNME": [home_page, archive_page, search_page, drawing_page, add_page, profile_page],
}
if os.getenv("DHD_SHOW_GALLERY", "1") != "0":
    gallery_page = st.Page(
        "pages/_galeri.py",
        title="Bileşen Galerisi",
        icon=":material/grid_view:",
    )
    nav_sections["GELİŞTİRME"] = [gallery_page]

st.session_state["_nav_pages"] = {
    "home": home_page,
    "search": search_page,
    "add": add_page,
    "archive": archive_page,
    "drawing": drawing_page,
    "profile": profile_page,
}

with st.sidebar:
    st.markdown(
        """
        <div class="dhd-sidebar-brand">
            <svg width="36" height="24" viewBox="0 0 64 40" fill="none" aria-hidden="true">
                <path d="M4 10 C18 2, 27 14, 32 16 C37 14, 46 2, 60 10
                         C58 26, 46 36, 36 30 C33 28, 31 28, 28 30
                         C18 36, 6 26, 4 10 Z"
                      fill="#C98A86" fill-opacity="0.22"
                      stroke="#DFC4BA" stroke-width="2.4"/>
                <ellipse cx="20" cy="19" rx="7" ry="4" fill="#140D0E"/>
                <ellipse cx="44" cy="19" rx="7" ry="4" fill="#140D0E"/>
            </svg>
            <div class="dhd-sidebar-brand__title">Dijital Hafıza<br/>Dedektifi</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

pg = st.navigation(nav_sections)

with st.sidebar:
    model_status = container.get_model_status()
    total_count = container.items_service.count_items(SearchFilters(user_id=current_user.id))
    dot_cls = "dhd-dot-green" if model_status == ModelStatus.READY else "dhd-dot-amber"
    status_label = "Hazır" if model_status == ModelStatus.READY else "Yedek (TF-IDF)"

    st.markdown(
        f"""
        <div class="dhd-sidebar-status">
            <div class="dhd-sidebar-status__line">👤 <strong>{current_user.full_name}</strong></div>
            <div class="dhd-sidebar-status__line">
                <span class="{dot_cls}"></span>
                <strong>Model: {status_label}</strong>
            </div>
            <div class="dhd-sidebar-status__line">🗄️ SQLite • {total_count} kayıt</div>
            <div class="dhd-sidebar-status__line">🖥️ 127.0.0.1 (Yalnızca Yerel)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Çıkış Yap", width="stretch", key="sidebar_logout_btn"):
        if auth_svc is not None:
            auth_svc.logout(st.session_state.get("auth_token"))
        st.session_state.pop("auth_token", None)
        st.session_state.pop("current_user", None)
        st.rerun()

    if isinstance(container.embedder, SentenceTransformerEmbedder) and model_status in (
        ModelStatus.NOT_DOWNLOADED,
        ModelStatus.FAILED,
    ):
        st.info(MODEL_DOWNLOAD_INFO_TR, title="Anlamsal arama modeli")
        if st.button("Modeli Hazırla", width="stretch", key="btn_prepare_embedding_model"):
            with st.status("Yerel model indiriliyor ve doğrulanıyor...", expanded=True) as status:
                try:
                    container.embedder.load(allow_download=True)
                    status.update(
                        label="Model hazır! Bundan sonra tamamen çevrimdışı çalışır.",
                        state="complete",
                    )
                    st.rerun()
                except ModelNotReadyError as exc:
                    status.update(label=exc.user_message, state="error")

    privacy_notice(compact=True)

pg.run()
