"""Sentetik OCR seti uzerinde karakter dogrulugu (1 - CER) ve sure olcer."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.contracts import IOCREngine  # noqa: E402
from app.services.ocr import EasyOcrEngine, OcrService, TesseractEngine  # noqa: E402

FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures" / "ocr"


def normalize_for_cer(text: str) -> str:
    """Bosluklari teke indirerek CER karsilastirmasi icin metni normalize eder."""
    return " ".join(text.strip().split())


def levenshtein_distance(a: str, b: str) -> int:
    """Iki metin arasindaki Levenshtein duzenleme mesafesini hesaplar."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        curr = [i]
        for j, ch_b in enumerate(b, start=1):
            cost = 0 if ch_a == ch_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def character_accuracy(expected: str, actual: str) -> float:
    """1 - CER cinsinden 0.0-1.0 arasi karakter dogrulugu dondurur."""
    ref = normalize_for_cer(expected)
    hyp = normalize_for_cer(actual)
    if not ref:
        return 1.0 if not hyp else 0.0
    dist = levenshtein_distance(ref, hyp)
    cer = dist / len(ref)
    return max(0.0, 1.0 - cer)


def evaluate_engine(
    name: str,
    engine: IOCREngine,
    fixtures_dir: Path = FIXTURES_DIR,
) -> dict[str, float]:
    """Verilen motoru manifest.json ornekleri uzerinde degerlendirir."""
    manifest_path = fixtures_dir / "manifest.json"
    samples = json.loads(manifest_path.read_text(encoding="utf-8"))

    accuracies: list[float] = []
    durations: list[float] = []

    print(f"\n=== OCR Degerlendirme: {name} ===")
    for sample in samples:
        img_path = fixtures_dir / str(sample["filename"])
        expected = str(sample["expected_text"])
        with Image.open(img_path) as img:
            start = time.perf_counter()
            result = engine.extract(img)
            elapsed = time.perf_counter() - start
        acc = character_accuracy(expected, result.text)
        accuracies.append(acc)
        durations.append(elapsed)
        print(
            f"  - {sample['filename']:<26} "
            f"dogruluk: {acc * 100:5.1f}% | sure: {elapsed:4.2f} sn | "
            f"guven: {result.confidence * 100:5.1f}% | motor: {result.engine}"
        )

    avg_acc = sum(accuracies) / len(accuracies) if accuracies else 0.0
    avg_sec = sum(durations) / len(durations) if durations else 0.0
    print(
        f"ORTALAMA ({name}): dogruluk = {avg_acc * 100:.1f}% (hedef >= 88.0%) | "
        f"sure = {avg_sec:.2f} sn/gorsel (hedef < 4.00 sn)"
    )
    return {"avg_accuracy": avg_acc, "avg_seconds": avg_sec}


def main() -> int:
    """CLI giris noktasi."""
    parser = argparse.ArgumentParser(description="Sentetik OCR dogruluk ve hiz olcumu.")
    parser.add_argument(
        "--engine",
        choices=("tesseract", "easyocr", "service", "all"),
        default="tesseract",
        help="Degerlendirilecek motor secimi.",
    )
    args = parser.parse_args()

    if args.engine in ("tesseract", "all"):
        evaluate_engine("TesseractEngine", TesseractEngine())
    if args.engine in ("easyocr", "all"):
        easy = EasyOcrEngine()
        easy.warm_up()
        evaluate_engine("EasyOcrEngine", easy)
    if args.engine == "service":
        service = OcrService(primary=TesseractEngine(), fallback=EasyOcrEngine())
        evaluate_engine("OcrService", service)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
