"""app/services/ocr/preprocess.py birim testleri."""

from __future__ import annotations

import io

import pytest
from PIL import Image, ImageStat

from app.core.exceptions import OcrError
from app.services.ocr.preprocess import (
    enhance_contrast_and_sharpen,
    flatten_alpha_to_rgb,
    invert_if_dark,
    is_dark_theme,
    preprocess_for_ocr,
    resize_for_ocr,
    to_grayscale,
    validate_image,
)


def test_flatten_alpha_to_rgb_fills_transparent_background_white() -> None:
    """RGBA seffaf piksel beyaz zemin uzerinde RGB'ye donusmelidir."""
    img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    rgb = flatten_alpha_to_rgb(img)
    assert rgb.mode == "RGB"
    assert rgb.getpixel((0, 0)) == (255, 255, 255)


def test_to_grayscale_returns_l_mode() -> None:
    """Gri tonlama L modunda gorsel dondurmelidir."""
    img = Image.new("RGB", (30, 30), (120, 80, 40))
    gray = to_grayscale(img)
    assert gray.mode == "L"


def test_dark_theme_detection_and_inversion() -> None:
    """Koyu tema tespit edilip acik zemine ters cevrilmelidir."""
    dark = Image.new("L", (100, 100), 25)
    light = Image.new("L", (100, 100), 235)

    assert is_dark_theme(dark) is True
    assert is_dark_theme(light) is False

    inverted_dark, was_inverted = invert_if_dark(dark)
    assert was_inverted is True
    assert float(ImageStat.Stat(inverted_dark).mean[0]) > 200.0

    unchanged_light, was_inverted_light = invert_if_dark(light)
    assert was_inverted_light is False
    assert float(ImageStat.Stat(unchanged_light).mean[0]) > 200.0


def test_resize_for_ocr_scales_down_large_and_up_small() -> None:
    """En uzun kenar >1600 ise kucultulmeli, <600 ise buyutulmelidir."""
    large = Image.new("RGB", (3200, 1600), (255, 255, 255))
    scaled_down = resize_for_ocr(large)
    assert max(scaled_down.size) == 1600
    assert scaled_down.size == (1600, 800)

    small = Image.new("RGB", (300, 150), (255, 255, 255))
    scaled_up = resize_for_ocr(small)
    assert max(scaled_up.size) == 600
    assert scaled_up.size == (600, 300)

    medium = Image.new("RGB", (1000, 500), (255, 255, 255))
    kept = resize_for_ocr(medium)
    assert kept.size == (1000, 500)


def test_enhance_contrast_and_sharpen_preserves_size_and_mode() -> None:
    """Kontrast ve keskinlestirme boyutu ve L modunu korumalidir."""
    gray = Image.new("L", (120, 80), 128)
    out = enhance_contrast_and_sharpen(gray)
    assert out.mode == "L"
    assert out.size == (120, 80)


def test_validate_image_rejects_oversized_and_corrupt_images() -> None:
    """Piksel limiti asimi ve bozuk gorsel OcrError firlatmalidir."""
    huge = Image.new("L", (6000, 5000), 255)
    with pytest.raises(OcrError, match="çözünürlüğü çok yüksek"):
        validate_image(huge, max_pixels=1_000_000)

    with pytest.raises(OcrError):
        validate_image("not_an_image")  # type: ignore[arg-type]

    # Bozuk (kesilmis) PNG verisi
    buf = io.BytesIO()
    Image.new("RGB", (50, 50), (255, 255, 255)).save(buf, format="PNG")
    truncated = io.BytesIO(buf.getvalue()[:30])
    with pytest.raises((OSError, OcrError)):
        with Image.open(truncated) as broken:
            validate_image(broken)


def test_preprocess_for_ocr_end_to_end() -> None:
    """Tum on isleme hatti RGBA koyu temali kucuk gorseli acik gri 600px'e cevirmelidir."""
    dark_rgba = Image.new("RGBA", (200, 100), (15, 15, 20, 255))
    result = preprocess_for_ocr(dark_rgba)
    assert result.mode == "L"
    assert max(result.size) == 600
    assert float(ImageStat.Stat(result).mean[0]) > 200.0
