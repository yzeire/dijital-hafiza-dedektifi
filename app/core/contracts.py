"""Servis katmani icin Protocol tabanli sozlesmeler."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from app.core.models import OcrResult, SearchFilters, SearchHit


@runtime_checkable
class IOCREngine(Protocol):
    """Gorselden metin cikaran OCR motoru sozlesmesi."""

    def extract(self, image: Image.Image) -> OcrResult:
        """Verilen PIL gorselinden OCR metni ve guven skoru dondurur."""
        ...


@runtime_checkable
class IEmbedder(Protocol):
    """Metinleri L2-normalize float32 vektor matrisine ceviren sozlesme."""

    def embed(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Verilen metin listesini (N, EMBEDDING_DIM) boyutunda float32 matrise cevirir.

        Dondurulen her satir L2-normalize (birim uzunlukta) olmalidir; boylece
        kosinus benzerligi dogrudan matris carpimi ile hesaplanabilir.
        """
        ...


@runtime_checkable
class ISearchEngine(Protocol):
    """Dogal dil sorgusuyla kayitlari arayan motor sozlesmesi."""

    def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        k: int = 10,
    ) -> list[SearchHit]:
        """Sorgu ve filtrelere gore en alakali en fazla k sonucu dondurur."""
        ...
