"""Faz 09 hibrit arama motoru, TF-IDF yedek, VectorIndex ve sorgu guvenligi testleri."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pytest

from app.core.contracts import ISearchEngine
from app.core.exceptions import ModelNotReadyError
from app.core.models import MemoryItem, SearchFilters
from app.db.connection import db_session
from app.db.migrate import run_migrations
from app.services.fakes import FakeEmbedder
from app.services.items_service import ItemsService
from app.services.search import (
    MODE_LABEL_HYBRID,
    MODE_LABEL_TFIDF,
    HybridSearchEngine,
    TfidfSearchEngine,
    VectorIndex,
    extract_date_hint,
    extract_lexical_tokens,
    sanitize_fts_query,
    snippet,
)


class _BrokenEmbedder:
    """Model kapali/indirilmemis senaryosunu simule eder."""

    def embed(self, texts):
        raise ModelNotReadyError("Model hazir degil")


def _seed_sample_items(db_path: Path, tmp_path: Path) -> ItemsService:
    run_migrations(db_path)
    svc = ItemsService(
        db_path=db_path,
        embedder=FakeEmbedder(),
        uploads_dir=tmp_path / "uploads",
        thumbs_dir=tmp_path / "thumbs",
    )
    svc.add_note(
        "Moda Kahve Atölyesi",
        "Öğrencilere filtre kahve 65 TL, uygun fiyatlı ve sakin çalışma ortamı.",
        user_note="Arkadaş önerisi",
        record_date="2026-12-20",
        tags=["kafe", "öneri"],
    )
    svc.add_note(
        "Veritabanı Normalizasyon Notu",
        "3NF kuralları: geçişli bağımlılıkları kaldır, bileşik anahtar kullan.",
        user_note="Ders özeti",
        record_date="2026-11-10",
        tags=["ders"],
    )
    svc.add_link(
        "SQLite FTS5 Dokümantasyonu",
        "https://www.sqlite.org/fts5.html",
        content_text="Tam metin arama ve BM25 sıralama referansı.",
        user_note="Arama motoru kaynağı",
        record_date="2026-12-25",
        tags=["yazılım", "sqlite"],
    )
    return svc


def test_query_sanitization_and_stopwords() -> None:
    """FTS5 enjeksiyon dizeleri temizlenmeli ve stop-word'ler cikarilmalidir."""
    tokens = extract_lexical_tokens("Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe")
    assert "geçen" not in tokens
    assert "arkadaşımın" not in tokens
    assert "önerdiği" not in tokens
    assert "kafe" in tokens

    # FTS5 ozel operatorleri etkisizlestirilmeli
    inj = sanitize_fts_query('kafe" OR 1=1; DROP TABLE memory_items; -- NEAR(a,b) *')
    assert "DROP" not in inj  # kucuk harfe normalize edilmis tirnakli terim olmali
    assert '"kafe"' in inj
    assert "NEAR(" not in inj
    assert "*" not in inj

    # Bos ve tek karakterli sorgular bos donmeli
    assert sanitize_fts_query("") == ""
    assert sanitize_fts_query("   ") == ""
    assert sanitize_fts_query("a") == ""


def test_extract_date_hint_helpers() -> None:
    """Dogal dil tarih ifadelerinden skor artirici aralik uretilmelidir."""
    ref = date(2026, 12, 27)
    assert extract_date_hint("bugün eklediğim not", today=ref) == ("2026-12-27", "2026-12-27")
    assert extract_date_hint("dün aldığım ekran görüntüsü", today=ref) == (
        "2026-12-26",
        "2026-12-26",
    )
    assert extract_date_hint("geçen hafta kafe", today=ref) == ("2026-12-13", "2026-12-27")
    assert extract_date_hint("geçen ay kitap", today=ref) == ("2026-11-12", "2026-12-27")
    assert extract_date_hint("normal sorgu", today=ref) is None


def test_snippet_escapes_html_and_reports_matched_in() -> None:
    """snippet() HTML kacisi yapmali ve eslesen alani (matched_in) bildirmelidir."""
    item = MemoryItem(
        id=1,
        item_type="screenshot",
        title="Kahve Notu",
        content_text="Düz metin",
        user_note="Kişisel not",
        tags=("kafe",),
    )
    snip, matched_in = snippet(
        item,
        "<script>alert(1)</script> uygun fiyatlı kafe",
        ["kafe"],
        escape_html=True,
    )
    assert "<script>" not in snip
    assert "&lt;script&gt;" in snip
    assert matched_in == "OCR"

    _, matched_note = snippet(item, "", ["kişisel"], escape_html=True)
    assert matched_note == "not"


def test_hybrid_search_filters_threshold_and_pagination(tmp_path: Path) -> None:
    """Hibrit motor tarih/tur/etiket filtrelerini, esigi ve sayfalamayi dogru uygulamalidir."""
    db_path = tmp_path / "hybrid.db"
    _seed_sample_items(db_path, tmp_path)

    engine = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
    assert isinstance(engine, ISearchEngine)

    # Normal arama
    hits = engine.search("uygun fiyatlı kafe", k=10)
    assert engine.last_mode == MODE_LABEL_HYBRID
    assert len(hits) >= 1
    assert hits[0].item.title == "Moda Kahve Atölyesi"
    assert hits[0].matched_in != ""

    # Tur filtresi: yalniz link
    link_hits = engine.search(
        "SQLite FTS5",
        filters=SearchFilters(types=("link",)),
        k=10,
    )
    assert all(h.item.item_type == "link" for h in link_hits)
    assert len(link_hits) == 1

    # Tarih filtresi: Kasim ayi
    nov_hits = engine.search(
        "normalizasyon",
        filters=SearchFilters(date_from="2026-11-01", date_to="2026-11-30"),
        k=10,
    )
    assert len(nov_hits) == 1
    assert "Normalizasyon" in nov_hits[0].item.title

    # Etiket filtresi: eslesmeyen etiket -> bos sonuc
    no_hits = engine.search(
        "uygun fiyatlı kafe",
        filters=SearchFilters(tags=("olmayan_etiket",)),
        k=10,
    )
    assert no_hits == []

    # Cok yuksek esik -> tum sonuclar elenir
    strict_engine = HybridSearchEngine(
        db_path=db_path,
        embedder=FakeEmbedder(),
        score_threshold=0.9999,
    )
    assert strict_engine.search("uygun fiyatlı kafe", k=10) == []

    # Bos / cok kisa sorgu -> bos liste
    assert engine.search("") == []
    assert engine.search("a") == []

    # Sayfalama (offset + k)
    all_hits = engine.search("kahve notu sqlite", k=10, offset=0)
    if len(all_hits) >= 2:
        page2 = engine.search("kahve notu sqlite", k=1, offset=1)
        assert len(page2) == 1
        assert page2[0].item.id == all_hits[1].item.id


def test_hybrid_falls_back_to_tfidf_when_model_unavailable(tmp_path: Path) -> None:
    """Embedding modeli kapali/hataliysa motor kesintisiz TF-IDF yedegine dusmelidir."""
    db_path = tmp_path / "fallback.db"
    _seed_sample_items(db_path, tmp_path)

    engine = HybridSearchEngine(db_path=db_path, embedder=_BrokenEmbedder())
    hits = engine.search("Moda Kahve filtre", k=5)
    assert engine.last_mode == MODE_LABEL_TFIDF
    assert len(hits) >= 1
    assert hits[0].item.title == "Moda Kahve Atölyesi"

    # Acikca mode="tfidf" istendiginde de TF-IDF calismalidir
    hybrid_ok = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
    tfidf_hits = hybrid_ok.search("SQLite BM25", k=5, mode="tfidf")
    assert hybrid_ok.last_mode == MODE_LABEL_TFIDF
    assert len(tfidf_hits) >= 1


@pytest.mark.parametrize(
    "malicious_query",
    [
        '"kafe" OR 1=1',
        "*** NEAR/5 (a, b)",
        "'; DROP TABLE memory_items; --",
        '"""',
        "NOT OR AND",
    ],
)
def test_fts_injection_strings_do_not_raise(tmp_path: Path, malicious_query: str) -> None:
    """FTS5 enjeksiyon ve bozuk sozdizimi dizeleri hata firlatmamalidir."""
    db_path = tmp_path / "inj.db"
    _seed_sample_items(db_path, tmp_path)

    hybrid = HybridSearchEngine(db_path=db_path, embedder=FakeEmbedder())
    tfidf = TfidfSearchEngine(db_path=db_path)

    res_h = hybrid.search(malicious_query, k=5)
    res_t = tfidf.search(malicious_query, k=5)
    assert isinstance(res_h, list)
    assert isinstance(res_t, list)


def test_vector_index_lazy_load_and_invalidation(tmp_path: Path) -> None:
    """VectorIndex tembel yuklenmeli ve invalidate/DB degisikliginde yenilenmelidir."""
    db_path = tmp_path / "vidx.db"
    svc = _seed_sample_items(db_path, tmp_path)
    vidx = VectorIndex()
    assert not vidx.is_loaded
    assert vidx.size == 0

    q_vec = FakeEmbedder().embed(["kafe"])[0]
    with db_session(db_path) as conn:
        scores = vidx.score_candidates(conn, q_vec, [1, 2])
    assert vidx.is_loaded
    assert vidx.size == 3
    assert set(scores.keys()) == {1, 2}

    # Yeni kayit eklenince DB imzasi degisir ve otomatik yenilenir
    svc.add_note("Dördüncü Kayıt", "Yeni içerik", tags=["test"])
    with db_session(db_path) as conn:
        vidx.ensure_loaded(conn)
    assert vidx.size == 4

    # Manuel invalidate surum sayacini artirir
    prev_ver = vidx.version
    vidx.invalidate()
    assert vidx.version == prev_ver + 1
    assert not vidx.is_loaded
    assert isinstance(np.zeros(384, dtype=np.float32), np.ndarray)
