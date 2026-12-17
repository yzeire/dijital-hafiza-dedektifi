"""Temel yapilandirma sabitlerinin birim testleri."""

from app.core import config


def test_hybrid_weights_sum_to_one() -> None:
    """Anlamsal ve sozcuksel agirliklarin toplami 1.0 olmalidir."""
    total = config.HYBRID_SEMANTIC_WEIGHT + config.HYBRID_LEXICAL_WEIGHT
    assert abs(total - 1.0) < 1e-9


def test_upload_limits_and_extensions() -> None:
    """Yükleme sınırları ve izinli uzantılar güvenlik kurallarıyla uyumlu olmalıdır."""
    assert config.MAX_UPLOAD_BYTES == 10 * 1024 * 1024
    assert {".png", ".jpg", ".jpeg", ".webp"} == config.ALLOWED_IMAGE_EXTENSIONS
    assert config.EMBEDDING_DIM == 384
