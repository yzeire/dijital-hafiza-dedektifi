-- Faz 03: 5 tablolu 3NF SQLite semasi ve FTS5 sanal indeksi (Tablo 6.1)

CREATE TABLE IF NOT EXISTS memory_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type TEXT NOT NULL CHECK (item_type IN ('screenshot', 'note', 'link')),
    title TEXT NOT NULL,
    content_text TEXT NOT NULL DEFAULT '',
    source_url TEXT,
    file_path TEXT,
    user_note TEXT NOT NULL DEFAULT '',
    record_date TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ocr_extractions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL UNIQUE REFERENCES memory_items (id) ON DELETE CASCADE,
    ocr_engine TEXT NOT NULL,
    extracted_text TEXT NOT NULL DEFAULT '',
    confidence_score REAL NOT NULL DEFAULT 0.0,
    language_code TEXT NOT NULL DEFAULT 'tr',
    processed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS item_embeddings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES memory_items (id) ON DELETE CASCADE,
    model_name TEXT NOT NULL,
    vector_dim INTEGER NOT NULL,
    embedding_blob BLOB NOT NULL,
    text_hash TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (item_id, model_name)
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    color_hex TEXT NOT NULL DEFAULT '#2D2A5E',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS item_tags (
    item_id INTEGER NOT NULL REFERENCES memory_items (id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    assigned_at TEXT NOT NULL,
    PRIMARY KEY (item_id, tag_id)
);

CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5 (
    item_id UNINDEXED,
    title,
    content_text,
    user_note,
    ocr_text,
    tokenize = 'unicode61 remove_diacritics 2'
);

CREATE INDEX IF NOT EXISTS idx_items_type_date
    ON memory_items (item_type, record_date);

CREATE INDEX IF NOT EXISTS idx_item_tags_tag
    ON item_tags (tag_id);
