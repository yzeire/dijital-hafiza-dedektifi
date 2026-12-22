"""Icerik Ekle sayfasi yardimci fonksiyonlari icin birim testleri."""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from app.core.config import MAX_UPLOAD_BYTES
from app.pages.add_page import (
    make_preview_image,
    parse_tags,
    validate_link_inputs,
    validate_note_inputs,
    validate_screenshot_inputs,
)


def test_parse_tags_deduplicates_and_strips_hash() -> None:
    """Etiket ayristirici # isaretini temizler ve tekrarlari kaldirir."""
    assert parse_tags("#kafe, #öneri, kafe,  #Vize ") == ["kafe", "öneri", "Vize"]
    assert parse_tags("") == []


def test_make_preview_image_resizes_large_image() -> None:
    """Buyuk gorseller onizleme icin kucuk resim boyutuna kucultulmelidir."""
    buf = BytesIO()
    Image.new("RGB", (1600, 1200), color=(45, 42, 94)).save(buf, format="PNG")
    preview = make_preview_image(buf.getvalue())
    assert preview.width <= 480
    assert preview.height <= 480


def test_form_validators_return_turkish_field_errors() -> None:
    """Gecersiz form girdileri alan bazli Turkce hata sozlugu dondurmelidir."""
    ss_errs = validate_screenshot_inputs(None, "", "", [])
    assert "file" in ss_errs
    assert "title" in ss_errs

    oversized = b"x" * (MAX_UPLOAD_BYTES + 1)
    assert "file" in validate_screenshot_inputs(oversized, "Baslik", "", [])

    note_errs = validate_note_inputs("", "   ", "", [f"t{i}" for i in range(11)])
    assert "title" in note_errs
    assert "content_text" in note_errs
    assert "tags" in note_errs

    link_errs = validate_link_inputs("ftp://ornek.com", "Baslik", "", "", [])
    assert "source_url" in link_errs

    assert validate_link_inputs("https://example.com", "Baslik", "", "", ["ok"]) == {}
