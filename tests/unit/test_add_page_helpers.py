"""Icerik Ekle sayfasi yardimci fonksiyonlari icin birim testleri."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image

from app.core.config import MAX_UPLOAD_BYTES
from app.core.container import build_container
from app.core.models import OcrResult
from app.pages.add_page import (
    compute_image_hash,
    get_or_run_ocr,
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


class _CountingOcrEngine:
    """Cagri sayisini olcen test OCR motoru."""

    def __init__(self, label: str = "easyocr") -> None:
        self.calls = 0
        self.label = label

    def extract(self, image: Image.Image) -> OcrResult:  # noqa: ARG002
        self.calls += 1
        return OcrResult(
            text=f"Okunan metin #{self.calls}",
            confidence=0.92,
            engine=self.label,
            lang="tr+en",
            duration_ms=120.0,
        )


def test_get_or_run_ocr_caches_by_image_hash_and_engine() -> None:
    """Ayni gorsel ve motor icin OCR tekrar calismaz; force/motor degisiminde calisir."""
    buf = BytesIO()
    Image.new("RGB", (200, 100), color=(255, 255, 255)).save(buf, format="PNG")
    img_bytes = buf.getvalue()

    cache: dict[str, OcrResult] = {}
    engine = _CountingOcrEngine("easyocr")

    res1, from_cache1 = get_or_run_ocr(cache, img_bytes, engine_key="easyocr", ocr_service=engine)
    res2, from_cache2 = get_or_run_ocr(cache, img_bytes, engine_key="easyocr", ocr_service=engine)
    assert not from_cache1
    assert from_cache2
    assert res1 == res2
    assert engine.calls == 1
    assert len(compute_image_hash(img_bytes)) == 64

    res3, from_cache3 = get_or_run_ocr(
        cache, img_bytes, engine_key="easyocr", ocr_service=engine, force=True
    )
    assert not from_cache3
    assert engine.calls == 2
    assert res3.text == "Okunan metin #2"

    tess_engine = _CountingOcrEngine("tesseract")
    res4, from_cache4 = get_or_run_ocr(
        cache, img_bytes, engine_key="tesseract", ocr_service=tess_engine
    )
    assert not from_cache4
    assert tess_engine.calls == 1
    assert res4.engine == "tesseract"


def test_add_screenshot_reuses_preview_ocr_and_indexes_edited_text(tmp_path: Path) -> None:
    """Onizleme OCR sonucu verildiginde tekrar OCR calismaz, duzenlenen metin FTS'te bulunur."""
    buf = BytesIO()
    Image.new("RGB", (320, 180), color=(240, 240, 240)).save(buf, format="PNG")
    img_bytes = buf.getvalue()

    container = build_container(
        db_path=tmp_path / "memory.db",
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
        use_real=False,
    )
    preview_ocr = OcrResult(
        text="Ham OCR metni",
        confidence=0.88,
        engine="easyocr",
        lang="tr+en",
        duration_ms=340.0,
    )

    saved = container.items_service.add_screenshot(
        img_bytes,
        filename="kafe.png",
        title="Moda kafe notu",
        user_note="Sessiz calisma alani",
        tags=["kafe"],
        ocr_text_override="Moda filtre kahve 65 TL priz var",
        ocr_result=preview_ocr,
    )
    assert saved.id is not None

    stored_ocr = container.items_service.get_ocr_result(saved.id)
    assert stored_ocr is not None
    assert stored_ocr.text == "Moda filtre kahve 65 TL priz var"
    assert stored_ocr.engine == "easyocr"
    assert stored_ocr.confidence == 0.88

    hits = container.search_engine.search("filtre kahve")
    assert any(h.item.id == saved.id for h in hits)
