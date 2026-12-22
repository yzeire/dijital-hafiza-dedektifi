"""Arama arayuzu yardimcilari ve guvenli link/vurgulama birim testleri."""

from __future__ import annotations

from datetime import date

from app.core.models import MemoryItem, SearchHit
from app.pages.search_page import (
    build_search_filters,
    paginate_hits,
    resolve_date_range,
)
from app.ui.components import (
    highlight_snippet_html,
    safe_external_link_html,
    similarity_pill_html,
)


def test_highlight_snippet_escapes_html_and_marks_tokens() -> None:
    """Vurgulama once HTML'i kacirmali, ardindan eslesen terimleri isaretlemelidir."""
    raw = "<script>alert(1)</script> Moda Kahve uygun fiyatli kafe"
    out = highlight_snippet_html(raw, "uygun kafe")
    assert "<script>" not in out
    assert "&lt;script&gt;" in out
    assert '<mark class="dhd-mark">uygun</mark>' in out
    assert '<mark class="dhd-mark">kafe</mark>' in out


def test_safe_external_link_blocks_javascript_scheme() -> None:
    """Yalnizca http/https linkleri a etiketi olarak uretilmelidir."""
    bad = safe_external_link_html("javascript:alert(1)")
    assert "<a " not in bad

    good = safe_external_link_html("https://example.com/kafe?q=1")
    assert 'rel="noopener noreferrer"' in good
    assert 'target="_blank"' in good


def test_similarity_pill_and_search_helpers() -> None:
    """Benzerlik rozeti, tarih araligi, filtre kurucu ve sayfalama dogru calismalidir."""
    assert "%91 Eşleşme" in similarity_pill_html(0.91)
    assert "dhd-badge--secondary" in similarity_pill_html(0.80)

    d_from, d_to = resolve_date_range("Son 7 Gün", today=date(2026, 12, 22))
    assert d_from == "2026-12-15"
    assert d_to == "2026-12-22"

    flt = build_search_filters(
        selected_types=["screenshot", "note"],
        date_preset="Son 30 Gün",
        selected_tags=["#kafe"],
    )
    assert flt.types == ("screenshot", "note")
    assert flt.tags == ("#kafe",)

    dummy_hits = [
        SearchHit(
            item=MemoryItem(id=i, item_type="note", title=f"Kayit {i}"),
            score=0.9,
            semantic=0.9,
            lexical=0.5,
            snippet="",
        )
        for i in range(15)
    ]
    page1, cur1, tot1 = paginate_hits(dummy_hits, 1, page_size=10)
    page2, cur2, tot2 = paginate_hits(dummy_hits, 2, page_size=10)
    assert len(page1) == 10 and cur1 == 1 and tot1 == 2
    assert len(page2) == 5 and cur2 == 2 and tot2 == 2
