"""Arama sorgusu temizleme, Turkce stop-word, tarih ipucu ve snippet yardimcilari."""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from datetime import date, timedelta

from app.core.models import MemoryItem
from app.core.text import normalize_tr
from app.db.fts import sanitize_fts_query as _base_sanitize_fts_query

MIN_QUERY_LENGTH: int = 2
MAX_QUERY_LENGTH: int = 500
MAX_FTS_TOKENS: int = 32
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)

# Sozcuksel skorda (FTS5) zayiflatilacak/cikarilacak Turkce baglayici sozcukler
TURKISH_STOP_WORDS: frozenset[str] = frozenset(
    {
        "ve",
        "veya",
        "ile",
        "icin",
        "için",
        "bir",
        "bu",
        "su",
        "şu",
        "o",
        "da",
        "de",
        "ki",
        "mi",
        "mı",
        "mu",
        "mü",
        "gecen",
        "geçen",
        "ay",
        "hafta",
        "dun",
        "dün",
        "bugun",
        "bugün",
        "arkadasimin",
        "arkadaşımın",
        "arkadasin",
        "arkadaşın",
        "onerdigi",
        "önerdiği",
        "bahsettigi",
        "bahsettiği",
        "paylastigi",
        "paylaştığı",
        "ilgili",
        "hakkinda",
        "hakkında",
        "olan",
        "gibi",
        "daha",
        "cok",
        "çok",
        "en",
        "ne",
        "nerede",
        "nasil",
        "nasıl",
        "hangi",
        "sey",
        "şey",
        "bana",
        "benim",
        "var",
        "mıydı",
        "miydi",
    }
)


def is_valid_query(query: str) -> bool:
    """Bos veya cok kisa sorgulari (< 2 anlamli karakter) eler."""
    cleaned = query.strip()
    if len(cleaned) < MIN_QUERY_LENGTH:
        return False
    return bool(_TOKEN_RE.search(cleaned))


def extract_lexical_tokens(query: str, *, strip_stopwords: bool = True) -> list[str]:
    """Sorgudan FTS5 ve snippet icin temizlenmis terimleri cikarir.

    Cok uzun sorgular MAX_QUERY_LENGTH ile, terim sayisi MAX_FTS_TOKENS ile sinirlanir.
    Stop-word'ler cikarildiktan sonra hic terim kalmazsa orijinal terimlere doner.
    """
    normalized = normalize_tr(query[:MAX_QUERY_LENGTH])
    tokens = [t for t in _TOKEN_RE.findall(normalized) if len(t) >= MIN_QUERY_LENGTH]
    if not tokens:
        return []
    if not strip_stopwords:
        return list(dict.fromkeys(tokens))[:MAX_FTS_TOKENS]
    meaningful = [t for t in tokens if t not in TURKISH_STOP_WORDS]
    return list(dict.fromkeys(meaningful or tokens))[:MAX_FTS_TOKENS]


def sanitize_fts_query(query: str, *, strip_stopwords: bool = True) -> str:
    """Kullanici sorgusunu FTS5 MATCH icin guvenli OR ifadesine donusturur.

    Ozel FTS5 operatorleri (*, OR, AND, NOT, NEAR, tirnaklar) etkisizlestirilir.
    """
    if not is_valid_query(query):
        return ""
    tokens = extract_lexical_tokens(query, strip_stopwords=strip_stopwords)
    if not tokens:
        return ""
    safe_terms = _base_sanitize_fts_query(" ".join(tokens)).split()
    if not safe_terms:
        return ""
    return " OR ".join(safe_terms)


def extract_date_hint(
    query: str,
    *,
    today: date | None = None,
) -> tuple[str, str] | None:
    """'gecen ay/hafta/dun/bugun' ifadelerinden skor artirici tarih araligi cikarir.

    Bu aralik kesinlikle sert filtre degil, yalnizca kucuk skor artirici olarak kullanilir.
    """
    norm = normalize_tr(query)
    if not norm:
        return None
    ref = today or date.today()
    if "bugün" in norm or "bugun" in norm:
        iso = ref.isoformat()
        return iso, iso
    if "dün" in norm or "dun" in norm:
        iso = (ref - timedelta(days=1)).isoformat()
        return iso, iso
    if "geçen hafta" in norm or "gecen hafta" in norm:
        return (ref - timedelta(days=14)).isoformat(), ref.isoformat()
    if "geçen ay" in norm or "gecen ay" in norm:
        return (ref - timedelta(days=45)).isoformat(), ref.isoformat()
    return None


def snippet(
    item: MemoryItem,
    ocr_text: str,
    tokens: Sequence[str],
    *,
    max_len: int = 180,
    escape_html: bool = True,
) -> tuple[str, str]:
    """Eslesen metin ozetini ve eslesme alanini (baslik/not/icerik/OCR/etiket) dondurur.

    Varsayilan olarak HTML-escape uygulanir; UI bileseni kendi escape'ini yapiyorsa
    `escape_html=False` ile ham metin alinabilir.
    """
    fields: tuple[tuple[str, str], ...] = (
        ("OCR", ocr_text),
        ("içerik", item.content_text),
        ("not", item.user_note),
        ("başlık", item.title),
        ("etiket", " ".join(item.tags)),
    )

    chosen_text = ""
    matched_in = ""
    norm_tokens = [normalize_tr(t) for t in tokens if t]

    for label, raw in fields:
        compact = " ".join(raw.split())
        if not compact:
            continue
        norm_field = normalize_tr(compact)
        if any(tok in norm_field for tok in norm_tokens):
            chosen_text = compact
            matched_in = label
            break

    if not chosen_text:
        for label, raw in fields:
            compact = " ".join(raw.split())
            if compact:
                chosen_text = compact
                matched_in = label
                break

    if len(chosen_text) > max_len:
        chosen_text = chosen_text[:max_len].rstrip() + "..."

    if escape_html:
        chosen_text = html.escape(chosen_text, quote=True)
    return chosen_text, matched_in
