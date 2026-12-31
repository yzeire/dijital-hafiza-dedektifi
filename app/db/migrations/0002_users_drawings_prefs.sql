-- Faz v2: Kullanici hesaplari, oturumlar, tema/arka plan tercihleri, cizim turu ve kullanici izolasyonu

PRAGMA foreign_keys = OFF;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    theme_mode TEXT NOT NULL DEFAULT 'dark'
        CHECK (theme_mode IN ('dark', 'light', 'system')),
    bg_type TEXT NOT NULL DEFAULT 'default'
        CHECK (bg_type IN ('default', 'preset', 'solid', 'gradient', 'custom')),
    bg_value TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    device_label TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_token
    ON auth_sessions (token_hash);

CREATE INDEX IF NOT EXISTS idx_sessions_user
    ON auth_sessions (user_id);

-- memory_items tablosunu 'drawing' turu ve user_id sutunu ile yeniden olustur (mevcut kayitlari koruyarak)
CREATE TABLE memory_items_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users (id) ON DELETE CASCADE,
    item_type TEXT NOT NULL CHECK (item_type IN ('screenshot', 'note', 'link', 'drawing')),
    title TEXT NOT NULL,
    content_text TEXT NOT NULL DEFAULT '',
    source_url TEXT,
    file_path TEXT,
    user_note TEXT NOT NULL DEFAULT '',
    record_date TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

INSERT INTO memory_items_v2 (
    id, user_id, item_type, title, content_text, source_url,
    file_path, user_note, record_date, created_at, updated_at
)
SELECT
    id, NULL, item_type, title, content_text, source_url,
    file_path, user_note, record_date, created_at, updated_at
FROM memory_items;

DROP TABLE memory_items;
ALTER TABLE memory_items_v2 RENAME TO memory_items;

CREATE INDEX IF NOT EXISTS idx_items_type_date
    ON memory_items (item_type, record_date);

CREATE INDEX IF NOT EXISTS idx_items_user_date
    ON memory_items (user_id, record_date);

PRAGMA foreign_keys = ON;
