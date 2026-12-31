"""FastAPI birlesik backend (Web + Android) entegrasyon ve guvenlik izolasyon testleri."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.api import create_app


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), color=(45, 42, 94)).save(buf, format="PNG")
    return buf.getvalue()


def _make_png_data_url() -> str:
    b64 = base64.b64encode(_make_png_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def test_fastapi_full_auth_isolation_drawing_theme_and_search(tmp_path: Path) -> None:
    """Kayit, giris, izolasyon, cizim, OCR, arama, tema ve arka plan API akislarini dogrular."""
    app = create_app(
        db_path=tmp_path / "api.db",
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
        use_real_ocr=False,
        use_real_embedder=False,
        serve_frontend=False,
    )
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/items").status_code == 401

    # Sifremi unuttum durust cevabi (sahte e-posta gonderimi yok)
    forgot = client.post("/api/auth/forgot-password", json={"email": "a@example.com"})
    assert forgot.status_code == 200
    assert forgot.json()["supported"] is False

    # Kullanici A ve B kayit
    r_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kullanici A",
            "email": "a@example.com",
            "password": "Parola1234",
            "password_confirm": "Parola1234",
        },
    )
    assert r_a.status_code == 201
    tok_a = r_a.json()["token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}

    r_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kullanici B",
            "email": "b@example.com",
            "password": "Parola1234",
            "password_confirm": "Parola1234",
        },
    )
    assert r_b.status_code == 201
    tok_b = r_b.json()["token"]
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Tema ve arka plan guncelleme
    pref_res = client.put(
        "/api/preferences",
        headers=hdr_a,
        json={"theme_mode": "light", "bg_type": "solid", "bg_value": "#F6F1EA"},
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["user"]["theme_mode"] == "light"

    bg_upload = client.post(
        "/api/preferences/background-image",
        headers=hdr_a,
        files={"file": ("bg.png", _make_png_bytes(), "image/png")},
    )
    assert bg_upload.status_code == 200
    assert client.get("/api/media/background", headers=hdr_a).status_code == 200
    assert client.get("/api/media/background", headers=hdr_b).status_code == 404

    # Cizim kaydetme + not + ekran goruntusu OCR onizleme
    draw_res = client.post(
        "/api/items/drawing",
        headers=hdr_a,
        json={
            "title": "Kafe Kroki Cizimi",
            "image_data_url": _make_png_data_url(),
            "user_note": "Moda kafe oturma plani",
            "tags": ["cizim", "kafe"],
        },
    )
    assert draw_res.status_code == 201
    draw_id = draw_res.json()["item"]["id"]
    assert draw_res.json()["item"]["item_type"] == "drawing"

    ocr_prev = client.post(
        "/api/ocr/preview",
        headers=hdr_a,
        files={"file": ("shot.png", _make_png_bytes(), "image/png")},
        data={"engine": "easyocr"},
    )
    assert ocr_prev.status_code == 200
    assert "ocr" in ocr_prev.json()

    # Kullanici B, Kullanici A'nin cizimine ve gorseline kesinlikle erisemez
    assert client.get(f"/api/items/{draw_id}", headers=hdr_b).status_code == 404
    assert client.get(f"/api/media/{draw_id}/image", headers=hdr_b).status_code == 404
    assert client.delete(f"/api/items/{draw_id}", headers=hdr_b).status_code == 404
    assert client.get(f"/api/media/{draw_id}/image", headers=hdr_a).status_code == 200

    # Arama testi (A bulur, B bulamaz)
    s_a = client.post("/api/search", headers=hdr_a, json={"query": "Kafe Kroki"})
    s_b = client.post("/api/search", headers=hdr_b, json={"query": "Kafe Kroki"})
    assert s_a.status_code == 200 and s_a.json()["total"] >= 1
    assert s_b.status_code == 200 and s_b.json()["total"] == 0

    # JSON & ZIP disa aktarma
    assert client.get("/api/export/json", headers=hdr_a).status_code == 200
    assert client.get("/api/export/zip", headers=hdr_a).status_code == 200
