"""Faz 9 ve 12 olcumleri icin N adet sentetik (gercek olmayan) kayit uretir."""

from __future__ import annotations

import argparse
import sys
import time
from datetime import date, timedelta
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import DB_PATH  # noqa: E402
from app.core.text import normalize_tr  # noqa: E402
from app.db.connection import db_session  # noqa: E402
from app.db.migrate import run_migrations  # noqa: E402

_TOPICS: tuple[tuple[str, str, str, str], ...] = (
    (
        "Moda Kahve Atölyesi",
        "Öğrencilere filtre kahve 65 TL, ücretsiz priz ve sakin çalışma ortamı.",
        "Arkadaş önerisi, vize haftası için ideal",
        "kafe",
    ),
    (
        "Veritabanı Normalizasyon Notu",
        "3NF kuralları: geçişli bağımlılıkları kaldır, bileşik anahtar kullan.",
        "Veritabanı dersi 4. hafta özeti",
        "ders",
    ),
    (
        "Python Tip İpuçları Rehberi",
        "Protocol ve frozen dataclass ile katmanlar arası sözleşme tanımlama.",
        "Yazılım mimarisi okuma listesi",
        "yazılım",
    ),
    (
        "Beşiktaş Kütüphane Çalışma Saatleri",
        "Hafta içi 08:30-22:00 arası açık, sessiz kat 2. katta.",
        "Sınav dönemi alternatif mekân",
        "konum",
    ),
    (
        "Ev Yapımı Mercimek Çorbası",
        "Kırmızı mercimek, soğan, havuç, kimyon ve nane ile 25 dakikada hazır.",
        "Akşam yemeği tarifi",
        "tarif",
    ),
)

_ITEM_TYPES: tuple[str, ...] = ("screenshot", "note", "link")


def seed_synthetic(count: int = 500, db_path: Path | str = DB_PATH) -> float:
    """Belirtilen sayida sentetik kayit uretir ve gecen sureyi (saniye) dondurur."""
    start = time.perf_counter()
    run_migrations(db_path)

    base_date = date(2026, 12, 1)
    now_iso = "2026-12-22T12:00:00Z"

    with db_session(db_path) as conn:
        tag_ids: dict[str, int] = {}
        for _, _, _, tag_name in _TOPICS:
            conn.execute(
                """
                INSERT OR IGNORE INTO tags (name, color_hex, created_at)
                VALUES (?, ?, ?);
                """,
                (tag_name, "#2D2A5E", now_iso),
            )
            row = conn.execute("SELECT id FROM tags WHERE name = ?;", (tag_name,)).fetchone()
            tag_ids[tag_name] = int(row["id"])

        for idx in range(count):
            topic_title, topic_body, topic_note, tag_name = _TOPICS[idx % len(_TOPICS)]
            item_type = _ITEM_TYPES[idx % len(_ITEM_TYPES)]
            rec_date = (base_date - timedelta(days=idx % 90)).isoformat()
            title = f"{topic_title} #{idx + 1}"
            content_text = f"{topic_body} (Sentetik kayıt {idx + 1})"
            user_note = f"{topic_note} — örnek #{idx + 1}"
            source_url = f"https://example.invalid/kayit-{idx + 1}" if item_type == "link" else None
            file_path = (
                f"data/uploads/synthetic_{idx + 1}.png" if item_type == "screenshot" else None
            )

            cur = conn.execute(
                """
                INSERT INTO memory_items (
                    item_type, title, content_text, source_url, file_path,
                    user_note, record_date, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    item_type,
                    title,
                    content_text,
                    source_url,
                    file_path,
                    user_note,
                    rec_date,
                    now_iso,
                    now_iso,
                ),
            )
            item_id = int(cur.lastrowid)

            ocr_text = ""
            if item_type == "screenshot":
                ocr_text = f"OCR: {topic_body} İstanbul çay kafe #{idx + 1}"
                conn.execute(
                    """
                    INSERT INTO ocr_extractions (
                        item_id, ocr_engine, extracted_text,
                        confidence_score, language_code, processed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (item_id, "fake", ocr_text, 0.92, "tr", now_iso),
                )

            conn.execute(
                """
                INSERT OR IGNORE INTO item_tags (item_id, tag_id, assigned_at)
                VALUES (?, ?, ?);
                """,
                (item_id, tag_ids[tag_name], now_iso),
            )

            conn.execute(
                """
                INSERT INTO memory_fts (item_id, title, content_text, user_note, ocr_text)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    item_id,
                    normalize_tr(title),
                    normalize_tr(content_text),
                    normalize_tr(user_note),
                    normalize_tr(ocr_text),
                ),
            )

        conn.execute("ANALYZE;")

    return time.perf_counter() - start


def main() -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(description="Sentetik veritabani kayitlari uretir.")
    parser.add_argument(
        "--count", type=int, default=500, help="Uretilecek kayit sayisi (varsayilan: 500)"
    )
    parser.add_argument("--db-path", type=Path, default=DB_PATH, help="Hedef SQLite dosya yolu")
    args = parser.parse_args()

    elapsed = seed_synthetic(count=args.count, db_path=args.db_path)
    print(f"{args.count} sentetik kayıt {elapsed:.2f} sn içinde oluşturuldu.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
