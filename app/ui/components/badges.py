"""Tur rozeti, etiket cipi ve OCR guven rozeti bilesenleri."""

from __future__ import annotations

import html
from collections.abc import Sequence

from app.core.models import ItemType

_TYPE_META: dict[ItemType, tuple[str, str]] = {
    "screenshot": ("🖼️ Ekran Görüntüsü", "dhd-badge--primary"),
    "note": ("📝 Kısa Not", "dhd-badge--secondary"),
    "link": ("🔗 Web Bağlantısı", "dhd-badge--accent"),
    "drawing": ("🎨 Çizim", "dhd-badge--warning"),
}


def type_badge_html(item_type: ItemType) -> str:
    """Kayit turu icin escape edilmis HTML rozet metni dondurur."""
    label, variant = _TYPE_META.get(item_type, ("Kayıt", "dhd-badge--muted"))
    return f'<span class="dhd-badge {variant}">{html.escape(label, quote=True)}</span>'


def tag_chip_html(tag: str) -> str:
    """Tek bir etiket icin escape edilmis HTML cipi dondurur."""
    clean = tag.strip().lstrip("#")
    if not clean:
        return ""
    return f'<span class="dhd-tag-chip">#{html.escape(clean, quote=True)}</span>'


def tag_chips_html(tags: Sequence[str]) -> str:
    """Etiket listesini satir halinde HTML olarak dondurur."""
    chips = [tag_chip_html(t) for t in tags if t.strip().lstrip("#")]
    if not chips:
        return ""
    return f'<div class="dhd-tags-row">{"".join(chips)}</div>'


def ocr_confidence_badge_html(
    confidence: float | None,
    *,
    engine: str = "fake",
) -> str:
    """OCR guven skoru rozeti (placeholder ve gercek skorlar icin) HTML dondurur."""
    safe_engine = html.escape(engine.upper() if engine else "OCR", quote=True)
    if confidence is None:
        return (
            f'<span class="dhd-badge dhd-badge--muted">'
            f"⏳ {safe_engine} • Kayıtta çıkarılacak</span>"
        )
    pct = max(0, min(100, round(confidence * 100)))
    if pct >= 80:
        variant, icon = "dhd-badge--secondary", "✓"
    elif pct >= 50:
        variant, icon = "dhd-badge--warning", "⚠"
    else:
        variant, icon = "dhd-badge--danger", "!"
    return f'<span class="dhd-badge {variant}">{icon} {safe_engine} • %{pct}</span>'


def similarity_pill_html(score: float) -> str:
    """Benzerlik yuzdesi rozeti icin escape edilmis HTML dondurur."""
    pct = max(0, min(100, round(score * 100)))
    if pct >= 75:
        variant = "dhd-badge--secondary"
    elif pct >= 45:
        variant = "dhd-badge--primary"
    else:
        variant = "dhd-badge--muted"
    return f'<span class="dhd-badge {variant}">%{pct} Eşleşme</span>'


_MODEL_STATUS_META: dict[str, tuple[str, str]] = {
    "READY": ("✓ Model: Hazır", "dhd-badge--secondary"),
    "LOADING": ("⏳ Model: Hazırlanıyor", "dhd-badge--primary"),
    "NOT_DOWNLOADED": ("⚠ Model: Yedek mod", "dhd-badge--warning"),
    "FAILED": ("⚠ Model: Yedek mod", "dhd-badge--danger"),
}


def model_status_badge_html(status: str) -> str:
    """Yerel embedding modelinin durumunu token renkleriyle rozet olarak dondurur."""
    key = str(status).upper()
    label, variant = _MODEL_STATUS_META.get(key, ("⚠ Model: Yedek mod", "dhd-badge--muted"))
    return f'<span class="dhd-badge {variant}">{html.escape(label, quote=True)}</span>'
