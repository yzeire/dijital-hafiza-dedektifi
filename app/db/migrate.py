"""PRAGMA user_version tabanli surumlu veritabani migrasyon calistiricisi."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.config import DB_PATH
from app.core.exceptions import StorageError
from app.db.connection import get_connection

MIGRATIONS_DIR: Path = Path(__file__).resolve().parent / "migrations"


def _discover_migrations(migrations_dir: Path) -> list[tuple[int, Path]]:
    """Dizin icindeki NNNN_*.sql dosyalarini surum sirasina gore listeler."""
    items: list[tuple[int, Path]] = []
    if not migrations_dir.exists():
        return items
    for sql_file in sorted(migrations_dir.glob("*.sql")):
        prefix = sql_file.stem.split("_", maxsplit=1)[0]
        if prefix.isdigit():
            items.append((int(prefix), sql_file))
    items.sort(key=lambda pair: pair[0])
    return items


def run_migrations(
    db_path: Path | str = DB_PATH,
    migrations_dir: Path = MIGRATIONS_DIR,
) -> int:
    """Bekleyen migrasyonlari uygular ve guncel user_version degerini dondurur."""
    conn = get_connection(db_path)
    try:
        current_version = int(conn.execute("PRAGMA user_version;").fetchone()[0])
        for version, sql_path in _discover_migrations(migrations_dir):
            if version <= current_version:
                continue
            sql_script = sql_path.read_text(encoding="utf-8")
            with conn:
                conn.executescript(sql_script)
                # executescript kendi commit'ini yaptiktan sonra PRAGMA guncellenir
                conn.execute(f"PRAGMA user_version = {int(version)};")
            current_version = version
        conn.execute("ANALYZE;")
        conn.execute("PRAGMA optimize;")
        return current_version
    except sqlite3.Error as exc:
        raise StorageError(
            "Veritabanı şeması güncellenemedi. Devam etmeden önce data/ klasörünü yedekleyin."
        ) from exc
    finally:
        conn.close()
