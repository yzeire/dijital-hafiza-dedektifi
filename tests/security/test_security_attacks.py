"""Faz 13 saldiri senaryolari: yukleme, path traversal, SQL/FTS, XSS, SSRF ve yapilandirma."""

from __future__ import annotations

import io
import logging
import os
import re
import tomllib
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

from app.core.config import MAX_UPLOAD_BYTES
from app.core.exceptions import ValidationError
from app.core.models import MemoryItem, SearchFilters
from app.db.fts import sanitize_fts_query as base_sanitize_fts
from app.db.migrate import run_migrations
from app.services.fakes import FakeEmbedder, FakeOCREngine
from app.services.items_service import ItemsService
from app.services.link_fetcher import fetch_summary, validate_and_resolve_url
from app.services.search import HybridSearchEngine, TfidfSearchEngine
from app.services.search.query import sanitize_fts_query
from app.services.storage import safe_path, save_image, validate_image
from app.ui.components.cards import (
    highlight_snippet_html,
    result_card_html,
    safe_external_link_html,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _make_png_bytes(size: tuple[int, int] = (32, 32)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(45, 42, 94)).save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 1. Yukleme saldirilari
# ---------------------------------------------------------------------------


def test_upload_rejects_fake_extension_and_svg_html_as_png() -> None:
    """Sahte uzanti ve SVG/HTML iceren '.png' dosyalari reddedilmelidir."""
    svg_payload = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    html_payload = b"<html><body><img src=x onerror=alert(1)></body></html>"
    with pytest.raises(ValidationError):
        validate_image(svg_payload, filename="malicious.png")
    with pytest.raises(ValidationError):
        validate_image(html_payload, filename="fake.png")
    with pytest.raises(ValidationError):
        validate_image(_make_png_bytes(), filename="shell.php")
    with pytest.raises(ValidationError):
        validate_image(_make_png_bytes(), filename="vector.svg")


def test_upload_rejects_oversized_11mb_file() -> None:
    """11 MB yukleme (10 MB ust sinirinin uzerinde) reddedilmelidir."""
    oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (MAX_UPLOAD_BYTES + 1024 * 1024))
    with pytest.raises(ValidationError):
        validate_image(oversized, filename="huge.png")


def test_upload_rejects_corrupt_and_polyglot_payload() -> None:
    """Bozuk/eksik PNG ve gercek gorsel olmayan polyglot baytlar reddedilmelidir."""
    corrupt_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRcorrupt_payload"
    gif_polyglot = b"GIF89a<html><script>alert(1)</script></html>"
    with pytest.raises(ValidationError):
        validate_image(corrupt_png, filename="broken.png")
    with pytest.raises(ValidationError):
        validate_image(gif_polyglot, filename="polyglot.png")


def test_upload_rejects_decompression_bomb(monkeypatch: pytest.MonkeyPatch) -> None:
    """Piksel sinirini asan decompression bomb gorseli reddedilmelidir."""
    monkeypatch.setattr("app.services.storage.MAX_IMAGE_PIXELS", 2_000)
    bomb = _make_png_bytes(size=(100, 100))  # 10.000 px > 2.000
    with pytest.raises(ValidationError):
        validate_image(bomb, filename="bomb.png")


# ---------------------------------------------------------------------------
# 2. Path traversal, sembolik bag ve UUID adlandirma
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_name",
    [
        "../../etc/passwd",
        "..\\..\\Windows\\System32\\cmd.exe",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "valid.png\x00.txt",
        ".",
        "",
    ],
)
def test_path_traversal_and_absolute_paths_blocked(tmp_path: Path, bad_name: str) -> None:
    """Path traversal, mutlak yollar ve null-byte enjeksiyonu engellenmelidir."""
    base = tmp_path / "uploads"
    base.mkdir()
    with pytest.raises(ValidationError):
        safe_path(base, bad_name)


def test_symlink_rejected_by_safe_path(tmp_path: Path) -> None:
    """Uploads dizini icindeki sembolik baglar safe_path tarafindan reddedilmelidir."""
    base = tmp_path / "uploads"
    base.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("gizli", encoding="utf-8")
    link_path = base / "evil_link.png"
    try:
        os.symlink(outside, link_path)
    except OSError:
        pytest.skip("Isletim sistemi/izinler sembolik bag olusturmaya izin vermiyor")
    with pytest.raises(ValidationError):
        safe_path(base, "evil_link.png")


def test_saved_image_uses_uuid_filename_not_user_input(tmp_path: Path) -> None:
    """Kaydedilen dosya adi kullanici girdisi degil 32 karakterli UUID4 hex olmalidir."""
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"
    saved_path, thumb_path = save_image(
        _make_png_bytes(),
        filename="normal_name.png",
        uploads_dir=uploads,
        thumbs_dir=thumbs,
    )
    saved_name = Path(saved_path).name
    assert re.fullmatch(r"[0-9a-f]{32}\.png", saved_name)
    assert Path(thumb_path).name == saved_name
    assert Path(saved_path).resolve().is_relative_to(uploads.resolve())


# ---------------------------------------------------------------------------
# 3. SQL ve FTS5 enjeksiyonu + asiri uzun sorgu
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        "' OR 1=1 --",
        '"*"',
        "NEAR(kafe OR 1=1, 5)",
        "title:kafe; DROP TABLE memory_items; --",
        "UNION SELECT sql FROM sqlite_master --",
        ("kafe " * 3000) + "son_kelime",
    ],
)
def test_sql_and_fts_injection_neutralized(tmp_path: Path, payload: str) -> None:
    """SQL/FTS5 enjeksiyonu ve asiri uzun sorgular hata vermeden guvenle calismalidir."""
    db_path = tmp_path / "sec_sql.db"
    run_migrations(db_path)
    svc = ItemsService(
        db_path=db_path,
        ocr_engine=FakeOCREngine(),
        embedder=FakeEmbedder(),
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    svc.add_note("Moda Kahve", "Ogrencilere uygun fiyatli kafe", tags=["kafe"])

    # FTS temizleyici ciktilari guvenli ve sinirli olmali
    cleaned = sanitize_fts_query(payload)
    assert ";" not in cleaned
    assert "--" not in cleaned
    assert len(base_sanitize_fts(payload).split()) <= 32

    # Hibrit ve TF-IDF arama motorlari hata firlatmamali ve tabloyu bozmamali
    hybrid = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
    tfidf = TfidfSearchEngine(db_path=db_path)
    hybrid.search(payload, filters=SearchFilters(tags=(payload[:50],)), k=5)
    tfidf.search(payload, k=5)

    assert svc.count_items() == 1


# ---------------------------------------------------------------------------
# 4. XSS korunmasi
# ---------------------------------------------------------------------------


def test_xss_payloads_escaped_in_cards_snippets_and_links() -> None:
    """Baslik, not, OCR ve link ozetindeki script/img onerror HTML olarak kacislanmalidir."""
    xss_title = '<script>alert("xss")</script> Kafe'
    xss_note = '<img src=x onerror="alert(1)"> notu'
    xss_tag = '"><svg onload=alert(1)>'
    item = MemoryItem(
        id=1,
        item_type="note",
        title=xss_title,
        content_text=xss_note,
        user_note=xss_note,
        source_url="javascript:alert(1)",
        record_date="2026-12-27",
        tags=(xss_tag,),
    )

    card_html = result_card_html(item, snippet=xss_note, query="alert")
    assert "<script>" not in card_html
    assert "<img " not in card_html
    assert "<svg " not in card_html
    assert 'href="javascript:' not in card_html
    assert "&lt;script&gt;" in card_html

    highlighted = highlight_snippet_html('<img src=x onerror=alert("xss")>', "alert")
    assert "<img" not in highlighted
    assert "&lt;img" in highlighted

    bad_link = safe_external_link_html("javascript:alert(1)")
    assert "<a " not in bad_link
    assert "javascript:alert(1)" in bad_link


# ---------------------------------------------------------------------------
# 5. SSRF korunmasi (loopback, metadata, DNS rebinding / redirect, file/gopher)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1/admin",
        "http://localhost:8501/",
        "http://[::1]/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/router",
        "file:///etc/passwd",
        "gopher://127.0.0.1:6379/_INFO",
    ],
)
def test_ssrf_blocks_internal_ips_and_disallowed_schemes(blocked_url: str) -> None:
    """Loopback, link-local metadata, ozel aglar ve file/gopher semalari engellenmelidir."""
    with pytest.raises(ValidationError):
        validate_and_resolve_url(blocked_url)
    summary = fetch_summary(blocked_url)
    assert not summary.ok
    assert summary.error


def test_ssrf_blocks_redirect_to_internal_metadata_ip() -> None:
    """Dis siteden 169.254.169.254 ic IP'sine yonlendirme (DNS rebinding benzeri) engellenir."""
    redirect_resp = MagicMock()
    redirect_resp.status_code = 302
    redirect_resp.headers = {"Location": "http://169.254.169.254/latest/meta-data/"}
    redirect_resp.__enter__.return_value = redirect_resp
    redirect_resp.__exit__.return_value = False

    def _fake_resolver(host: str, *_args: object, **_kwargs: object) -> list[object]:
        if host == "example.com":
            return [(2, 1, 6, "", ("93.184.216.34", 443))]
        return [(2, 1, 6, "", ("169.254.169.254", 80))]

    summary = fetch_summary(
        "https://example.com/start",
        http_get=lambda *_a, **_kw: redirect_resp,
        resolver=_fake_resolver,
    )
    assert not summary.ok
    assert summary.error


# ---------------------------------------------------------------------------
# 6. Streamlit yapilandirmasi ve loglarda kisisel veri yoklugu
# ---------------------------------------------------------------------------


def test_streamlit_config_security_settings() -> None:
    """Streamlit yapilandirmasi 127.0.0.1, XSRF, CORS, 10 MB ve telemetri kapali olmalidir."""
    cfg_path = PROJECT_ROOT / ".streamlit" / "config.toml"
    cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    assert cfg["server"]["address"] == "127.0.0.1"
    assert cfg["server"]["enableXsrfProtection"] is True
    assert cfg["server"]["enableCORS"] is True
    assert cfg["server"]["maxUploadSize"] == 10
    assert cfg["browser"]["gatherUsageStats"] is False
    assert cfg["client"]["showErrorDetails"] == "none"


def test_logs_contain_no_personal_content(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Kayit ekleme ve arama loglarinda kullanici notu/basligi sizdirilmamalidir."""
    sensitive_note = "COK_GIZLI_KISISEL_IBAN_TR990001"
    db_path = tmp_path / "log_sec.db"
    run_migrations(db_path)
    svc = ItemsService(
        db_path=db_path,
        ocr_engine=FakeOCREngine(),
        embedder=FakeEmbedder(),
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    with caplog.at_level(logging.DEBUG):
        svc.add_note(sensitive_note, sensitive_note, user_note=sensitive_note)
        engine = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
        engine.search(sensitive_note, k=5)

    joined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert sensitive_note not in joined_logs
