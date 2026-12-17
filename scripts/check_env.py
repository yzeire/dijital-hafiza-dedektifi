"""Gelistirme ortami dogrulama betigi (Python, SQLite FTS5, Tesseract, model onbellegi)."""

from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess  # noqa: S404
import sys
from pathlib import Path

REQUIRED_PYTHON = (3, 12)
REQUIRED_TESSERACT_LANGS = ("tur", "eng")
MODEL_DIR_FRAGMENT = "paraphrase-multilingual-MiniLM-L12-v2"


def check_python_version() -> tuple[bool, str]:
    """Python 3.12+ surumunu kontrol eder."""
    current = sys.version_info[:3]
    version_str = f"{current[0]}.{current[1]}.{current[2]}"
    if sys.version_info >= REQUIRED_PYTHON:
        return True, f"Python {version_str} (gereken: >= 3.12)"
    return False, f"Python {version_str} bulundu; Python 3.12 veya uzeri kurulu olmali."


def check_sqlite_fts5() -> tuple[bool, str]:
    """SQLite surumunu ve FTS5 derleme destegini kontrol eder."""
    sqlite_ver = sqlite3.sqlite_version
    conn = sqlite3.connect(":memory:")
    try:
        rows = conn.execute("PRAGMA compile_options").fetchall()
        options = {row[0] for row in rows}
    finally:
        conn.close()

    if "ENABLE_FTS5" in options:
        return True, f"SQLite {sqlite_ver} (FTS5 etkin)"
    return False, f"SQLite {sqlite_ver} bulundu ancak FTS5 destegi (ENABLE_FTS5) yok."


def _find_tesseract_binary() -> str | None:
    """Tesseract calistirilabilir dosyasini PATH veya standart Windows konumunda arar."""
    found = shutil.which("tesseract")
    if found:
        return found
    win_default = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if win_default.is_file():
        return str(win_default)
    return None


def check_tesseract() -> tuple[bool, str]:
    """Tesseract kurulumunu ve tur/eng dil paketlerini kontrol eder."""
    binary = _find_tesseract_binary()
    if not binary:
        return (
            False,
            "Tesseract bulunamadi. Tesseract 5 (tur + eng dil paketleri) kurulup PATH'e eklenmeli.",
        )

    env = os.environ.copy()
    if "TESSDATA_PREFIX" not in env:
        user_tessdata = Path.home() / "AppData" / "Local" / "Tesseract-OCR" / "tessdata"
        if user_tessdata.is_dir():
            env["TESSDATA_PREFIX"] = str(user_tessdata)

    try:
        result = subprocess.run(  # noqa: S603
            [binary, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
            env=env,
        )
    except OSError as exc:
        return False, f"Tesseract calistirilamadi: {exc}"

    output = f"{result.stdout}\n{result.stderr}"
    langs = {line.strip() for line in output.splitlines() if line.strip()}
    missing = [lang for lang in REQUIRED_TESSERACT_LANGS if lang not in langs]
    if missing:
        return (
            False,
            f"Tesseract bulundu ({binary}) ancak eksik dil paketleri var: {', '.join(missing)}.",
        )
    return True, f"Tesseract hazir ({binary}; diller: tur, eng)"


def check_model_cache() -> tuple[bool, str]:
    """Yerel embedding modeli onbelleginin durumunu raporlar."""
    project_root = Path(__file__).resolve().parents[1]
    candidate_dirs = [
        project_root / "models_cache",
        Path.home() / ".cache" / "huggingface" / "hub",
        Path(os.environ["HF_HOME"]) / "hub" if "HF_HOME" in os.environ else None,
    ]
    for directory in candidate_dirs:
        if directory and directory.exists():
            matches = list(directory.glob(f"*{MODEL_DIR_FRAGMENT}*"))
            if matches:
                return True, f"Model onbellegi hazir ({matches[0].name})"
    return (
        True,
        "Model onbellegi henuz bos (Faz 08'de ilk indirme yapilacak; sonra cevrimdisi).",
    )


def main() -> int:
    """Tum ortam kontrollerini calistirir ve sonucu yazdirir."""
    checks = [
        ("Python", check_python_version()),
        ("SQLite FTS5", check_sqlite_fts5()),
        ("Tesseract OCR", check_tesseract()),
        ("Model Onbellegi", check_model_cache()),
    ]
    all_ok = True
    print("Dijital Hafiza Dedektifi — Ortam Kontrolu")
    print("-" * 44)
    for label, (ok, message) in checks:
        icon = "✅" if ok else "❌"
        print(f"{icon} {label}: {message}")
        if not ok:
            all_ok = False
    print("-" * 44)
    if all_ok:
        print("✅ Tum ortam kontrolleri basarili.")
        return 0
    print("❌ Bazi kontroller basarisiz. Lutfen yukaridaki adimlari tamamlayin.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
