CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    name TEXT NOT NULL,
    area TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    target_value REAL,
    target_unit TEXT,
    schedule TEXT,
    frequency TEXT NOT NULL DEFAULT 'daily',
    frequency_interval INTEGER NOT NULL DEFAULT 1,
    weekdays TEXT,
    time_of_day TEXT NOT NULL DEFAULT 'anytime',
    scheduled_time TEXT,
    start_date TEXT,
    position INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_items_type_status
ON items(type, status);

CREATE INDEX IF NOT EXISTS idx_items_area
ON items(area);

CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER,
    type TEXT NOT NULL,
    log_date TEXT NOT NULL,
    title TEXT NOT NULL,
    value REAL,
    unit TEXT,
    notes TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT,
    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_type_date
ON logs(type, log_date);

CREATE INDEX IF NOT EXISTS idx_logs_item_date
ON logs(item_id, log_date);

CREATE UNIQUE INDEX IF NOT EXISTS idx_logs_daily_state
ON logs(item_id, log_date)
WHERE item_id IS NOT NULL AND type IN ('routine_done', 'routine_skipped', 'supplement_taken', 'supplement_skipped', 'action_done', 'action_skipped');

CREATE UNIQUE INDEX IF NOT EXISTS idx_logs_action_state
ON logs(item_id)
WHERE item_id IS NOT NULL AND type IN ('action_done', 'action_skipped');

CREATE UNIQUE INDEX IF NOT EXISTS idx_logs_daily_checkin
ON logs(log_date)
WHERE type = 'checkin';

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS schema_meta (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
