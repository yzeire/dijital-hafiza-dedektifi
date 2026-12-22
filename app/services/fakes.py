"""Model veya OCR motoru olmadan UI ve testlerin calismasi icin deterministik sahteler."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from app.core.config import EMBEDDING_DIM
from app.core.exceptions import ValidationError
from app.core.models import OcrResult
from app.core.text import normalize_tr


class FakeOCREngine:
    """Gorsel boyutuna gore deterministik OCR sonucu ureten sahte motor."""

    def __init__(self, fixed_text: str | None = None, confidence: float = 0.92) -> None:
        self._fixed_text = fixed_text
        self._confidence = confidence

    def extract(self, image: Image.Image) -> OcrResult:
        """Gorselden sahte ama deterministik bir OCR sonucu dondurur."""
        if image is None:
            raise ValidationError("Görsel boş olamaz.")
        width, height = image.size
        text = self._fixed_text or f"Örnek ekran görüntüsü metni ({width}x{height})"
        return OcrResult(
            text=text,
            confidence=self._confidence,
            engine="fake",
            lang="tr",
        )


class FakeEmbedder:
    """Metin ozetine (SHA-256) dayali deterministik, L2-normalize float32 vektor uretici."""

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self._dim = dim

    def embed(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Her metin icin birim uzunlukta deterministik float32 vektor matrisi dondurur."""
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)

        vectors = np.empty((len(texts), self._dim), dtype=np.float32)
        for idx, raw_text in enumerate(texts):
            norm_text = normalize_tr(raw_text)
            digest = hashlib.sha256(norm_text.encode("utf-8")).digest()
            seed = int.from_bytes(digest[:8], "little")
            rng = np.random.default_rng(seed)
            vec = rng.standard_normal(self._dim).astype(np.float32)
            norm = float(np.linalg.norm(vec))
            vectors[idx] = vec / norm if norm > 0.0 else vec
        return vectors
