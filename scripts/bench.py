"""Performans olcum betigi taslagi (Faz 12'de tam olcumler eklenecek)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def measure_cold_import() -> float:
    """Temel yapilandirma modulunun iceri aktarma suresini milisaniye cinsinden olcer."""
    start = time.perf_counter()
    from app.core import config  # noqa: F401

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return elapsed_ms


def main() -> int:
    """Taslak olcum ciktisini yazdirir."""
    elapsed_ms = measure_cold_import()
    print(f"app.core.config import suresi: {elapsed_ms:.2f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
