"""Tesseract 5 (pytesseract) tabanli yedek OCR motoru (tur + eng)."""

from __future__ import annotations

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any

from PIL import Image

from app.core.config import OCR_LOW_CONFIDENCE_THRESHOLD, TESSERACT_LANGS
from app.core.exceptions import OcrError
from app.core.models import OcrResult
from app.services.ocr.preprocess import preprocess_for_ocr

logger = logging.getLogger(__name__)


def find_tesseract_binary() -> str | None:
    """Tesseract calistirilabilir dosyasini PATH veya standart Windows konumunda arar."""
    found = shutil.which("tesseract")
    if found:
        return found
    win_default = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if win_default.is_file():
        return str(win_default)
    return None


def _resolve_tessdata_prefix() -> str | None:
    """Kullanici tessdata dizini mevcutsa yolunu dondurur."""
    if os.environ.get("TESSDATA_PREFIX"):
        return os.environ["TESSDATA_PREFIX"]
    user_tessdata = Path.home() / "AppData" / "Local" / "Tesseract-OCR" / "tessdata"
    if user_tessdata.is_dir():
        return str(user_tessdata)
    return None


def _assemble_text_and_confidence(data: dict[str, list[Any]]) -> tuple[str, float]:
    """pytesseract image_to_data sozlugunden satir bazli metin ve 0-1 guven uretir."""
    texts = data.get("text", [])
    confs = data.get("conf", [])
    block_nums = data.get("block_num", [0] * len(texts))
    par_nums = data.get("par_num", [0] * len(texts))
    line_nums = data.get("line_num", [0] * len(texts))

    lines_map: dict[tuple[int, int, int], list[str]] = {}
    valid_confs: list[float] = []

    for idx, raw_word in enumerate(texts):
        word = str(raw_word).strip()
        if not word:
            continue
        key = (int(block_nums[idx]), int(par_nums[idx]), int(line_nums[idx]))
        lines_map.setdefault(key, []).append(word)
        try:
            conf_val = float(confs[idx])
        except (TypeError, ValueError):
            conf_val = -1.0
        if conf_val >= 0.0:
            valid_confs.append(max(0.0, min(1.0, conf_val / 100.0)))

    if not lines_map:
        return "", 0.0

    assembled = "\n".join(" ".join(words) for words in lines_map.values()).strip()
    confidence = round(sum(valid_confs) / len(valid_confs), 4) if valid_confs else 0.0
    return assembled, confidence


class TesseractEngine:
    """IOCREngine sozlesmesini uygulayan Tesseract sarmalayicisi."""

    def __init__(
        self,
        lang: str = TESSERACT_LANGS,
        *,
        tesseract_cmd: str | None = None,
        preprocess: bool = True,
    ) -> None:
        self._lang = lang
        self._tesseract_cmd = tesseract_cmd
        self._preprocess = preprocess

    def _resolve_binary(self) -> str:
        binary = self._tesseract_cmd or find_tesseract_binary()
        if not binary or not Path(binary).is_file():
            raise OcrError(
                user_message=(
                    "Tesseract OCR motoru bulunamadı. Lütfen Tesseract 5 (tur+eng) kurun "
                    "veya metni elle girin."
                ),
                detail="tesseract_not_found",
            )
        return binary

    def extract(self, image: Image.Image) -> OcrResult:
        """Verilen PIL gorselinden Tesseract ile metin ve guven skoru cikarir."""
        start = time.perf_counter()
        binary = self._resolve_binary()
        prepared = preprocess_for_ocr(image) if self._preprocess else image

        try:
            import pytesseract
        except ImportError as exc:
            raise OcrError(
                user_message="pytesseract paketi kurulu değil.",
                detail="pytesseract_not_installed",
            ) from exc

        pytesseract.pytesseract.tesseract_cmd = binary
        tessdata_prefix = _resolve_tessdata_prefix()
        if tessdata_prefix and not os.environ.get("TESSDATA_PREFIX"):
            os.environ["TESSDATA_PREFIX"] = tessdata_prefix
        config_args = "--psm 6"

        try:
            data = pytesseract.image_to_data(
                prepared,
                lang=self._lang,
                config=config_args,
                output_type=pytesseract.Output.DICT,
            )
        except Exception as exc:
            logger.warning("Tesseract calistirma hatasi: %s", type(exc).__name__)
            raise OcrError(
                user_message="Yazılar okunamadı, metni elle girebilirsin.",
                detail=f"tesseract_failed:{type(exc).__name__}",
            ) from exc

        text, confidence = _assemble_text_and_confidence(data)
        duration_ms = (time.perf_counter() - start) * 1000.0

        if not text:
            logger.info("OCR tamamlandi: engine=tesseract duration_ms=%.1f empty=true", duration_ms)
            return OcrResult(
                text="",
                confidence=0.0,
                engine="tesseract",
                lang=self._lang,
                duration_ms=round(duration_ms, 2),
                low_confidence=True,
                warning="Yazılar okunamadı, metni elle girebilirsin.",
            )

        low_conf = confidence < OCR_LOW_CONFIDENCE_THRESHOLD
        warning = "Okuma güveni düşük; kaydetmeden önce metni kontrol edin." if low_conf else None
        logger.info(
            "OCR tamamlandi: engine=tesseract duration_ms=%.1f confidence=%.3f",
            duration_ms,
            confidence,
        )
        return OcrResult(
            text=text,
            confidence=confidence,
            engine="tesseract",
            lang=self._lang,
            duration_ms=round(duration_ms, 2),
            low_confidence=low_conf,
            warning=warning,
        )
