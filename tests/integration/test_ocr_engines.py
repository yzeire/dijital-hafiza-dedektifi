"""Gercek Tesseract ve EasyOCR motorlariyla sentetik set entegrasyon testleri (slow)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from app.services.ocr import OcrService, TesseractEngine
from app.services.ocr.tesseract_engine import find_tesseract_binary
from scripts.ocr_eval import character_accuracy

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "ocr"


@pytest.mark.slow
def test_tesseract_synthetic_accuracy_and_speed() -> None:
    """TesseractEngine sentetik sette >= %88 dogruluk ve < 4 sn/gorsel hedefini tutturmalidir."""
    if not find_tesseract_binary():
        pytest.skip("Tesseract sistemde kurulu degil")

    manifest = json.loads((FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    engine = TesseractEngine()
    accuracies: list[float] = []
    durations_s: list[float] = []

    for sample in manifest:
        with Image.open(FIXTURES_DIR / sample["filename"]) as img:
            result = engine.extract(img)
        accuracies.append(character_accuracy(sample["expected_text"], result.text))
        durations_s.append(result.duration_ms / 1000.0)

    avg_acc = sum(accuracies) / len(accuracies)
    avg_sec = sum(durations_s) / len(durations_s)
    assert avg_acc >= 0.88, f"Ortalama dogruluk hedefin altinda: {avg_acc:.3f}"
    assert avg_sec < 4.0, f"Ortalama sure hedefin ustunde: {avg_sec:.2f} sn"


@pytest.mark.slow
def test_ocr_service_blank_image_returns_empty_warning() -> None:
    """Tamamen bos gorselde OcrService bos metin ve low_confidence=True dondurmelidir."""
    if not find_tesseract_binary():
        pytest.skip("Tesseract sistemde kurulu degil")

    service = OcrService(primary=TesseractEngine(), fallback=None)
    with Image.open(FIXTURES_DIR / "bos_gorsel.png") as img:
        result = service.extract(img)
    assert result.text == ""
    assert result.confidence == 0.0
    assert result.low_confidence is True
    assert result.warning is not None
