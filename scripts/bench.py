"""Performans olcum betigi: soguk acilis, 500 kayitta hibrit ve TF-IDF arama (Faz 09 & 12)."""

from __future__ import annotations

import argparse
import statistics
import sys
import tempfile
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import MODELS_CACHE_DIR  # noqa: E402
from app.core.models import SearchFilters  # noqa: E402
from app.services.embedding import SentenceTransformerEmbedder, is_model_cached  # noqa: E402
from app.services.fakes import FakeEmbedder  # noqa: E402
from app.services.search import HybridSearchEngine, TfidfSearchEngine  # noqa: E402
from scripts.reindex_all import reindex_all  # noqa: E402
from scripts.seed_synthetic import seed_synthetic  # noqa: E402

SAMPLE_QUERIES: tuple[str, ...] = (
    "geçen ay arkadaşımın önerdiği uygun fiyatlı kafe",
    "veritabanı 3NF normalizasyon notu",
    "Python Protocol frozen dataclass rehberi",
    "Beşiktaş kütüphane çalışma saatleri",
    "ev yapımı kırmızı mercimek çorbası tarifi",
    "öğrencilere filtre kahve sakin mekan",
    "sınav dönemi sessiz çalışma alanı",
    "katmanlar arası sözleşme yazılım mimarisi",
    "akşam yemeği kimyonlu çorba",
    "hafta içi açık kütüphane",
)


def measure_cold_import() -> float:
    """Temel yapilandirma modulunun iceri aktarma suresini milisaniye cinsinden olcer."""
    start = time.perf_counter()
    from app.core import config  # noqa: F401

    return (time.perf_counter() - start) * 1000.0


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def benchmark_search(
    *,
    count: int = 500,
    runs: int = 30,
    use_real_embedder: bool = True,
    db_path: Path | None = None,
) -> dict[str, float | str | int]:
    """N sentetik kayit uzerinde hibrit ve TF-IDF arama p50/p95 surelerini (ms) olcer."""
    with tempfile.TemporaryDirectory(prefix="dhd_bench_") as tmp_dir:
        target_db = db_path or (Path(tmp_dir) / "bench.db")
        created_tmp = db_path is None
        if created_tmp:
            seed_synthetic(count=count, db_path=target_db)

        real_ready = use_real_embedder and is_model_cached(cache_dir=MODELS_CACHE_DIR)
        if real_ready:
            embedder = SentenceTransformerEmbedder(
                cache_dir=MODELS_CACHE_DIR,
                allow_download=False,
            )
            embedder.load(allow_download=False)
            model_name = "MiniLM (gercek)"
        else:
            embedder = FakeEmbedder()
            model_name = "FakeEmbedder"

        if created_tmp:
            # 500 kaydi hizli indekslemek icin gercek modelle de olsa tek sefer batch reindex
            reindex_all(db_path=target_db, embedder=embedder)

        hybrid = HybridSearchEngine(db_path=target_db, embedder=embedder)
        tfidf = TfidfSearchEngine(db_path=target_db)

        # Isinma (vektor matrisi ve TF-IDF tembel yukleme)
        hybrid.search(SAMPLE_QUERIES[0], k=10)
        tfidf.search(SAMPLE_QUERIES[0], k=10)

        hybrid_ms: list[float] = []
        tfidf_ms: list[float] = []
        filtered_ms: list[float] = []
        sample_filter = SearchFilters(types=("note", "screenshot"), tags=("kafe",))

        for i in range(runs):
            q = SAMPLE_QUERIES[i % len(SAMPLE_QUERIES)]

            t0 = time.perf_counter()
            hybrid.search(q, k=10)
            hybrid_ms.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            tfidf.search(q, k=10)
            tfidf_ms.append((time.perf_counter() - t1) * 1000.0)

            t2 = time.perf_counter()
            hybrid.search(q, filters=sample_filter, k=10)
            filtered_ms.append((time.perf_counter() - t2) * 1000.0)

        return {
            "count": count,
            "runs": runs,
            "embedder": model_name,
            "hybrid_p50_ms": round(statistics.median(hybrid_ms), 2),
            "hybrid_p95_ms": round(_percentile(hybrid_ms, 95), 2),
            "tfidf_p50_ms": round(statistics.median(tfidf_ms), 2),
            "tfidf_p95_ms": round(_percentile(tfidf_ms, 95), 2),
            "filtered_p50_ms": round(statistics.median(filtered_ms), 2),
            "filtered_p95_ms": round(_percentile(filtered_ms, 95), 2),
        }


def main() -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(description="Dijital Hafiza Dedektifi performans olcumleri.")
    parser.add_argument("--count", type=int, default=500, help="Sentetik kayit sayisi")
    parser.add_argument("--runs", type=int, default=30, help="Olcum sorgu tekrar sayisi")
    parser.add_argument("--db-path", type=Path, default=None, help="Mevcut indekslenmis DB yolu")
    parser.add_argument("--use-fake", action="store_true", help="FakeEmbedder ile olc")
    args = parser.parse_args()

    cold_ms = measure_cold_import()
    print(f"app.core.config import suresi: {cold_ms:.2f} ms")

    res = benchmark_search(
        count=args.count,
        runs=args.runs,
        use_real_embedder=not args.use_fake,
        db_path=args.db_path,
    )
    print(f"Kayit sayisi : {res['count']} · Tekrar: {res['runs']} · Embedder: {res['embedder']}")
    print(
        f"Hibrit arama : p50={res['hybrid_p50_ms']} ms · p95={res['hybrid_p95_ms']} ms "
        "(butce < 500 ms)"
    )
    print(
        f"TF-IDF yedek : p50={res['tfidf_p50_ms']} ms · p95={res['tfidf_p95_ms']} ms "
        "(butce < 250 ms)"
    )
    print(f"Filtreli hib : p50={res['filtered_p50_ms']} ms · p95={res['filtered_p95_ms']} ms")

    ok = float(res["hybrid_p95_ms"]) < 500.0 and float(res["tfidf_p95_ms"]) < 250.0
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
