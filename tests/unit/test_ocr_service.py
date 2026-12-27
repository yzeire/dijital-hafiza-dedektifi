"""EasyOcrEngine, TesseractEngine ve OcrService birim testleri."""

from __future__ import annotations

import logging
import time
from typing import Any

import pytest
from PIL import Image

from app.core.contracts import IOCREngine
from app.core.exceptions import OcrError
from app.core.models import OcrResult
from app.services.ocr.easyocr_engine import EasyOcrEngine, _order_reading_lines
from app.services.ocr.service import OcrService
from app.services.ocr.tesseract_engine import TesseractEngine, _assemble_text_and_confidence


class _StubEngine:
    def __init__(
        self,
        result: OcrResult | None = None,
        *,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._result = result
        self._error = error
        self._delay = delay
        self.calls = 0

    def extract(self, image: Image.Image) -> OcrResult:
        self.calls += 1
        if self._delay > 0:
            time.sleep(self._delay)
        if self._error is not None:
            raise self._error
        assert self._result is not None
        return self._result


class _FakeEasyReader:
    def __init__(self, detections: list[tuple[Any, str, float]]) -> None:
        self._detections = detections

    def readtext(self, image_array: Any, **kwargs: Any) -> list[tuple[Any, str, float]]:
        return self._detections


def test_engines_satisfy_iocr_protocol() -> None:
    """EasyOcrEngine, TesseractEngine ve OcrService IOCREngine protokolune uymalidir."""
    easy = EasyOcrEngine()
    tess = TesseractEngine()
    service = OcrService(primary=easy, fallback=tess)
    assert isinstance(easy, IOCREngine)
    assert isinstance(tess, IOCREngine)
    assert isinstance(service, IOCREngine)


def test_order_reading_lines_sorts_top_to_bottom_and_left_to_right() -> None:
    """EasyOCR kutulari okuma sirasina dizilmelidir."""
    detections = [
        ([(200, 10), (300, 10), (300, 40), (200, 40)], "kafe", 0.90),
        ([(10, 80), (120, 80), (120, 110), (10, 110)], "ikinci satir", 0.80),
        ([(10, 12), (150, 12), (150, 42), (10, 42)], "Kadikoy", 0.95),
    ]
    lines = _order_reading_lines(detections)
    assert [text for text, _ in lines] == ["Kadikoy kafe", "ikinci satir"]


def test_easyocr_engine_extract_with_fake_reader_and_no_text_in_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """EasyOcrEngine metin ve guven dondurmeli, loglara OCR metnini yazmamalidir."""
    sample_phrase = "ORNEK_OCR_METNI_12345"
    detections = [([(0, 0), (100, 0), (100, 30), (0, 30)], sample_phrase, 0.92)]
    engine = EasyOcrEngine(reader_factory=lambda: _FakeEasyReader(detections), preprocess=False)
    img = Image.new("RGB", (600, 200), (255, 255, 255))

    with caplog.at_level(logging.DEBUG):
        result = engine.extract(img)

    assert result.text == sample_phrase
    assert result.confidence == pytest.approx(0.92, abs=1e-3)
    assert result.engine == "easyocr"
    assert result.low_confidence is False
    assert sample_phrase not in caplog.text


def test_tesseract_missing_binary_raises_clear_turkish_error() -> None:
    """Tesseract ikilisi bulunamazsa anlasilir Turkce OcrError firlatilmalidir."""
    engine = TesseractEngine(tesseract_cmd=r"C:\olmayan\yol\tesseract.exe")
    img = Image.new("RGB", (600, 200), (255, 255, 255))
    with pytest.raises(OcrError, match="Tesseract OCR motoru bulunamadı"):
        engine.extract(img)


def test_tesseract_assemble_text_and_confidence() -> None:
    """image_to_data sozlugunden satir bazli metin ve 0-1 guven hesaplanmalidir."""
    data = {
        "text": ["", "Kadıköy", "kafe", "Not"],
        "conf": ["-1", "90", "80", "70"],
        "block_num": [1, 1, 1, 1],
        "par_num": [1, 1, 1, 1],
        "line_num": [1, 1, 1, 2],
    }
    text, conf = _assemble_text_and_confidence(data)
    assert text == "Kadıköy kafe\nNot"
    assert conf == pytest.approx(0.8, abs=1e-3)


def test_ocr_service_falls_back_on_error_and_low_confidence() -> None:
    """Birincil motor hata veya dusuk guven urettiginde yedek motor devreye girmelidir."""
    img = Image.new("RGB", (640, 200), (255, 255, 255))

    # 1) Birincil hata -> yedek
    primary_err = _StubEngine(error=OcrError("motor hatasi"))
    fallback_ok = _StubEngine(OcrResult("Yedek metin", 0.88, "tesseract", "tur+eng"))
    svc = OcrService(primary=primary_err, fallback=fallback_ok)
    res = svc.extract(img)
    assert res.text == "Yedek metin"
    assert res.engine == "tesseract"
    assert res.low_confidence is False

    # 2) Birincil dusuk guven (< 0.40) -> yedek daha yuksek guven
    primary_low = _StubEngine(OcrResult("zayif", 0.25, "easyocr", "tr+en"))
    fallback_better = _StubEngine(OcrResult("Guclu metin", 0.91, "tesseract", "tur+eng"))
    svc2 = OcrService(primary=primary_low, fallback=fallback_better)
    res2 = svc2.extract(img)
    assert res2.text == "Guclu metin"
    assert res2.confidence == pytest.approx(0.91)


def test_ocr_service_empty_and_timeout_handling() -> None:
    """Bos sonuc ve zaman asiminda bos OcrResult + uyari bayragi donmelidir."""
    img = Image.new("RGB", (640, 200), (255, 255, 255))

    # Bos sonuc
    empty_engine = _StubEngine(OcrResult("", 0.0, "easyocr", "tr+en"))
    svc_empty = OcrService(primary=empty_engine, fallback=empty_engine)
    res_empty = svc_empty.extract(img)
    assert res_empty.text == ""
    assert res_empty.confidence == 0.0
    assert res_empty.low_confidence is True
    assert res_empty.warning is not None

    # Zaman asimi
    slow_engine = _StubEngine(OcrResult("gec", 0.9, "easyocr", "tr+en"), delay=0.5)
    svc_timeout = OcrService(primary=slow_engine, fallback=None, timeout_seconds=0.05)
    res_timeout = svc_timeout.extract(img)
    assert res_timeout.text == ""
    assert res_timeout.low_confidence is True
    assert "zaman aşımına" in (res_timeout.warning or "")
