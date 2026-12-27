"""SQLite baglanti fabrikasi, pragma yapilandirmasi ve islem yoneticisi."""

from __future__ import annotations

import contextlib
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.core.config import DB_PATH
from app.core.exceptions import StorageError


def get_connection(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    """WAL, foreign_keys ve busy_timeout etkin SQLite baglantisi dondurur."""
    path_str = str(db_path)
    if path_str != ":memory:":
        parent = Path(path_str).parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "nt":
            with contextlib.suppress(OSError):
                os.chmod(parent, 0o700)
    try:
        conn = sqlite3.connect(path_str, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA temp_store = MEMORY;")
        conn.execute("PRAGMA cache_size = -16000;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn
    except sqlite3.Error as exc:
        raise StorageError(
            "Yerel veritabanına bağlanılamadı. Dosya izinlerini kontrol edin."
        ) from exc


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Verilen baglanti uzerinde atomik islem (commit/rollback) saglar."""
    try:
        yield conn
        conn.commit()
    except StorageError:
        conn.rollback()
        raise
    except sqlite3.Error as exc:
        conn.rollback()
        raise StorageError("Veritabanı işlemi tamamlanamadı. Değişiklikler geri alındı.") from exc
    except Exception:
        conn.rollback()
        raise


@contextmanager
def db_session(db_path: Path | str = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Baglanti acar, islem yonetir ve cikista baglantiyi kapatir."""
    conn = get_connection(db_path)
    try:
        with transaction(conn):
            yield conn
    finally:
        conn.close()
