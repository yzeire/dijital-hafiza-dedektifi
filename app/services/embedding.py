"""Cok dilli yerel embedding servisi (paraphrase-multilingual-MiniLM-L12-v2)."""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Callable, Sequence
from enum import StrEnum
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from app.core.config import (
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_DIM,
    EMBEDDING_MAX_TEXT_CHARS,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_REVISION,
    MODELS_CACHE_DIR,
)
from app.core.exceptions import ModelNotReadyError
from app.core.models import MemoryItem

_WHITESPACE_RE = re.compile(r"\s+")

MODEL_DOWNLOAD_INFO_TR: str = "Bir kerelik hazırlık (≈ 470 MB), sonra tamamen çevrimdışı çalışır."


class ModelStatus(StrEnum):
    """Yerel anlamsal arama modelinin yasam dongusu durumlari."""

    NOT_DOWNLOADED = "NOT_DOWNLOADED"
    LOADING = "LOADING"
    READY = "READY"
    FAILED = "FAILED"


def build_index_text_from_fields(
    *,
    title: str = "",
    content_text: str = "",
    user_note: str = "",
    ocr_text: str = "",
    max_chars: int = EMBEDDING_MAX_TEXT_CHARS,
) -> str:
    """Embedding icin ham metin alanlarini birlestirir ve uzunluk siniri uygular.

    Not: Cok dilli transformer modeli ham metni (buyuk/kucuk harf ve Turkce
    karakterlerle) daha iyi anlar; `normalize_tr` burada uygulanmaz.
    """
    raw_parts = (title, user_note, content_text, ocr_text)
    cleaned_parts: list[str] = []
    for part in raw_parts:
        compact = _WHITESPACE_RE.sub(" ", part).strip()
        if compact:
            cleaned_parts.append(compact)
    combined = "\n".join(cleaned_parts)
    if max_chars > 0 and len(combined) > max_chars:
        return combined[:max_chars].rstrip()
    return combined


def build_index_text(
    item: MemoryItem,
    ocr_text: str = "",
    *,
    max_chars: int = EMBEDDING_MAX_TEXT_CHARS,
) -> str:
    """MemoryItem kaydindan embedding icin birlestirilmis ham indeks metni uretir."""
    return build_index_text_from_fields(
        title=item.title,
        content_text=item.content_text,
        user_note=item.user_note,
        ocr_text=ocr_text,
        max_chars=max_chars,
    )


def compute_text_hash(text: str) -> str:
    """Metnin degisip degismedigini kontrol etmek icin SHA-256 ozeti uretir."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def l2_normalize(vectors: NDArray[np.float32]) -> NDArray[np.float32]:
    """2B float32 matrisinin her satirini birim L2 normuna normalize eder."""
    arr = np.asarray(vectors, dtype=np.float32)
    if arr.size == 0:
        return arr
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    safe_norms = np.where(norms > 0.0, norms, 1.0)
    return (arr / safe_norms).astype(np.float32, copy=False)


def is_model_cached(
    model_name: str = EMBEDDING_MODEL_NAME,
    revision: str = EMBEDDING_MODEL_REVISION,
    cache_dir: Path = MODELS_CACHE_DIR,
) -> bool:
    """Sabit revizyonlu modelin yerel onbellekte hazir olup olmadigini kontrol eder."""
    if not cache_dir.exists():
        return False
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=model_name,
            revision=revision,
            cache_dir=str(cache_dir),
            local_files_only=True,
        )
        return True
    except Exception:
        return False


def _default_model_loader(
    model_name: str,
    revision: str,
    cache_dir: Path,
    device: str,
    local_files_only: bool,
) -> Any:
    """SentenceTransformer modelini guvenli parametrelerle (CPU, sabit revizyon) yukler."""
    from sentence_transformers import SentenceTransformer

    cache_dir.mkdir(parents=True, exist_ok=True)
    return SentenceTransformer(
        model_name,
        revision=revision,
        cache_folder=str(cache_dir),
        device=device,
        trust_remote_code=False,
        local_files_only=local_files_only,
    )


class SentenceTransformerEmbedder:
    """Cok dilli 384-D MiniLM modeliyle yerel embedding ureten IEmbedder servisi."""

    def __init__(
        self,
        *,
        model_name: str = EMBEDDING_MODEL_NAME,
        revision: str = EMBEDDING_MODEL_REVISION,
        cache_dir: Path = MODELS_CACHE_DIR,
        batch_size: int = EMBEDDING_BATCH_SIZE,
        expected_dim: int = EMBEDDING_DIM,
        device: str = "cpu",
        allow_download: bool = False,
        model_loader: Callable[[str, str, Path, str, bool], Any] | None = None,
        cache_checker: Callable[[str, str, Path], bool] | None = None,
    ) -> None:
        self.model_name = model_name
        self.revision = revision
        self.cache_dir = Path(cache_dir)
        self.batch_size = max(1, int(batch_size))
        self.expected_dim = int(expected_dim)
        self.device = device
        self.allow_download = allow_download
        self._model_loader = model_loader or _default_model_loader
        self._cache_checker = cache_checker or is_model_cached

        self._model: Any | None = None
        self._last_error: str = ""
        self._status: ModelStatus = (
            ModelStatus.READY
            if self._cache_checker(self.model_name, self.revision, self.cache_dir)
            else ModelStatus.NOT_DOWNLOADED
        )

    @property
    def status(self) -> ModelStatus:
        """Modelin anlik yasam dongusu durumunu dondurur."""
        return self._status

    @property
    def last_error(self) -> str:
        """Son yukleme hatasinin teknik ayrintisini dondurur."""
        return self._last_error

    def is_cached_locally(self) -> bool:
        """Modelin sabit revizyonunun yerel onbellekte bulunup bulunmadigini dondurur."""
        return self._cache_checker(self.model_name, self.revision, self.cache_dir)

    def load(
        self,
        *,
        allow_download: bool | None = None,
        enforce_offline_after: bool = True,
    ) -> None:
        """Modeli bellege yukler; gerekirse ve izin verildiyse bir kerelik indirir."""
        if self._model is not None and self._status == ModelStatus.READY:
            return

        can_download = self.allow_download if allow_download is None else allow_download
        cached = self.is_cached_locally()

        if not cached and not can_download:
            self._status = ModelStatus.NOT_DOWNLOADED
            raise ModelNotReadyError(
                "Anlamsal arama modeli henüz indirilmedi. " + MODEL_DOWNLOAD_INFO_TR
            )

        self._status = ModelStatus.LOADING
        self._last_error = ""
        try:
            local_only = cached
            self._model = self._model_loader(
                self.model_name,
                self.revision,
                self.cache_dir,
                self.device,
                local_only,
            )
            if enforce_offline_after:
                os.environ["HF_HUB_OFFLINE"] = "1"
            self._status = ModelStatus.READY
        except Exception as exc:
            self._model = None
            self._status = ModelStatus.FAILED
            self._last_error = str(exc)
            raise ModelNotReadyError(
                "Anlamsal arama modeli yüklenemedi; sistem kelime tabanlı yedek modda çalışıyor.",
                detail=str(exc),
            ) from exc

    def verify_offline_mode(self) -> bool:
        """Modelin indirme sonrasi ag erisimi olmadan yuklenebildigini dogrular."""
        return self.is_cached_locally()

    def embed(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Metin listesini (N, 384) boyutunda L2-normalize float32 matrise cevirir."""
        text_list = list(texts)
        if not text_list:
            return np.empty((0, self.expected_dim), dtype=np.float32)

        if self._model is None:
            self.load()

        if self._model is None:
            raise ModelNotReadyError()

        raw = self._model.encode(
            text_list,
            batch_size=self.batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        vectors = np.asarray(raw, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)

        if vectors.shape != (len(text_list), self.expected_dim):
            raise ValueError(
                f"Embedding boyutu hatali: beklenen ({len(text_list)}, {self.expected_dim}), "
                f"gelen {vectors.shape}"
            )

        return l2_normalize(vectors)
