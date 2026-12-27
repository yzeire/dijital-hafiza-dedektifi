"""EasyOCR tabanli birincil OCR motoru (tr + en, CPU, tembel yukleme)."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np
from PIL import Image

from app.core.config import (
    MODELS_CACHE_DIR,
    OCR_LANGUAGES,
    OCR_LOW_CONFIDENCE_THRESHOLD,
)
from app.core.exceptions import OcrError
from app.core.models import OcrResult
from app.services.ocr.preprocess import preprocess_for_ocr

logger = logging.getLogger(__name__)


def _order_reading_lines(detections: list[tuple[Any, str, float]]) -> list[tuple[str, float]]:
    """EasyOCR kutularini yukaridan asagiya satir, satir icinde soldan saga siralar."""
    if not detections:
        return []

    parsed: list[tuple[float, float, float, str, float]] = []
    for bbox, text, conf in detections:
        cleaned = str(text).strip()
        if not cleaned:
            continue
        xs = [float(pt[0]) for pt in bbox]
        ys = [float(pt[1]) for pt in bbox]
        y_center = (min(ys) + max(ys)) / 2.0
        x_left = min(xs)
        height = max(1.0, max(ys) - min(ys))
        parsed.append((y_center, x_left, height, cleaned, max(0.0, min(1.0, float(conf)))))

    if not parsed:
        return []

    parsed.sort(key=lambda item: (item[0], item[1]))
    lines: list[list[tuple[float, float, float, str, float]]] = []
    for entry in parsed:
        y_center, _x_left, height, _text, _conf = entry
        if not lines:
            lines.append([entry])
            continue
        last_line = lines[-1]
        avg_y = sum(item[0] for item in last_line) / len(last_line)
        avg_h = sum(item[2] for item in last_line) / len(last_line)
        if abs(y_center - avg_y) <= max(10.0, avg_h * 0.6):
            last_line.append(entry)
        else:
            lines.append([entry])

    ordered_lines: list[tuple[str, float]] = []
    for line in lines:
        line.sort(key=lambda item: item[1])
        line_text = " ".join(item[3] for item in line)
        line_conf = sum(item[4] for item in line) / len(line)
        ordered_lines.append((line_text, line_conf))
    return ordered_lines


class EasyOcrEngine:
    """IOCREngine sozlesmesini uygulayan EasyOCR sarmalayicisi."""

    def __init__(
        self,
        languages: tuple[str, ...] = OCR_LANGUAGES,
        *,
        model_storage_directory: str | None = None,
        reader_factory: Callable[[], Any] | None = None,
        preprocess: bool = True,
    ) -> None:
        self._languages = list(languages)
        self._lang_label = "+".join(languages)
        self._model_dir = model_storage_directory or str(MODELS_CACHE_DIR / "easyocr")
        self._reader_factory = reader_factory
        self._preprocess = preprocess
        self._reader: Any | None = None
        self._reader_lock = threading.Lock()
        self._warmup_thread: threading.Thread | None = None

    @property
    def is_warmed_up(self) -> bool:
        """EasyOCR okuyucusunun bellekte hazir olup olmadigini dondurur."""
        return self._reader is not None

    def _get_reader(self) -> Any:
        if self._reader is not None:
            return self._reader
        with self._reader_lock:
            if self._reader is None:
                if self._reader_factory is not None:
                    self._reader = self._reader_factory()
                else:
                    try:
                        import easyocr
                    except ImportError as exc:
                        raise OcrError(
                            user_message="EasyOCR kütüphanesi kurulu değil.",
                            detail="easyocr_not_installed",
                        ) from exc
                    self._reader = easyocr.Reader(
                        self._languages,
                        gpu=False,
                        model_storage_directory=self._model_dir,
                        verbose=False,
                    )
        return self._reader

    def warm_up(self) -> None:
        """Ilk OCR cagrisindaki gecikmeyi azaltmak icin okuyucuyu onceden yukler."""
        self._get_reader()

    def warm_up_async(self) -> threading.Thread | None:
        """EasyOCR okuyucusunu arayuzu bloklamadan arka plan is parcaciginda isitir."""
        if self._reader is not None:
            return None
        if self._warmup_thread is not None and self._warmup_thread.is_alive():
            return self._warmup_thread

        def _worker() -> None:
            try:
                self._get_reader()
            except Exception as exc:
                logger.debug("EasyOCR arka plan isinma atlandi: %s", type(exc).__name__)

        thread = threading.Thread(target=_worker, name="easyocr-warmup", daemon=True)
        self._warmup_thread = thread
        thread.start()
        return thread

    def extract(self, image: Image.Image) -> OcrResult:
        """Verilen PIL gorselinden EasyOCR ile metin ve guven skoru cikarir."""
        start = time.perf_counter()
        prepared = preprocess_for_ocr(image) if self._preprocess else image
        rgb_array = np.asarray(prepared.convert("RGB"))

        try:
            reader = self._get_reader()
            raw_results = reader.readtext(rgb_array, detail=1, paragraph=False)
        except OcrError:
            raise
        except Exception as exc:
            logger.warning("EasyOCR calistirma hatasi: %s", type(exc).__name__)
            raise OcrError(
                user_message="Yazılar okunamadı, metni elle girebilirsin.",
                detail=f"easyocr_failed:{type(exc).__name__}",
            ) from exc

        ordered = _order_reading_lines(list(raw_results))
        duration_ms = (time.perf_counter() - start) * 1000.0

        if not ordered:
            logger.info("OCR tamamlandi: engine=easyocr duration_ms=%.1f empty=true", duration_ms)
            return OcrResult(
                text="",
                confidence=0.0,
                engine="easyocr",
                lang=self._lang_label,
                duration_ms=round(duration_ms, 2),
                low_confidence=True,
                warning="Yazılar okunamadı, metni elle girebilirsin.",
            )

        text = "\n".join(line_text for line_text, _ in ordered).strip()
        confidence = round(sum(conf for _, conf in ordered) / len(ordered), 4)
        low_conf = confidence < OCR_LOW_CONFIDENCE_THRESHOLD
        warning = "Okuma güveni düşük; kaydetmeden önce metni kontrol edin." if low_conf else None
        logger.info(
            "OCR tamamlandi: engine=easyocr duration_ms=%.1f confidence=%.3f",
            duration_ms,
            confidence,
        )
        return OcrResult(
            text=text,
            confidence=confidence,
            engine="easyocr",
            lang=self._lang_label,
            duration_ms=round(duration_ms, 2),
            low_confidence=low_conf,
            warning=warning,
        )
