"""Faz 12 performans butce regresyon testleri (pytest -m perf)."""

from __future__ import annotations

import io
import json
import statistics
import time
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.core.config import EMBEDDING_DIM
from app.core.models import OcrResult
from app.db.connection import db_session
from app.db.migrate import run_migrations
from app.pages.add_page import OCR_CACHE_MAX_ENTRIES, get_or_run_ocr
from app.services.fakes import FakeEmbedder, FakeOCREngine
from app.services.items_service import ItemsService
from app.services.ocr.easyocr_engine import EasyOcrEngine
from app.services.ocr.preprocess import preprocess_for_ocr
from app.services.search import HybridSearchEngine, TfidfSearchEngine
from scripts.bench import (
    OCR_FIXTURES_DIR,
    SAMPLE_QUERIES,
    get_process_rss_mb,
    measure_cold_startup_ms,
)
from scripts.reindex_all import reindex_all
from scripts.seed_synthetic import seed_synthetic


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(0.95 * (len(ordered) - 1)))))
    return ordered[idx]


@pytest.mark.perf
def test_cold_startup_under_3_seconds() -> None:
    """Modelsiz uygulama soguk acilisi 3 saniyenin altinda olmalidir."""
    result = measure_cold_startup_ms()
    assert result["cold_startup_ms"] < 3000.0, (
        f"Soguk acilis butcesi asildi: {result['cold_startup_ms']} ms >= 3000 ms"
    )


@pytest.mark.perf
def test_search_and_vector_budgets_500_items(tmp_path: Path) -> None:
    """500 kayitta vektor < 10 ms, hibrit < 500 ms ve TF-IDF < 250 ms butcelerini dogrular."""
    db_path = tmp_path / "perf_500.db"
    seed_synthetic(count=500, db_path=db_path)
    embedder = FakeEmbedder()
    reindex_all(db_path=db_path, embedder=embedder, show_progress=False)

    hybrid = HybridSearchEngine(db_path=db_path, embedder=embedder)
    tfidf = TfidfSearchEngine(db_path=db_path)

    # Isinma
    hybrid.search(SAMPLE_QUERIES[0], k=10)
    tfidf.search(SAMPLE_QUERIES[0], k=10)

    # Vektor matrisinin C-bitisik (contiguous) float32 oldugunu dogrula
    assert hybrid.vector_index._matrix.dtype == np.float32
    assert hybrid.vector_index._matrix.flags["C_CONTIGUOUS"]

    q_vec = embedder.embed([SAMPLE_QUERIES[0]])[0].astype(np.float32)
    vec_ms: list[float] = []
    with db_session(db_path) as conn:
        all_ids = [
            int(r["id"])
            for r in conn.execute("SELECT id FROM memory_items ORDER BY id ASC;").fetchall()
        ]
        for _ in range(20):
            t0 = time.perf_counter()
            hybrid.vector_index.score_candidates(conn, q_vec, all_ids, top_k=150)
            vec_ms.append((time.perf_counter() - t0) * 1000.0)

    hybrid_ms: list[float] = []
    tfidf_ms: list[float] = []
    for i in range(20):
        q = SAMPLE_QUERIES[i % len(SAMPLE_QUERIES)]
        t0 = time.perf_counter()
        hybrid.search(q, k=10)
        hybrid_ms.append((time.perf_counter() - t0) * 1000.0)

        t1 = time.perf_counter()
        tfidf.search(q, k=10)
        tfidf_ms.append((time.perf_counter() - t1) * 1000.0)

    assert _p95(vec_ms) < 10.0, f"Vektor p95 butcesi asildi: {_p95(vec_ms):.2f} ms"
    assert _p95(hybrid_ms) < 500.0, f"Hibrit p95 butcesi asildi: {_p95(hybrid_ms):.2f} ms"
    assert _p95(tfidf_ms) < 250.0, f"TF-IDF p95 butcesi asildi: {_p95(tfidf_ms):.2f} ms"
    assert get_process_rss_mb() < 1500.0


@pytest.mark.perf
def test_sqlite_query_plan_uses_indexes(tmp_path: Path) -> None:
    """SQLite sorgu planinin indeks kullandigini ve gereksiz temp B-tree kurmadigini dogrular."""
    db_path = tmp_path / "plan.db"
    seed_synthetic(count=100, db_path=db_path)

    with db_session(db_path) as conn:
        plan_type_date = [
            str(r["detail"])
            for r in conn.execute(
                """
                EXPLAIN QUERY PLAN
                SELECT m.id, m.record_date
                FROM memory_items AS m
                WHERE m.item_type = 'note' AND m.record_date >= '2026-10-01'
                ORDER BY m.id ASC;
                """
            ).fetchall()
        ]
        joined = " | ".join(plan_type_date)
        assert "idx_items_type_date" in joined
        assert "USE TEMP B-TREE FOR DISTINCT" not in joined

        plan_emb = [
            str(r["detail"])
            for r in conn.execute(
                """
                EXPLAIN QUERY PLAN
                SELECT item_id, embedding_blob
                FROM item_embeddings
                WHERE model_name = ?;
                """,
                ("fake-embedder",),
            ).fetchall()
        ]
        assert any("item_embeddings" in line for line in plan_emb)


@pytest.mark.perf
def test_ocr_preprocess_speed_and_async_warmup() -> None:
    """OCR on isleme suresinin dusuk oldugunu ve arka plan Reader isinmasini dogrular."""
    manifest_path = OCR_FIXTURES_DIR / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        prep_ms: list[float] = []
        for sample in manifest:
            with Image.open(OCR_FIXTURES_DIR / sample["filename"]) as img:
                t0 = time.perf_counter()
                out = preprocess_for_ocr(img)
                prep_ms.append((time.perf_counter() - t0) * 1000.0)
                assert out.mode == "L"
        assert statistics.mean(prep_ms) < 200.0

    created = {"count": 0}

    class _DummyReader:
        def readtext(self, *_args: object, **_kwargs: object) -> list[object]:
            return []

    def _factory() -> _DummyReader:
        created["count"] += 1
        return _DummyReader()

    engine = EasyOcrEngine(reader_factory=_factory)
    assert not engine.is_warmed_up
    thread = engine.warm_up_async()
    assert thread is not None
    thread.join(timeout=2.0)
    assert engine.is_warmed_up
    assert created["count"] == 1
    assert engine.warm_up_async() is None


@pytest.mark.perf
def test_batch_item_queries_and_ocr_cache_bound(tmp_path: Path) -> None:
    """N+1 onleyici toplu sorgulari ve OCR onbellek ust sinirini dogrular."""
    db_path = tmp_path / "batch.db"
    run_migrations(db_path)
    svc = ItemsService(
        db_path=db_path,
        ocr_engine=FakeOCREngine(),
        embedder=FakeEmbedder(),
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    svc.add_note("Not 1", "Icerik 1")
    svc.add_link("Link 1", "https://example.com")
    counts = svc.count_by_type()
    assert counts["note"] == 1
    assert counts["link"] == 1
    assert counts["screenshot"] == 0
    assert EMBEDDING_DIM == 384

    # OCR onbellek boyut siniri kontrolu (sinirsiz bellek buyumesi yok)
    cache: dict[str, OcrResult] = {}
    fake_ocr = FakeOCREngine()
    for i in range(OCR_CACHE_MAX_ENTRIES + 5):
        buf = io.BytesIO()
        Image.new("RGB", (20, 20), color=(i % 255, 10, 20)).save(buf, format="PNG")
        get_or_run_ocr(cache, buf.getvalue(), engine_key="easyocr", ocr_service=fake_ocr)
    assert len(cache) == OCR_CACHE_MAX_ENTRIES
