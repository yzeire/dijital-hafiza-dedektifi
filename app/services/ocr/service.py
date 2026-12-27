"""Birincil + yedek motor orkestrasyonu, zaman asimi ve bos sonuc yonetimi."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from dataclasses import replace

from PIL import Image

from app.core.config import (
    OCR_FALLBACK_CONFIDENCE_THRESHOLD,
    OCR_LOW_CONFIDENCE_THRESHOLD,
    OCR_TIMEOUT_SECONDS,
)
from app.core.contracts import IOCREngine
from app.core.exceptions import OcrError
from app.core.models import OcrResult
from app.services.ocr.preprocess import validate_image

logger = logging.getLogger(__name__)

EMPTY_OCR_WARNING = "Yazılar okunamadı, metni elle girebilirsin."
LOW_CONFIDENCE_WARNING = "Okuma güveni düşük; kaydetmeden önce metni kontrol edin."
TIMEOUT_OCR_WARNING = "OCR işlemi zaman aşımına uğradı, metni elle girebilirsin."


class OcrService:
    """Tercih edilen OCR motorunu calistirir; hata veya dusuk guvende yedek motora gecer."""

    def __init__(
        self,
        primary: IOCREngine,
        fallback: IOCREngine | None = None,
        *,
        timeout_seconds: float = OCR_TIMEOUT_SECONDS,
        fallback_threshold: float = OCR_FALLBACK_CONFIDENCE_THRESHOLD,
        low_confidence_threshold: float = OCR_LOW_CONFIDENCE_THRESHOLD,
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._timeout_seconds = timeout_seconds
        self._fallback_threshold = fallback_threshold
        self._low_confidence_threshold = low_confidence_threshold

    def warm_up_async(self) -> None:
        """Birincil motor destekliyorsa arka planda (bloklamadan) isinmayi baslatir."""
        fn = getattr(self._primary, "warm_up_async", None)
        if callable(fn):
            fn()

    def _run_with_timeout(self, engine: IOCREngine, image: Image.Image) -> OcrResult:
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(engine.extract, image)
        try:
            return future.result(timeout=self._timeout_seconds)
        except FuturesTimeoutError as exc:
            future.cancel()
            raise TimeoutError("ocr_timeout") from exc
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    def _finalize(self, result: OcrResult, elapsed_ms: float) -> OcrResult:
        text = result.text.strip()
        if not text:
            return OcrResult(
                text="",
                confidence=0.0,
                engine=result.engine,
                lang=result.lang,
                duration_ms=round(elapsed_ms, 2),
                low_confidence=True,
                warning=result.warning or EMPTY_OCR_WARNING,
            )
        low_conf = result.confidence < self._low_confidence_threshold
        warning = LOW_CONFIDENCE_WARNING if low_conf else None
        return replace(
            result,
            text=text,
            duration_ms=round(elapsed_ms, 2),
            low_confidence=low_conf,
            warning=warning,
        )

    def extract(self, image: Image.Image) -> OcrResult:
        """Gorseli dogrular, birincil motoru calistirir, gerekirse yedek motora gecer."""
        start = time.perf_counter()
        validate_image(image)

        primary_result: OcrResult | None = None
        primary_timed_out = False

        try:
            primary_result = self._run_with_timeout(self._primary, image)
        except TimeoutError:
            primary_timed_out = True
            logger.warning(
                "Birincil OCR motoru zaman asimina ugradi (%.1f sn).",
                self._timeout_seconds,
            )
        except OcrError as exc:
            logger.warning("Birincil OCR motoru hata verdi: %s", exc.detail or type(exc).__name__)
        except Exception as exc:
            logger.warning("Birincil OCR motorunda beklenmeyen hata: %s", type(exc).__name__)

        needs_fallback = (
            primary_result is None
            or not primary_result.text.strip()
            or primary_result.confidence < self._fallback_threshold
        )

        if not needs_fallback and primary_result is not None:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return self._finalize(primary_result, elapsed_ms)

        fallback_result: OcrResult | None = None
        fallback_timed_out = False
        if self._fallback is not None:
            try:
                fallback_result = self._run_with_timeout(self._fallback, image)
            except TimeoutError:
                fallback_timed_out = True
                logger.warning("Yedek OCR motoru zaman asimina ugradi.")
            except OcrError as exc:
                logger.warning("Yedek OCR motoru hata verdi: %s", exc.detail or type(exc).__name__)
            except Exception as exc:
                logger.warning("Yedek OCR motorunda beklenmeyen hata: %s", type(exc).__name__)

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        chosen = self._pick_best(primary_result, fallback_result)
        if chosen is not None and chosen.text.strip():
            return self._finalize(chosen, elapsed_ms)

        warning = (
            TIMEOUT_OCR_WARNING
            if (primary_timed_out and (self._fallback is None or fallback_timed_out))
            else EMPTY_OCR_WARNING
        )
        engine_name = (
            chosen.engine
            if chosen is not None
            else (primary_result.engine if primary_result is not None else "ocr-service")
        )
        lang_name = (
            chosen.lang
            if chosen is not None
            else (primary_result.lang if primary_result is not None else "tr+en")
        )
        return OcrResult(
            text="",
            confidence=0.0,
            engine=engine_name,
            lang=lang_name,
            duration_ms=round(elapsed_ms, 2),
            low_confidence=True,
            warning=warning,
        )

    @staticmethod
    def _pick_best(primary: OcrResult | None, fallback: OcrResult | None) -> OcrResult | None:
        if primary is None:
            return fallback
        if fallback is None:
            return primary
        primary_has_text = bool(primary.text.strip())
        fallback_has_text = bool(fallback.text.strip())
        if fallback_has_text and not primary_has_text:
            return fallback
        if primary_has_text and not fallback_has_text:
            return primary
        return fallback if fallback.confidence > primary.confidence else primary
