"""OCR on isleme, EasyOCR/Tesseract motorlari ve orkestrasyon servisi."""

from app.services.ocr.easyocr_engine import EasyOcrEngine
from app.services.ocr.preprocess import preprocess_for_ocr
from app.services.ocr.service import OcrService
from app.services.ocr.tesseract_engine import TesseractEngine

__all__ = [
    "EasyOcrEngine",
    "OcrService",
    "TesseractEngine",
    "preprocess_for_ocr",
]
