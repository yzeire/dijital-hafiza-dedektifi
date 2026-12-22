"""Guvenli gorsel dogrulama, EXIF temizligi, UUID adlandirma ve yol korumasi."""

from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    MAX_IMAGE_PIXELS,
    MAX_UPLOAD_BYTES,
    THUMB_MAX_SIZE,
    THUMBS_DIR,
    UPLOADS_DIR,
)
from app.core.exceptions import ValidationError
from app.ui.messages import ERR_INVALID_IMAGE, ERR_PATH_TRAVERSAL

_FORMAT_TO_EXT: dict[str, str] = {
    "PNG": "png",
    "JPEG": "jpg",
    "WEBP": "webp",
}


def safe_path(base_dir: Path, relative_or_name: str) -> Path:
    """Hedef yolun base_dir disina cikmadigini (path traversal) dogrular."""
    if not relative_or_name or "\x00" in relative_or_name:
        raise ValidationError(ERR_PATH_TRAVERSAL)
    base_resolved = base_dir.resolve()
    target = (base_resolved / relative_or_name).resolve()
    if not target.is_relative_to(base_resolved) or target == base_resolved:
        raise ValidationError(ERR_PATH_TRAVERSAL)
    return target


def validate_image(data: bytes, filename: str = "") -> str:
    """Gorsel boyutunu, uzantisini, icerik bicimini ve piksel sinirini dogrular."""
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError(ERR_INVALID_IMAGE)

    if filename:
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_IMAGE_EXTENSIONS:
            raise ValidationError(ERR_INVALID_IMAGE)

    prev_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    try:
        with Image.open(BytesIO(data)) as img:
            fmt = (img.format or "").upper()
            if fmt not in _FORMAT_TO_EXT:
                raise ValidationError(ERR_INVALID_IMAGE)
            if img.width <= 0 or img.height <= 0 or (img.width * img.height) > MAX_IMAGE_PIXELS:
                raise ValidationError(ERR_INVALID_IMAGE)
            img.verify()

        with Image.open(BytesIO(data)) as img2:
            img2.load()
            return fmt
    except ValidationError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ValidationError(ERR_INVALID_IMAGE) from exc
    finally:
        Image.MAX_IMAGE_PIXELS = prev_limit


def _strip_exif_and_orient(img: Image.Image, fmt: str) -> Image.Image:
    """EXIF yonlendirmesini uygular ve tum EXIF/GPS ustverisini temizler."""
    oriented = ImageOps.exif_transpose(img)
    if fmt == "JPEG" and oriented.mode not in ("RGB", "L"):
        oriented = oriented.convert("RGB")
    clean = Image.new(oriented.mode, oriented.size)
    clean.paste(oriented)
    return clean


def save_image(
    data: bytes,
    *,
    filename: str = "",
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
) -> tuple[str, str]:
    """Dogrulanmis gorseli UUID adiyla, EXIF temizlenmis ve 320px kucuk resimle kaydeder."""
    fmt = validate_image(data, filename=filename)
    ext = _FORMAT_TO_EXT[fmt]
    file_name = f"{uuid.uuid4().hex}.{ext}"

    uploads_dir.mkdir(parents=True, exist_ok=True)
    thumbs_dir.mkdir(parents=True, exist_ok=True)

    upload_path = safe_path(uploads_dir, file_name)
    thumb_path = safe_path(thumbs_dir, file_name)

    with Image.open(BytesIO(data)) as img:
        clean_img = _strip_exif_and_orient(img, fmt)
        clean_img.save(upload_path, format=fmt)

        thumb = clean_img.copy()
        thumb.thumbnail(THUMB_MAX_SIZE)
        thumb.save(thumb_path, format=fmt)

    return str(upload_path), str(thumb_path)


def delete_item_files(
    file_path: str | None,
    *,
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
) -> None:
    """Kayda ait gorsel ve kucuk resmi guvenli sekilde diskten siler."""
    if not file_path:
        return
    name = Path(file_path).name
    if not name:
        return
    for directory in (uploads_dir, thumbs_dir):
        try:
            target = safe_path(directory, name)
            target.unlink(missing_ok=True)
        except ValidationError:
            continue
