"""Dosya depolama ve gorsel yukleme guvenlik testleri (6 saldiri senaryosu)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from app.core.exceptions import ValidationError
from app.services import storage


def _make_png_bytes(width: int = 120, height: int = 80) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(45, 42, 94)).save(buf, format="PNG")
    return buf.getvalue()


def test_rejects_fake_extension_executable_disguised_as_png() -> None:
    """1. Sahte uzantili dosya (exe -> png) reddedilmelidir."""
    fake_exe = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 64
    with pytest.raises(ValidationError):
        storage.validate_image(fake_exe, filename="masum.png")


def test_rejects_oversized_11mb_upload() -> None:
    """2. 10 MB ustundeki (11 MB) dosya reddedilmelidir."""
    oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (11 * 1024 * 1024))
    with pytest.raises(ValidationError):
        storage.validate_image(oversized, filename="buyuk.png")


def test_rejects_corrupt_or_truncated_png() -> None:
    """3. Bozuk/kesik PNG dosyasi reddedilmelidir."""
    valid_png = _make_png_bytes()
    corrupt_png = valid_png[:24]
    with pytest.raises(ValidationError):
        storage.validate_image(corrupt_png, filename="bozuk.png")


def test_safe_path_blocks_path_traversal(tmp_path: Path) -> None:
    """4. ../ ve mutlak yol iceren path traversal girisimleri engellenmelidir."""
    uploads = tmp_path / "uploads"
    uploads.mkdir()

    for bad_name in ("../evil.png", "../../etc/passwd", "sub/../../evil.png", "bad\x00.png", ""):
        with pytest.raises(ValidationError):
            storage.safe_path(uploads, bad_name)

    good = storage.safe_path(uploads, "abc123.png")
    assert good.parent == uploads.resolve()


def test_rejects_decompression_bomb_pixel_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """5. Piksel ust sinirini asan gorsel (decompression bomb) reddedilmelidir."""
    png_bytes = _make_png_bytes(width=100, height=100)
    monkeypatch.setattr(storage, "MAX_IMAGE_PIXELS", 5_000)
    with pytest.raises(ValidationError):
        storage.validate_image(png_bytes, filename="bomb.png")


def test_save_image_strips_exif_and_creates_uuid_and_thumb(tmp_path: Path) -> None:
    """6. EXIF/GPS ustverisi temizlenmeli, UUID ad ve 320px kucuk resim uretilmelidir."""
    uploads = tmp_path / "uploads"
    thumbs = tmp_path / "thumbs"

    img = Image.new("RGB", (800, 600), color=(217, 107, 39))
    exif = Image.Exif()
    exif[0x010F] = "GizliKameraModel"  # Make
    buf = BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())

    upload_path, thumb_path = storage.save_image(
        buf.getvalue(),
        filename="../../kullanici_adi.jpg",
        uploads_dir=uploads,
        thumbs_dir=thumbs,
    )
    up = Path(upload_path)
    th = Path(thumb_path)
    assert up.exists() and th.exists()
    assert up.parent == uploads.resolve()
    assert "kullanici_adi" not in up.name

    with Image.open(up) as saved:
        assert len(saved.getexif()) == 0
    with Image.open(th) as thumb:
        assert max(thumb.size) <= 320

    storage.delete_item_files(upload_path, uploads_dir=uploads, thumbs_dir=thumbs)
    assert not up.exists()
    assert not th.exists()
