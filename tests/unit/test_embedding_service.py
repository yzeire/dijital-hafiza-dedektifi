"""Embedding servisi, BLOB deposu, ItemsService baglantisi ve durum rozeti testleri."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from app.core.config import EMBEDDING_DIM, EMBEDDING_MODEL_NAME, EMBEDDING_MODEL_REVISION
from app.core.container import build_container
from app.core.contracts import IEmbedder
from app.core.exceptions import ModelNotReadyError
from app.core.models import MemoryItem
from app.db.connection import db_session
from app.db.migrate import run_migrations
from app.db.repositories.embeddings import (
    EmbeddingRepository,
    blob_to_vector,
    is_valid_blob,
    vector_to_blob,
)
from app.services.embedding import (
    ModelStatus,
    SentenceTransformerEmbedder,
    build_index_text,
    build_index_text_from_fields,
    compute_text_hash,
    l2_normalize,
)
from app.services.fakes import FakeEmbedder
from app.services.items_service import ItemsService
from app.ui.components.badges import model_status_badge_html


class _MockBackendModel:
    """SentenceTransformer.encode arayuzunu taklit eden hizli test backendi."""

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim
        self.calls: list[tuple[list[str], int]] = []

    def encode(
        self,
        texts: list[str],
        *,
        batch_size: int = 32,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = True,
        show_progress_bar: bool = False,
    ) -> np.ndarray:
        self.calls.append((list(texts), batch_size))
        rows = []
        for text in texts:
            seed = int.from_bytes(compute_text_hash(text).encode("ascii")[:4], "big")
            rng = np.random.default_rng(seed)
            rows.append(rng.standard_normal(self.dim).astype(np.float32) * 3.0)
        return np.vstack(rows)


class _CountingEmbedder:
    """Kac kez embed() cagrildigini sayan sahte IEmbedder."""

    def __init__(self) -> None:
        self._inner = FakeEmbedder()
        self.call_count = 0

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        self.call_count += 1
        return self._inner.embed(texts)


class _NotReadyEmbedder:
    """Her cagrida ModelNotReadyError firlatan IEmbedder."""

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        raise ModelNotReadyError()


def test_build_index_text_preserves_raw_turkish_and_truncates() -> None:
    """build_index_text normalize_tr uygulamadan ham metni birlestirir ve kisaltir."""
    item = MemoryItem(
        id=1,
        item_type="note",
        title="İstanbul'da Şık Kafe Önerisi",
        content_text="Bağlantı özeti: filtre kahve.",
        user_note="Vize haftası için çok sakin!",
    )
    text = build_index_text(item, ocr_text="MENÜ: 95 TL")
    assert "İstanbul'da Şık Kafe Önerisi" in text
    assert "MENÜ: 95 TL" in text
    assert "Vize haftası için çok sakin!" in text

    short = build_index_text_from_fields(title="A" * 100, content_text="B" * 100, max_chars=50)
    assert len(short) == 50


def test_blob_roundtrip_and_corrupt_detection(tmp_path: Path) -> None:
    """Vektor BLOB gidis-donusu dogru olmali, bozuk BLOB tespit edilmelidir."""
    vec = l2_normalize(np.arange(1, EMBEDDING_DIM + 1, dtype=np.float32))[0]
    blob = vector_to_blob(vec)
    assert len(blob) == EMBEDDING_DIM * 4
    assert is_valid_blob(blob)

    restored = blob_to_vector(blob)
    assert restored is not None
    assert restored.dtype == np.float32
    assert restored.shape == (EMBEDDING_DIM,)
    assert np.allclose(restored, vec)

    # Bozuk uzunluk ve NaN kontrolu
    assert blob_to_vector(b"short") is None
    assert not is_valid_blob(b"short")
    bad_vec = vec.copy()
    bad_vec[0] = np.nan
    assert blob_to_vector(bad_vec.tobytes()) is None

    with pytest.raises(ValueError):
        vector_to_blob(np.zeros(10, dtype=np.float32))


def test_embedding_repository_valid_and_corrupt_vectors(tmp_path: Path) -> None:
    """load_all_valid_vectors gecerli matris ile bozuk ID'leri ayirir."""
    db_path = tmp_path / "repo.db"
    run_migrations(db_path)
    repo = EmbeddingRepository()
    svc = ItemsService(db_path=db_path, embedder=FakeEmbedder())
    item1 = svc.add_note("Not 1", "Birinci kayit")
    item2 = svc.add_note("Not 2", "Ikinci kayit")
    assert item1.id is not None and item2.id is not None

    with db_session(db_path) as conn:
        # item2'nin BLOB'unu bilerek boz
        repo.upsert(
            conn,
            item_id=item2.id,
            model_name=EMBEDDING_MODEL_NAME,
            vector_dim=EMBEDDING_DIM,
            embedding_blob=b"corrupt-bytes",
            text_hash="deadbeef",
            updated_at="2026-12-27T12:00:00Z",
        )
        assert repo.get_vector(conn, item2.id, EMBEDDING_MODEL_NAME) is None

        valid_ids, matrix, corrupt_ids = repo.load_all_valid_vectors(conn, EMBEDDING_MODEL_NAME)
        assert valid_ids == [item1.id]
        assert matrix.shape == (1, EMBEDDING_DIM)
        assert corrupt_ids == [item2.id]
        assert repo.count_by_model(conn, EMBEDDING_MODEL_NAME) == 2


def test_sentence_transformer_embedder_lifecycle_and_normalization(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Embedder durum gecislerini, 384-D L2 normunu ve cevrimdisi bayragini yonetir."""
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    mock_model = _MockBackendModel(dim=EMBEDDING_DIM)
    loader_calls: list[tuple[str, str, bool]] = []

    def fake_loader(
        model_name: str,
        revision: str,
        cache_dir: Path,
        device: str,
        local_files_only: bool,
    ) -> Any:
        loader_calls.append((model_name, revision, local_files_only))
        return mock_model

    # Onbellekte yoksa ve allow_download=False ise NOT_DOWNLOADED ve ModelNotReadyError
    embedder = SentenceTransformerEmbedder(
        cache_dir=tmp_path / "models_cache",
        allow_download=False,
        model_loader=fake_loader,
        cache_checker=lambda *_: False,
    )
    assert isinstance(embedder, IEmbedder)
    assert embedder.status == ModelStatus.NOT_DOWNLOADED
    with pytest.raises(ModelNotReadyError):
        embedder.embed(["merhaba"])

    # Indirmeye izin verildiginde READY olur, revizyon sabitlenir ve HF_HUB_OFFLINE=1 set edilir
    embedder.load(allow_download=True)
    assert embedder.status == ModelStatus.READY
    assert loader_calls == [(EMBEDDING_MODEL_NAME, EMBEDDING_MODEL_REVISION, False)]

    vecs = embedder.embed(["Kadıköy kafe", "Kadıköy kafe", "Veritabanı notu"])
    assert vecs.dtype == np.float32
    assert vecs.shape == (3, EMBEDDING_DIM)
    norms = np.linalg.norm(vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)
    assert np.allclose(vecs[0], vecs[1])
    assert embedder.embed([]).shape == (0, EMBEDDING_DIM)


def test_sentence_transformer_embedder_failure_sets_failed_status(tmp_path: Path) -> None:
    """Yukleme hatasinda durum FAILED olmali ve ModelNotReadyError firlatilmalidir."""

    def failing_loader(*_args: Any) -> Any:
        raise RuntimeError("Ag hatasi")

    embedder = SentenceTransformerEmbedder(
        cache_dir=tmp_path / "cache",
        allow_download=True,
        model_loader=failing_loader,
        cache_checker=lambda *_: False,
    )
    with pytest.raises(ModelNotReadyError):
        embedder.load(allow_download=True)
    assert embedder.status == ModelStatus.FAILED
    assert "Ag hatasi" in embedder.last_error


def test_items_service_text_hash_skip_corrupt_heal_and_fallback(tmp_path: Path) -> None:
    """ItemsService degismemis metinde embed atlar, degisince yeniler, hatada dusmez."""
    db_path = tmp_path / "items_emb.db"
    run_migrations(db_path)
    counter = _CountingEmbedder()
    svc = ItemsService(db_path=db_path, embedder=counter)
    repo = EmbeddingRepository()

    item = svc.add_note("Kahve Notu", "Moda'da sakin bir kafe", user_note="Priz var")
    assert item.id is not None
    assert counter.call_count == 1

    # Ayni metinle guncelleme -> text_hash ayni -> yeniden embed yok!
    svc.update_item(
        item.id,
        title="Kahve Notu",
        content_text="Moda'da sakin bir kafe",
        user_note="Priz var",
        record_date=item.record_date,
    )
    assert counter.call_count == 1

    # Metin degisince yeniden embed calisir
    svc.update_item(
        item.id,
        title="Kahve Notu",
        content_text="Beşiktaş'ta yeni bir kafe",
        user_note="Priz var",
        record_date=item.record_date,
    )
    assert counter.call_count == 2

    # BLOB bozulursa ayni metinle bile yeniden embed edilir (onarim)
    with db_session(db_path) as conn:
        repo.upsert(
            conn,
            item_id=item.id,
            model_name=EMBEDDING_MODEL_NAME,
            vector_dim=EMBEDDING_DIM,
            embedding_blob=b"bad",
            text_hash=compute_text_hash(
                build_index_text_from_fields(
                    title="Kahve Notu",
                    content_text="Beşiktaş'ta yeni bir kafe",
                    user_note="Priz var",
                )
            ),
            updated_at="2026-12-27T12:00:00Z",
        )
    svc.update_item(
        item.id,
        title="Kahve Notu",
        content_text="Beşiktaş'ta yeni bir kafe",
        user_note="Priz var",
        record_date=item.record_date,
    )
    assert counter.call_count == 3

    # Model hazir degilse kayit yine de olusturulur (TF-IDF yedek modu)
    svc_fallback = ItemsService(db_path=db_path, embedder=_NotReadyEmbedder())
    fallback_item = svc_fallback.add_note("Yedek Mod Notu", "Model yokken kaydedildi")
    assert fallback_item.id is not None
    with db_session(db_path) as conn:
        assert repo.get_vector(conn, fallback_item.id, EMBEDDING_MODEL_NAME) is None


def test_model_status_badge_and_container_real_embedder_wiring(tmp_path: Path) -> None:
    """Model durum rozeti dogru siniflari uretir; konteyner indirmeden baglanir."""
    assert "dhd-badge--secondary" in model_status_badge_html(ModelStatus.READY)
    assert "Hazır" in model_status_badge_html(ModelStatus.READY)
    assert "dhd-badge--primary" in model_status_badge_html(ModelStatus.LOADING)
    assert "dhd-badge--warning" in model_status_badge_html(ModelStatus.NOT_DOWNLOADED)
    assert "dhd-badge--danger" in model_status_badge_html(ModelStatus.FAILED)

    container = build_container(
        db_path=tmp_path / "cont.db",
        uploads_dir=tmp_path / "up",
        thumbs_dir=tmp_path / "th",
        models_cache_dir=tmp_path / "empty_cache",
        use_real_ocr=False,
        use_real_embedder=True,
    )
    assert container.mode == "embedding-real"
    assert isinstance(container.embedder, SentenceTransformerEmbedder)
    assert container.get_model_status() == ModelStatus.NOT_DOWNLOADED
