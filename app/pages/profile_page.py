"""Profilim, Hesap Ayarlari, Tema ve Ozel Arka Plan Yonetimi."""

from __future__ import annotations

import streamlit as st

from app.core.container import get_container
from app.core.exceptions import ValidationError
from app.ui.components import page_header
from app.ui.theme import PRESET_BACKGROUNDS

_GRADIENT_OPTIONS: dict[str, str] = {
    "Kızıl Gece": "linear-gradient(135deg, #1A0E10 0%, #3E1820 55%, #120C0D 100%)",
    "Derin Okyanus": "linear-gradient(135deg, #0D1B2A 0%, #1B263B 55%, #0B1320 100%)",
    "Zümrüt Orman": "linear-gradient(135deg, #0D1F1B 0%, #184037 55%, #0A1412 100%)",
    "Sıcak Parşömen": "linear-gradient(135deg, #F4ECE1 0%, #E3D2BE 100%)",
}


def render_profile_page() -> None:
    """Profilim, tema, ozel arka plan ve hesap guvenligi ekranini cizer."""
    container = get_container()
    auth = container.auth_service
    user = st.session_state.get("current_user")

    page_header(
        "Profilim ve Hesap Ayarları",
        "Tema, özel arka plan, profil bilgileri ve hesap güvenliği tercihlerinizi yönetin.",
        badge="Hesap",
    )

    if auth is None or user is None:
        st.info("Bu sayfayı kullanmak için lütfen giriş yapın.")
        return

    tab_appear, tab_account, tab_danger = st.tabs(
        ["Tema & Arka Plan", "Profil & Şifre", "Hesap Güvenliği"],
        on_change="rerun",
    )

    if tab_appear.open:
        with tab_appear:
            st.subheader("Tema Seçimi")
            theme_labels = {
                "dark": "Koyu Tema",
                "light": "Açık Tema",
                "system": "Sistem Temasını Takip Et",
            }
            theme_keys = list(theme_labels.keys())
            cur_idx = theme_keys.index(user.theme_mode) if user.theme_mode in theme_keys else 0
            selected_theme = st.radio(
                "Uygulama Teması",
                options=theme_keys,
                index=cur_idx,
                format_func=lambda k: theme_labels[k],
                horizontal=True,
                key="pref_theme_radio",
            )

            st.subheader("Özel Arka Plan")
            bg_mode = st.selectbox(
                "Arka Plan Türü",
                options=["default", "preset", "solid", "gradient", "custom"],
                index=["default", "preset", "solid", "gradient", "custom"].index(user.bg_type),
                format_func=lambda t: {
                    "default": "Varsayılan (Noir Dedektif)",
                    "preset": "Hazır Arka Plan Galerisi",
                    "solid": "Düz Renk",
                    "gradient": "Gradient",
                    "custom": "Özel Fotoğraf Yükle",
                }[t],
                key="pref_bg_type",
            )

            bg_value = user.bg_value
            if bg_mode == "preset":
                preset_keys = list(PRESET_BACKGROUNDS.keys())
                p_idx = preset_keys.index(bg_value) if bg_value in preset_keys else 0
                bg_value = st.selectbox(
                    "Hazır Arka Plan",
                    options=preset_keys,
                    index=p_idx,
                    format_func=lambda k: PRESET_BACKGROUNDS[k][0],
                )
            elif bg_mode == "solid":
                init_hex = (
                    bg_value if bg_value.startswith("#") and len(bg_value) == 7 else "#120C0D"
                )
                bg_value = st.color_picker("Arka Plan Rengi", value=init_hex)
            elif bg_mode == "gradient":
                grad_names = list(_GRADIENT_OPTIONS.keys())
                chosen_name = st.selectbox("Gradient Seçimi", options=grad_names)
                bg_value = _GRADIENT_OPTIONS[chosen_name]
            elif bg_mode == "custom":
                uploaded_bg = st.file_uploader(
                    "Arka Plan Fotoğrafı (PNG, JPG, WEBP • max 10 MB)",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="pref_custom_bg_file",
                )
                if uploaded_bg is not None and st.button(
                    "Fotoğrafı Arka Plan Yap",
                    type="primary",
                    key="btn_upload_custom_bg",
                ):
                    try:
                        updated = auth.save_custom_background(
                            user.id,
                            uploaded_bg.getvalue(),
                            filename=uploaded_bg.name,
                        )
                        st.session_state["current_user"] = updated
                        st.success("Özel arka plan kaydedildi!")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))

            c_save, c_reset = st.columns(2)
            with c_save:
                if st.button("Görünüm Tercihlerini Kaydet", type="primary", width="stretch"):
                    try:
                        updated = auth.update_preferences(
                            user.id,
                            theme_mode=selected_theme,
                            bg_type=bg_mode,
                            bg_value="" if bg_mode == "default" else bg_value,
                        )
                        st.session_state["current_user"] = updated
                        st.success("Tema ve arka plan tercihleriniz hesabınıza kaydedildi.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))
            with c_reset:
                if st.button("Arka Planı Varsayılana Döndür", width="stretch"):
                    updated = auth.update_preferences(
                        user.id,
                        theme_mode=selected_theme,
                        bg_type="default",
                        bg_value="",
                    )
                    st.session_state["current_user"] = updated
                    st.success("Varsayılan arka plana dönüldü.")
                    st.rerun()

    if tab_account.open:
        with tab_account:
            st.caption(f"Kayıtlı e-posta: **{user.email}**")
            with st.form("profile_name_form"):
                new_name = st.text_input("Ad Soyad", value=user.full_name, max_chars=80)
                if st.form_submit_button("Adımı Güncelle", type="primary"):
                    try:
                        updated = auth.update_profile(user.id, full_name=new_name)
                        st.session_state["current_user"] = updated
                        st.success("Profil adınız güncellendi.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))

            st.divider()
            st.subheader("Şifre Değiştir")
            with st.form("change_pw_form"):
                cur_pw = st.text_input("Mevcut Şifre", type="password")
                new_pw = st.text_input("Yeni Şifre (en az 8 karakter)", type="password")
                new_pw2 = st.text_input("Yeni Şifre (Tekrar)", type="password")
                if st.form_submit_button("Şifremi Güncelle", type="primary"):
                    try:
                        auth.change_password(
                            user.id,
                            current_password=cur_pw,
                            new_password=new_pw,
                            new_password_confirm=new_pw2,
                        )
                        st.session_state.pop("auth_token", None)
                        st.session_state.pop("current_user", None)
                        st.success("Şifreniz değiştirildi. Lütfen yeniden giriş yapın.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))

    if tab_danger.open:
        with tab_danger:
            if st.button("Oturumu Kapat (Çıkış Yap)", width="stretch", key="btn_profile_logout"):
                auth.logout(st.session_state.get("auth_token"))
                st.session_state.pop("auth_token", None)
                st.session_state.pop("current_user", None)
                st.rerun()

            st.divider()
            st.markdown(
                '<div class="dhd-danger-zone">'
                '<h4 style="color:var(--color-danger);margin-top:0;">Hesabı Kalıcı Olarak Sil</h4>'
                "<p>Bu işlem hesabınızı, tüm kayıtlarınızı, çizimlerinizi ve dosyalarınızı "
                "geri döndürülemez biçimde siler.</p></div>",
                unsafe_allow_html=True,
            )
            del_pw = st.text_input(
                "Onay için mevcut şifrenizi girin",
                type="password",
                key="del_account_pw",
            )
            if st.button(
                "Hesabımı Kalıcı Sil",
                disabled=not del_pw,
                key="btn_delete_account",
            ):
                try:
                    auth.delete_account(user.id, password=del_pw)
                    st.session_state.pop("auth_token", None)
                    st.session_state.pop("current_user", None)
                    st.success("Hesabınız kalıcı olarak silindi.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))


if st.runtime.exists():
    render_profile_page()
