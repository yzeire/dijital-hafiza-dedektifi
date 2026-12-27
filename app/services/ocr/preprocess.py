"""OCR oncesi gorsel dogrulama ve saf (pure) on isleme fonksiyonlari."""

from __future__ import annotations

from PIL import Image, ImageFilter, ImageOps, ImageStat

from app.core.config import (
    MAX_IMAGE_PIXELS,
    OCR_DARK_THEME_THRESHOLD,
    OCR_MAX_LONG_EDGE,
    OCR_MIN_LONG_EDGE,
)
from app.core.exceptions import OcrError


def validate_image(image: Image.Image, max_pixels: int = MAX_IMAGE_PIXELS) -> Image.Image:
    """Gorselin bozuk olmadigini ve piksel sinirini asmadigini dogrular."""
    if not isinstance(image, Image.Image):
        raise OcrError(
            user_message="Görsel okunamadı. Lütfen geçerli bir PNG, JPG veya WEBP dosyası seçin.",
            detail="invalid_image_type",
        )
    width, height = image.size
    if width <= 0 or height <= 0:
        raise OcrError(
            user_message="Görsel boyutları geçersiz. Lütfen başka bir görsel deneyin.",
            detail="zero_dimension_image",
        )
    if width * height > max_pixels:
        raise OcrError(
            user_message=(
                "Görsel çözünürlüğü çok yüksek olduğu için işlenemedi. "
                "Lütfen daha küçük bir görsel yükleyin."
            ),
            detail=f"pixel_limit_exceeded:{width}x{height}",
        )
    try:
        image.load()
    except Exception as exc:
        raise OcrError(
            user_message="Görsel dosyası bozuk veya eksik görünüyor.",
            detail=f"corrupt_image:{type(exc).__name__}",
        ) from exc
    return image


def flatten_alpha_to_rgb(image: Image.Image) -> Image.Image:
    """Alfa kanali veya palet iceren gorselleri beyaz zemin uzerinde temiz RGB'ye cevirir."""
    if image.mode == "RGB":
        return image.copy()
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        return background
    return image.convert("RGB")


def to_grayscale(image: Image.Image) -> Image.Image:
    """RGB gorseli gri tonlamaya (L) cevirir."""
    if image.mode == "L":
        return image.copy()
    return image.convert("L")


def is_dark_theme(gray: Image.Image, threshold: float = OCR_DARK_THEME_THRESHOLD) -> bool:
    """Gri gorselin ortalama parlakligina gore koyu tema olup olmadigini belirler."""
    sample = gray if gray.mode == "L" else gray.convert("L")
    mean_brightness = float(ImageStat.Stat(sample).mean[0])
    return mean_brightness < threshold


def invert_if_dark(
    gray: Image.Image,
    threshold: float = OCR_DARK_THEME_THRESHOLD,
) -> tuple[Image.Image, bool]:
    """Koyu tema tespit edilirse gorseli ters cevirir (acik zemin + koyu yazi)."""
    sample = gray if gray.mode == "L" else gray.convert("L")
    if is_dark_theme(sample, threshold=threshold):
        return ImageOps.invert(sample), True
    return sample.copy(), False


def resize_for_ocr(
    image: Image.Image,
    min_edge: int = OCR_MIN_LONG_EDGE,
    max_edge: int = OCR_MAX_LONG_EDGE,
) -> Image.Image:
    """En uzun kenari [min_edge, max_edge] araligina orantili olarak olcekler."""
    width, height = image.size
    long_edge = max(width, height)
    if long_edge > max_edge:
        scale = max_edge / long_edge
    elif long_edge < min_edge:
        scale = min_edge / long_edge
    else:
        return image.copy()

    new_width = max(1, round(width * scale))
    new_height = max(1, round(height * scale))
    resample = Image.Resampling.BILINEAR if scale < 0.5 else Image.Resampling.BICUBIC
    return image.resize((new_width, new_height), resample)


def enhance_contrast_and_sharpen(gray: Image.Image) -> Image.Image:
    """Otomatik kontrast ve hafif keskinlestirme uygular."""
    sample = gray if gray.mode == "L" else gray.convert("L")
    contrasted = ImageOps.autocontrast(sample, cutoff=1)
    return contrasted.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=3))


def preprocess_for_ocr(
    image: Image.Image,
    *,
    min_edge: int = OCR_MIN_LONG_EDGE,
    max_edge: int = OCR_MAX_LONG_EDGE,
    dark_threshold: float = OCR_DARK_THEME_THRESHOLD,
) -> Image.Image:
    """Gorseli bellekte OCR icin hazirlar (gecici dosya olusturmaz).

    Alfa kanali yoksa once tek kanalli gri tonlamaya gecerek olcekleme maliyetini azaltir.
    """
    validated = validate_image(image)
    has_alpha = validated.mode in ("RGBA", "LA") or (
        validated.mode == "P" and "transparency" in validated.info
    )
    if has_alpha:
        gray = flatten_alpha_to_rgb(validated).convert("L")
    elif validated.mode == "L":
        gray = validated
    else:
        gray = validated.convert("L")

    width, height = gray.size
    long_edge = max(width, height)
    if long_edge > max_edge or long_edge < min_edge:
        resized = resize_for_ocr(gray, min_edge=min_edge, max_edge=max_edge)
    else:
        resized = gray

    normalized = (
        ImageOps.invert(resized) if is_dark_theme(resized, threshold=dark_threshold) else resized
    )
    return enhance_contrast_and_sharpen(normalized)
