"""Arayuz bilesenleri ve HTML kacis (XSS korumasi) birim testleri."""

from __future__ import annotations

from app.core.models import MemoryItem
from app.ui.components import (
    empty_state_html,
    ocr_confidence_badge_html,
    page_header_html,
    privacy_notice_html,
    result_card_html,
    tag_chip_html,
    tag_chips_html,
    type_badge_html,
)


def test_components_escape_html_injection() -> None:
    """Kullanici veya OCR metnindeki HTML/script etiketleri kacirilmalidir."""
    xss = '<script>alert("xss")</script>'

    header = page_header_html(xss, subtitle=xss, badge=xss)
    assert "<script>" not in header
    assert "&lt;script&gt;" in header

    chip = tag_chip_html(xss)
    assert "<script>" not in chip
    assert "&lt;script&gt;" in chip

    empty = empty_state_html(xss, xss)
    assert "<script>" not in empty

    item = MemoryItem(
        id=1,
        item_type="note",
        title=xss,
        content_text=xss,
        user_note=xss,
        record_date="2026-12-22",
        tags=(xss,),
    )
    card = result_card_html(item, snippet=xss)
    assert "<script>" not in card
    assert "&lt;script&gt;" in card


def test_badges_and_privacy_notice_variants() -> None:
    """Tur rozetleri, OCR guven rozeti ve gizlilik bildirimi dogru siniflari uretir."""
    assert "Ekran Görüntüsü" in type_badge_html("screenshot")
    assert "Kısa Not" in type_badge_html("note")
    assert "Web Bağlantısı" in type_badge_html("link")

    assert "Kayıtta çıkarılacak" in ocr_confidence_badge_html(None, engine="fake")
    assert "dhd-badge--secondary" in ocr_confidence_badge_html(0.94, engine="easyocr")
    assert "dhd-badge--warning" in ocr_confidence_badge_html(0.60, engine="tesseract")
    assert "dhd-badge--danger" in ocr_confidence_badge_html(0.25, engine="fake")

    assert "127.0.0.1" in privacy_notice_html(compact=False)
    assert "Kullanıcı Kontrolü" in privacy_notice_html(compact=True)
    assert tag_chips_html([]) == ""
