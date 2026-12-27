"""Performans olcum betigi: soguk acilis, 500/2000 olcek, OCR, RSS ve cProfile (Faz 12)."""

from __future__ import annotations

import argparse
import cProfile
import ctypes
import json
import pstats
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import EMBEDDING_DIM, MODELS_CACHE_DIR  # noqa: E402
from app.core.models import SearchFilters  # noqa: E402
from app.db.connection import db_session  # noqa: E402
from app.services.embedding import SentenceTransformerEmbedder, is_model_cached  # noqa: E402
from app.services.fakes import FakeEmbedder  # noqa: E402
from app.services.ocr.preprocess import preprocess_for_ocr  # noqa: E402
from app.services.ocr.tesseract_engine import TesseractEngine, find_tesseract_binary  # noqa: E402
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

OCR_FIXTURES_DIR: Path = PROJECT_ROOT / "tests" / "fixtures" / "ocr"


def get_process_rss_mb() -> float:
    """Mevcut surecin bellek kullanimini (RSS, MB) ek bagimlilik olmadan olcer."""
    if sys.platform == "win32":

        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
        get_current_process = ctypes.windll.kernel32.GetCurrentProcess
        get_current_process.restype = ctypes.c_void_p
        get_mem_info = ctypes.windll.psapi.GetProcessMemoryInfo
        get_mem_info.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_ProcessMemoryCounters),
            ctypes.c_ulong,
        ]
        get_mem_info.restype = ctypes.c_bool
        handle = get_current_process()
        ok = get_mem_info(handle, ctypes.byref(counters), counters.cb)
        if ok:
            return round(counters.WorkingSetSize / (1024.0 * 1024.0), 2)
        return 0.0

    import resource

    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return round(usage / (1024.0 * 1024.0), 2)
    return round(usage / 1024.0, 2)


def measure_cold_import() -> float:
    """Temel yapilandirma modulunun iceri aktarma suresini milisaniye cinsinden olcer."""
    start = time.perf_counter()
    from app.core import config  # noqa: F401

    return (time.perf_counter() - start) * 1000.0


def measure_cold_startup_ms() -> dict[str, float]:
    """Temiz Python alt surecinde modelsiz uygulama acilis suresini (ms) olcer."""
    with tempfile.TemporaryDirectory(prefix="dhd_cold_") as tmp_dir:
        db_file = Path(tmp_dir) / "cold.db"
        code = (
            "import json, sys, time; "
            f"sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
            "t0 = time.perf_counter(); "
            "from app.core import config; "
            "t1 = time.perf_counter(); "
            "from app.core.container import build_container; "
            f"build_container(db_path={str(db_file)!r}, use_real=False); "
            "t2 = time.perf_counter(); "
            "print(json.dumps({'config_ms': round((t1-t0)*1000, 2), "
            "'startup_ms': round((t2-t0)*1000, 2)}))"
        )
        proc = subprocess.run(  # noqa: S603
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        return {
            "config_import_ms": float(data["config_ms"]),
            "cold_startup_ms": float(data["startup_ms"]),
        }


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def benchmark_first_search_with_model(db_path: Path) -> float | None:
    """Model onbellekte hazirsa ilk hibrit arama (model yukleme dahil) suresini (ms) olcer."""
    if not is_model_cached(cache_dir=MODELS_CACHE_DIR):
        return None
    t0 = time.perf_counter()
    embedder = SentenceTransformerEmbedder(cache_dir=MODELS_CACHE_DIR, allow_download=False)
    engine = HybridSearchEngine(db_path=db_path, embedder=embedder)
    engine.search(SAMPLE_QUERIES[0], k=10)
    return round((time.perf_counter() - t0) * 1000.0, 2)


def benchmark_ocr() -> dict[str, Any]:
    """Sentetik OCR setinde on isleme ve mevcutsa Tesseract ortalama suresini olcer."""
    manifest_path = OCR_FIXTURES_DIR / "manifest.json"
    if not manifest_path.exists():
        return {"images": 0, "preprocess_avg_ms": 0.0, "ocr_avg_s": None, "engine": "none"}

    from PIL import Image

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    prep_ms: list[float] = []
    for sample in manifest:
        with Image.open(OCR_FIXTURES_DIR / sample["filename"]) as img:
            t0 = time.perf_counter()
            preprocess_for_ocr(img)
            prep_ms.append((time.perf_counter() - t0) * 1000.0)

    ocr_avg_s: float | None = None
    engine_name = "preprocess-only"
    if find_tesseract_binary():
        engine = TesseractEngine()
        durations: list[float] = []
        try:
            for sample in manifest:
                with Image.open(OCR_FIXTURES_DIR / sample["filename"]) as img:
                    res = engine.extract(img)
                    durations.append(res.duration_ms / 1000.0)
            ocr_avg_s = round(statistics.mean(durations), 3) if durations else None
            engine_name = "tesseract"
        except Exception:
            ocr_avg_s = None
            engine_name = "tesseract-unavailable"

    return {
        "images": len(manifest),
        "preprocess_avg_ms": round(statistics.mean(prep_ms), 2) if prep_ms else 0.0,
        "ocr_avg_s": ocr_avg_s,
        "engine": engine_name,
    }


def benchmark_search(
    *,
    count: int = 500,
    runs: int = 20,
    use_real_embedder: bool = True,
    db_path: Path | None = None,
    measure_first_search: bool = False,
) -> dict[str, Any]:
    """N sentetik kayit uzerinde hibrit, TF-IDF ve vektor arama p50/p95 surelerini (ms) olcer."""
    with tempfile.TemporaryDirectory(prefix="dhd_bench_") as tmp_dir:
        target_db = db_path or (Path(tmp_dir) / f"bench_{count}.db")
        created_tmp = db_path is None
        seed_s = 0.0
        reindex_s = 0.0
        if created_tmp:
            seed_s = seed_synthetic(count=count, db_path=target_db)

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
            report = reindex_all(
                db_path=target_db,
                embedder=embedder,
                show_progress=False,
            )
            reindex_s = report.duration_seconds

        first_search_ms: float | None = None
        if measure_first_search and real_ready:
            first_search_ms = benchmark_first_search_with_model(target_db)

        hybrid = HybridSearchEngine(db_path=target_db, embedder=embedder)
        tfidf = TfidfSearchEngine(db_path=target_db)

        # Isinma (vektor matrisi ve TF-IDF tembel yukleme)
        hybrid.search(SAMPLE_QUERIES[0], k=10)
        tfidf.search(SAMPLE_QUERIES[0], k=10)

        # Saf vektor benzerligi olcumu (N x 384)
        q_vec = embedder.embed([SAMPLE_QUERIES[0]])[0].astype(np.float32)
        vector_ms: list[float] = []
        with db_session(target_db) as conn:
            all_ids = [
                int(r["id"])
                for r in conn.execute("SELECT id FROM memory_items ORDER BY id ASC;").fetchall()
            ]
            for _ in range(runs):
                tv0 = time.perf_counter()
                hybrid.vector_index.score_candidates(conn, q_vec, all_ids)
                vector_ms.append((time.perf_counter() - tv0) * 1000.0)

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
            "dim": EMBEDDING_DIM,
            "runs": runs,
            "embedder": model_name,
            "seed_s": round(seed_s, 3),
            "reindex_s": round(reindex_s, 3),
            "first_search_ms": first_search_ms,
            "vector_p50_ms": round(statistics.median(vector_ms), 3),
            "vector_p95_ms": round(_percentile(vector_ms, 95), 3),
            "hybrid_p50_ms": round(statistics.median(hybrid_ms), 2),
            "hybrid_p95_ms": round(_percentile(hybrid_ms, 95), 2),
            "tfidf_p50_ms": round(statistics.median(tfidf_ms), 2),
            "tfidf_p95_ms": round(_percentile(tfidf_ms, 95), 2),
            "filtered_p50_ms": round(statistics.median(filtered_ms), 2),
            "filtered_p95_ms": round(_percentile(filtered_ms, 95), 2),
            "rss_mb": get_process_rss_mb(),
        }


def profile_search(
    *,
    count: int = 500,
    runs: int = 20,
    use_real_embedder: bool = False,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """cProfile ile arama hattindaki en yavas N uygulama fonksiyonunu dondurur."""
    with tempfile.TemporaryDirectory(prefix="dhd_prof_") as tmp_dir:
        target_db = Path(tmp_dir) / "prof.db"
        seed_synthetic(count=count, db_path=target_db)
        real_ready = use_real_embedder and is_model_cached(cache_dir=MODELS_CACHE_DIR)
        if real_ready:
            embedder: Any = SentenceTransformerEmbedder(
                cache_dir=MODELS_CACHE_DIR,
                allow_download=False,
            )
            embedder.load(allow_download=False)
        else:
            embedder = FakeEmbedder()
        reindex_all(db_path=target_db, embedder=embedder, show_progress=False)

        hybrid = HybridSearchEngine(db_path=target_db, embedder=embedder)
        tfidf = TfidfSearchEngine(db_path=target_db)
        hybrid.search(SAMPLE_QUERIES[0], k=10)
        tfidf.search(SAMPLE_QUERIES[0], k=10)

        profiler = cProfile.Profile()
        profiler.enable()
        for i in range(runs):
            q = SAMPLE_QUERIES[i % len(SAMPLE_QUERIES)]
            hybrid.search(q, k=10)
            tfidf.search(q, k=10)
        profiler.disable()

        stats = pstats.Stats(profiler)
        app_root = str((PROJECT_ROOT / "app").resolve()).lower()
        entries: list[dict[str, Any]] = []
        for (filename, lineno, funcname), (cc, nc, tt, ct, _callers) in stats.stats.items():
            resolved = str(Path(filename).resolve()).lower() if filename else ""
            if app_root in resolved:
                rel = Path(filename).resolve().relative_to(PROJECT_ROOT).as_posix()
                entries.append(
                    {
                        "function": f"{rel}:{lineno}:{funcname}",
                        "calls": nc,
                        "primitive_calls": cc,
                        "tottime_ms": round(tt * 1000.0, 2),
                        "cumtime_ms": round(ct * 1000.0, 2),
                    }
                )
        entries.sort(key=lambda item: item["tottime_ms"], reverse=True)
        return entries[:top_n]


def main() -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(description="Dijital Hafiza Dedektifi performans olcumleri.")
    parser.add_argument("--count", type=int, default=None, help="Tek olcek icin kayit sayisi")
    parser.add_argument(
        "--scales",
        type=int,
        nargs="+",
        default=None,
        help="Olculecek kayit olcekleri (orn. --scales 500 2000)",
    )
    parser.add_argument("--runs", type=int, default=20, help="Olcum sorgu tekrar sayisi")
    parser.add_argument("--db-path", type=Path, default=None, help="Mevcut indekslenmis DB yolu")
    parser.add_argument("--use-fake", action="store_true", help="FakeEmbedder ile olc")
    parser.add_argument("--first-search", action="store_true", help="Ilk arama (model yuklu) olc")
    parser.add_argument("--include-ocr", action="store_true", help="OCR on isleme/motor olc")
    parser.add_argument("--profile", action="store_true", help="cProfile en yavas 5 fonksiyonu yaz")
    parser.add_argument("--json", action="store_true", dest="as_json", help="JSON cikti uret")
    args = parser.parse_args()

    scales = args.scales or ([args.count] if args.count is not None else [500])
    cold = measure_cold_startup_ms()

    scale_results: list[dict[str, Any]] = []
    for idx, scale in enumerate(scales):
        res = benchmark_search(
            count=scale,
            runs=args.runs,
            use_real_embedder=not args.use_fake,
            db_path=args.db_path if idx == 0 else None,
            measure_first_search=args.first_search and idx == 0,
        )
        scale_results.append(res)

    ocr_res = benchmark_ocr() if args.include_ocr else None
    profile_res = (
        profile_search(count=scales[0], runs=args.runs, use_real_embedder=False)
        if args.profile
        else None
    )

    payload: dict[str, Any] = {
        "cold": cold,
        "scales": scale_results,
        "ocr": ocr_res,
        "profile_top5": profile_res,
    }

    if args.as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"Soguk acilis : config={cold['config_import_ms']} ms · "
            f"modelsiz baslangic={cold['cold_startup_ms']} ms (butce < 3000 ms)"
        )
        for res in scale_results:
            print(
                f"\n[{res['count']} kayit | {res['runs']} tekrar | {res['embedder']} | "
                f"RSS={res['rss_mb']} MB]"
            )
            if res["first_search_ms"] is not None:
                print(f"  Ilk arama (model yuk dahil): {res['first_search_ms']} ms")
            print(
                f"  Vektor ({res['count']}x{res['dim']}) : "
                f"p50={res['vector_p50_ms']} ms · p95={res['vector_p95_ms']} ms (butce < 10 ms)"
            )
            print(
                f"  Hibrit arama : p50={res['hybrid_p50_ms']} ms · p95={res['hybrid_p95_ms']} ms "
                "(butce < 500 ms)"
            )
            print(
                f"  TF-IDF yedek : p50={res['tfidf_p50_ms']} ms · p95={res['tfidf_p95_ms']} ms "
                "(butce < 250 ms)"
            )
            print(
                f"  Filtreli hib : p50={res['filtered_p50_ms']} ms · "
                f"p95={res['filtered_p95_ms']} ms"
            )
            print(f"  Seed / Reindex: {res['seed_s']} sn / {res['reindex_s']} sn")

        if ocr_res is not None:
            print(
                f"\nOCR ({ocr_res['images']} gorsel, {ocr_res['engine']}): "
                f"on isleme={ocr_res['preprocess_avg_ms']} ms/gorsel · "
                f"OCR ort={ocr_res['ocr_avg_s']} sn (butce < 4 sn)"
            )

        if profile_res is not None:
            print("\ncProfile — en yavas 5 uygulama fonksiyonu (tottime):")
            for rank, row in enumerate(profile_res, start=1):
                print(
                    f"  {rank}. {row['function']} — "
                    f"tottime={row['tottime_ms']} ms · cumtime={row['cumtime_ms']} ms "
                    f"(calls={row['calls']})"
                )

    r500 = scale_results[0]
    ok = (
        cold["cold_startup_ms"] < 3000.0
        and float(r500["vector_p95_ms"]) < 10.0
        and float(r500["hybrid_p95_ms"]) < 500.0
        and float(r500["tfidf_p95_ms"]) < 250.0
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
