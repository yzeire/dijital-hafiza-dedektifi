"""Gercek paraphrase-multilingual-MiniLM-L12-v2 modeli ile entegrasyon testleri (slow)."""

from __future__ import annotations

import os

import numpy as np
import pytest

from app.core.config import EMBEDDING_DIM, MODELS_CACHE_DIR
from app.services.embedding import ModelStatus, SentenceTransformerEmbedder


@pytest.mark.slow
def test_real_minilm_turkish_semantics_and_offline_mode() -> None:
    """Gercek MiniLM 384-D norm=1 uretir, Turkce benzerlik ve cevrimdisi mod dogrulanir."""
    embedder = SentenceTransformerEmbedder(
        cache_dir=MODELS_CACHE_DIR,
        allow_download=True,
    )
    embedder.load(allow_download=True)
    assert embedder.status == ModelStatus.READY
    assert embedder.verify_offline_mode() is True
    assert os.environ.get("HF_HUB_OFFLINE") == "1"

    texts = [
        "Kadıköy'de kahve içilecek sakin kafe önerisi",
        "Moda sahilinde güzel kahve ve restoran mekanı",
        "Veritabanı 3NF normalizasyon ve SQL indeksleme ders notları",
    ]
    vecs = embedder.embed(texts)
    assert vecs.dtype == np.float32
    assert vecs.shape == (3, EMBEDDING_DIM)

    norms = np.linalg.norm(vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4)

    # Ayni metin -> ayni vektor
    repeat_vec = embedder.embed([texts[0]])[0]
    assert np.allclose(vecs[0], repeat_vec, atol=1e-5)

    # Turkce anlamsal yakinlik: kafe/restoran > ders notu
    sim_related = float(np.dot(vecs[0], vecs[1]))
    sim_unrelated = float(np.dot(vecs[0], vecs[2]))
    assert sim_related > sim_unrelated + 0.15, (
        f"Benzer cumle skoru ({sim_related:.3f}) alakasiz skordan ({sim_unrelated:.3f}) "
        "belirgin yuksek olmali."
    )

    # Indirme sonrasi tamamen cevrimdisi yeni ornek ile dogrulama
    offline_embedder = SentenceTransformerEmbedder(
        cache_dir=MODELS_CACHE_DIR,
        allow_download=False,
    )
    assert offline_embedder.status == ModelStatus.READY
    offline_vec = offline_embedder.embed([texts[0]])[0]
    assert np.allclose(vecs[0], offline_vec, atol=1e-5)
