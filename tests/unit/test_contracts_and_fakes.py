"""Veri modelleri, servis sozlesmeleri, hatalar ve sahte uygulamalar icin testler."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import numpy as np
import pytest
from PIL import Image

from app.core.config import EMBEDDING_DIM
from app.core.contracts import IEmbedder, IOCREngine
from app.core.exceptions import (
    ModelNotReadyError,
    OcrError,
    StorageError,
    ValidationError,
)
from app.core.models import MemoryItem, OcrResult, SearchFilters, SearchHit
from app.services.fakes import FakeEmbedder, FakeOCREngine


def test_models_are_frozen() -> None:
    """Veri modelleri degismez (frozen=True) olmalidir."""
    item = MemoryItem(id=1, item_type="note", title="Kafe notu", content_text="Moda kafe")
    with pytest.raises(FrozenInstanceError):
        item.title = "Degisti"  # type: ignore[misc]

    ocr = OcrResult(text="Deneme", confidence=0.9, engine="fake", lang="tr")
    assert ocr.confidence == 0.9

    filters = SearchFilters(types=("note",), tags=("kafe",))
    hit = SearchHit(item=item, score=0.88, semantic=0.9, lexical=0.82, snippet="Moda kafe")
    assert filters.types == ("note",)
    assert hit.score == 0.88


def test_fake_ocr_engine_implements_protocol_and_is_deterministic() -> None:
    """FakeOCREngine IOCREngine sozlesmesini saglamali ve deterministik calismalidir."""
    engine = FakeOCREngine()
    assert isinstance(engine, IOCREngine)

    img = Image.new("RGB", (120, 80), color=(255, 255, 255))
    res1 = engine.extract(img)
    res2 = engine.extract(img)
    assert res1 == res2
    assert "120x80" in res1.text
    assert res1.engine == "fake"


def test_fake_embedder_returns_normalized_float32_matrix() -> None:
    """FakeEmbedder (N, 384) boyutunda, float32 ve L2-normalize vektorler uretmelidir."""
    embedder = FakeEmbedder()
    assert isinstance(embedder, IEmbedder)

    vecs1 = embedder.embed(["Moda'da uygun fiyatlı kafe", "İstanbul sınav notu"])
    vecs2 = embedder.embed(["moda'da uygun fiyatlı kafe", "İSTANBUL sınav notu"])

    assert vecs1.shape == (2, EMBEDDING_DIM)
    assert vecs1.dtype == np.float32
    np.testing.assert_allclose(vecs1, vecs2, atol=1e-6)

    norms = np.linalg.norm(vecs1, axis=1)
    np.testing.assert_allclose(norms, np.ones(2, dtype=np.float32), atol=1e-5)

    empty = embedder.embed([])
    assert empty.shape == (0, EMBEDDING_DIM)
    assert empty.dtype == np.float32


def test_exceptions_expose_turkish_user_message() -> None:
    """Hata siniflari sade Turkce user_message alani tasimalidir."""
    for err_cls in (ValidationError, OcrError, ModelNotReadyError, StorageError):
        err = err_cls()
        assert isinstance(err.user_message, str)
        assert len(err.user_message) > 10
