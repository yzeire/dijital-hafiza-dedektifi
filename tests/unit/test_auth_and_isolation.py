"""Kullanici kayit/giris, parola hashleme, tema/arka plan, cizim ve izolasyon testleri."""

from __future__ import annotations

import io
import json
import sqlite3
from pathlib import Path

import pytest
from PIL import Image

from app.core.exceptions import ValidationError
from app.core.models import SearchFilters
from app.services.auth import AuthService, hash_password, verify_password
from app.services.export import export_archive_json
from app.services.fakes import FakeEmbedder, FakeOCREngine
from app.services.items_service import ItemsService
from app.services.search import HybridSearchEngine, TfidfSearchEngine


def _png_bytes(color: tuple[int, int, int] = (120, 40, 50)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (48, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_password_hashing_uses_salted_scrypt_never_plaintext() -> None:
    """Parolalar rastgele tuzlu scrypt ile hashlenmeli ve duz metin saklanmamalidir."""
    pw = "GucluParola2026!"
    h1 = hash_password(pw)
    h2 = hash_password(pw)
    assert h1.startswith("scrypt$")
    assert h1 != h2
    assert pw not in h1
    assert verify_password(pw, h1) is True
    assert verify_password("YanlisParola123", h1) is False


def test_register_login_logout_and_password_change(tmp_path: Path) -> None:
    """Kayit, giris, token dogrulama, cikis ve sifre degisikligi akisi dogru calismalidir."""
    db_path = tmp_path / "auth.db"
    auth = AuthService(
        db_path=db_path,
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )

    with pytest.raises(ValidationError):
        auth.register(
            full_name="Test Kullanici",
            email="beyza@example.com",
            password="Parola1234",
            password_confirm="Farkli1234",
        )

    session = auth.register(
        full_name="Beyza Demir",
        email="beyza@example.com",
        password="Parola1234",
        password_confirm="Parola1234",
    )
    assert session.user.email == "beyza@example.com"
    assert auth.verify_token(session.token) is not None

    # DB'de duz metin parola bulunmamali
    conn = sqlite3.connect(str(db_path))
    raw_hash = conn.execute(
        "SELECT password_hash FROM users WHERE id = ?;", (session.user.id,)
    ).fetchone()[0]
    conn.close()
    assert "Parola1234" not in str(raw_hash)

    # Cikis sonrasi token gecersiz olmali
    auth.logout(session.token)
    assert auth.verify_token(session.token) is None

    # Tekrar giris + sifre degisikligi eski oturumu kapatmali
    s2 = auth.login(email="beyza@example.com", password="Parola1234")
    auth.change_password(
        s2.user.id,
        current_password="Parola1234",
        new_password="YeniParola5678",
        new_password_confirm="YeniParola5678",
    )
    assert auth.verify_token(s2.token) is None
    s3 = auth.login(email="beyza@example.com", password="YeniParola5678")
    assert s3.user.id == s2.user.id


def test_theme_and_custom_background_persistence(tmp_path: Path) -> None:
    """Tema ve ozel arka plan tercihleri kullanici hesabina kalici kaydedilmelidir."""
    db_path = tmp_path / "prefs.db"
    auth = AuthService(
        db_path=db_path,
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    s = auth.register(
        full_name="Melike Tekin",
        email="melike@example.com",
        password="Parola1234",
        password_confirm="Parola1234",
    )

    u_light = auth.update_preferences(
        s.user.id, theme_mode="light", bg_type="solid", bg_value="#F6F1EA"
    )
    assert u_light.theme_mode == "light"
    assert u_light.bg_type == "solid"
    assert u_light.bg_value == "#F6F1EA"

    u_custom = auth.save_custom_background(s.user.id, _png_bytes(), filename="wallpaper.png")
    assert u_custom.bg_type == "custom"
    bg_path = auth.resolve_custom_background_path(u_custom)
    assert bg_path is not None and bg_path.exists()

    # Tekrar okundugunda tercihler korunmali
    reloaded = auth.get_user(s.user.id)
    assert reloaded is not None
    assert reloaded.theme_mode == "light"
    assert reloaded.bg_type == "custom"


def test_strict_cross_user_data_isolation_and_drawing(tmp_path: Path) -> None:
    """Kullanici A ile Kullanici B birbirlerinin kayit, cizim, arama ve disa aktarmasini goremez."""
    db_path = tmp_path / "iso.db"
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"
    auth = AuthService(db_path=db_path, uploads_dir=uploads, thumbs_dir=thumbs)
    svc = ItemsService(
        db_path=db_path,
        ocr_engine=FakeOCREngine(),
        embedder=FakeEmbedder(),
        uploads_dir=uploads,
        thumbs_dir=thumbs,
    )

    u_a = auth.register(
        full_name="Kullanici A",
        email="a@example.com",
        password="Parola1234",
        password_confirm="Parola1234",
    ).user
    u_b = auth.register(
        full_name="Kullanici B",
        email="b@example.com",
        password="Parola1234",
        password_confirm="Parola1234",
    ).user

    note_a = svc.add_note(
        "A Gizli Kafe", "Moda sahilde gizli kafe notu", tags=["kafe"], user_id=u_a.id
    )
    draw_a = svc.add_drawing(_png_bytes(), title="A Mimari Cizim", tags=["cizim"], user_id=u_a.id)
    note_b = svc.add_note("B Ozel Not", "Besiktas kutuphane notu", tags=["ders"], user_id=u_b.id)

    assert draw_a.item_type == "drawing"
    assert svc.resolve_image_path(draw_a) is not None

    # Listeleme ve tekil erisim izolasyonu
    assert [it.id for it in svc.list_items(SearchFilters(user_id=u_b.id))] == [note_b.id]
    assert svc.get_item(int(note_a.id or 0), user_id=u_b.id) is None
    assert svc.delete_item(int(note_a.id or 0), user_id=u_b.id) is False

    # Arama izolasyonu (hem hibrit hem TF-IDF)
    hybrid = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
    tfidf = TfidfSearchEngine(db_path=db_path)
    hits_b_h = hybrid.search("Moda sahilde gizli kafe", filters=SearchFilters(user_id=u_b.id), k=10)
    hits_b_t = tfidf.search("Moda sahilde gizli kafe", filters=SearchFilters(user_id=u_b.id), k=10)
    assert all(h.item.user_id == u_b.id for h in hits_b_h)
    assert all(h.item.user_id == u_b.id for h in hits_b_t)
    assert all(h.item.id != note_a.id for h in hits_b_h)

    # Disa aktarma izolasyonu
    exported_b = json.loads(export_archive_json(db_path=db_path, user_id=u_b.id))
    assert exported_b["item_count"] == 1
    assert exported_b["items"][0]["id"] == note_b.id

    # Hesap silme yalnizca A'nin verisini temizler, B'ye dokunmaz
    auth.delete_account(u_a.id, password="Parola1234")
    assert svc.count_items(SearchFilters(user_id=u_a.id)) == 0
    assert svc.count_items(SearchFilters(user_id=u_b.id)) == 1
