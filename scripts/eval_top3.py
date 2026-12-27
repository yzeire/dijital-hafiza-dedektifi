"""30 Turkce dogal dil sorgusu uzerinde Top-3 isabet orani degerlendirme betigi (Faz 09)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import MODELS_CACHE_DIR  # noqa: E402
from app.core.contracts import ISearchEngine  # noqa: E402
from app.services.embedding import SentenceTransformerEmbedder, is_model_cached  # noqa: E402
from app.services.fakes import FakeEmbedder  # noqa: E402
from app.services.search import HybridSearchEngine, TfidfSearchEngine  # noqa: E402
from scripts.reindex_all import reindex_all  # noqa: E402
from scripts.seed_synthetic import seed_synthetic  # noqa: E402

DEFAULT_QUERIES_PATH = PROJECT_ROOT / "tests" / "eval" / "queries_tr.json"


def evaluate_top3(
    engine: ISearchEngine,
    queries: list[dict[str, object]],
    *,
    k: int = 3,
) -> tuple[int, int, list[dict[str, object]]]:
    """Verilen arama motoru icin Top-K isabet sayisini ve kacirilan sorgulari dondurur."""
    hits_count = 0
    misses: list[dict[str, object]] = []
    for entry in queries:
        query_text = str(entry["query"])
        expected_tag = str(entry["expected_tag"])
        results = engine.search(query_text, k=k)
        matched = any(expected_tag in h.item.tags for h in results[:k])
        if matched:
            hits_count += 1
        else:
            misses.append(
                {
                    "id": entry.get("id"),
                    "query": query_text,
                    "expected_tag": expected_tag,
                    "got_tags": [list(h.item.tags) for h in results[:k]],
                }
            )
    return hits_count, len(queries), misses


def main() -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(description="Top-3 arama isabet orani olcer.")
    parser.add_argument(
        "--queries",
        type=Path,
        default=DEFAULT_QUERIES_PATH,
        help="Sorgu JSON dosyasi yolu",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=50,
        help="Olusturulacak sentetik kayit sayisi (varsayilan: 50)",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=None,
        help="Mevcut SQLite veritabani yolu (verilmezse gecici DB olusturulur)",
    )
    parser.add_argument(
        "--use-fake",
        action="store_true",
        help="Gercek MiniLM modeli yerine FakeEmbedder kullan",
    )
    args = parser.parse_args()

    payload = json.loads(args.queries.read_text(encoding="utf-8"))
    queries = list(payload["queries"])

    with tempfile.TemporaryDirectory(prefix="dhd_eval_") as tmp_dir:
        db_path = args.db_path or (Path(tmp_dir) / "eval.db")
        if args.db_path is None:
            seed_synthetic(count=args.count, db_path=db_path)

        use_real = (not args.use_fake) and is_model_cached(cache_dir=MODELS_CACHE_DIR)
        if use_real:
            embedder = SentenceTransformerEmbedder(
                cache_dir=MODELS_CACHE_DIR,
                allow_download=False,
            )
            embedder.load(allow_download=False)
            model_label = "MiniLM (gercek, cevrimdisi)"
        else:
            embedder = FakeEmbedder()
            model_label = "FakeEmbedder"

        if args.db_path is None:
            reindex_all(db_path=db_path, embedder=embedder)

        hybrid = HybridSearchEngine(db_path=db_path, embedder=embedder)
        tfidf = TfidfSearchEngine(db_path=db_path)

        h_ok, total, h_misses = evaluate_top3(hybrid, queries, k=3)
        t_ok, _, t_misses = evaluate_top3(tfidf, queries, k=3)

        h_pct = (h_ok / total * 100.0) if total else 0.0
        t_pct = (t_ok / total * 100.0) if total else 0.0

        print(f"Model: {model_label} · Kayit: {args.count} · Sorgu: {total}")
        print(f"Hibrit Top-3 : {h_ok}/{total} (%{h_pct:.1f}) [hedef >= %80.0]")
        print(f"TF-IDF Top-3 : {t_ok}/{total} (%{t_pct:.1f})")
        if h_misses:
            print(f"Hibrit kacirilanlar ({len(h_misses)}): {h_misses[:3]}")
        if t_misses:
            print(f"TF-IDF kacirilanlar ({len(t_misses)}): {t_misses[:3]}")

        return 0 if h_pct >= 80.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
