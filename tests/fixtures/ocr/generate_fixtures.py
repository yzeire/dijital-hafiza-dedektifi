"""Pillow ile %100 sentetik Turkce/Ingilizce OCR test gorselleri uretir."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FIXTURES_DIR = Path(__file__).resolve().parent

FONT_CANDIDATES = (
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


@dataclass(frozen=True)
class SyntheticSample:
    """Sentetik OCR test ornegi tanimi."""

    filename: str
    expected_text: str
    theme: str
    font_size: int
    size: tuple[int, int]


SAMPLES: tuple[SyntheticSample, ...] = (
    SyntheticSample(
        filename="kafe_acik_tema.png",
        expected_text="Kadıköy'de uygun fiyatlı kafe",
        theme="light",
        font_size=34,
        size=(900, 220),
    ),
    SyntheticSample(
        filename="kitap_koyu_tema.png",
        expected_text="Geçen ay arkadaşımın önerdiği kitap listesi",
        theme="dark",
        font_size=32,
        size=(1000, 220),
    ),
    SyntheticSample(
        filename="toplanti_kucuk_punto.png",
        expected_text="Haftalık toplantı notu: Cuma 14:30 SQLite FTS5",
        theme="light",
        font_size=20,
        size=(900, 180),
    ),
    SyntheticSample(
        filename="cok_satirli_not.png",
        expected_text="Moda Sahil Kahve\nFiltre Kahve 85 TL\nSakin çalışma ortamı",
        theme="light",
        font_size=30,
        size=(820, 300),
    ),
    SyntheticSample(
        filename="ingilizce_teknik.png",
        expected_text="Python 3.12 Streamlit local semantic search",
        theme="dark",
        font_size=30,
        size=(960, 220),
    ),
)


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES:
        path = Path(candidate)
        if path.is_file():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def render_sample_image(sample: SyntheticSample) -> Image.Image:
    """Tek bir sentetik ekran goruntusu cizer."""
    bg = (24, 24, 34) if sample.theme == "dark" else (250, 250, 252)
    fg = (242, 244, 248) if sample.theme == "dark" else (24, 24, 36)
    img = Image.new("RGB", sample.size, bg)
    draw = ImageDraw.Draw(img)
    font = _load_font(sample.font_size)
    draw.multiline_text((44, 56), sample.expected_text, fill=fg, font=font, spacing=16)
    return img


def generate_all(output_dir: Path = FIXTURES_DIR) -> list[dict[str, object]]:
    """Tum sentetik ornekleri ve manifest.json dosyasini uretir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, object]] = []
    for sample in SAMPLES:
        img = render_sample_image(sample)
        img.save(output_dir / sample.filename, format="PNG")
        manifest.append(asdict(sample))

    # Bos gorsel (negatif test)
    blank = Image.new("RGB", (640, 240), (255, 255, 255))
    blank.save(output_dir / "bos_gorsel.png", format="PNG")

    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


if __name__ == "__main__":
    items = generate_all()
    print(f"{len(items)} sentetik OCR gorseli uretildi -> {FIXTURES_DIR}")
