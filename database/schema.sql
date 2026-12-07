-- ShopSmart Retail Database Schema
-- SQLite

PRAGMA foreign_keys = ON;

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_title TEXT NOT NULL,
    description TEXT DEFAULT '',
    category TEXT NOT NULL,
    price REAL DEFAULT 0.0,
    rating REAL DEFAULT 0.0,
    num_reviews INTEGER DEFAULT 0,
    source TEXT DEFAULT 'manual',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Prediction history
CREATE TABLE IF NOT EXISTS prediction_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_title TEXT NOT NULL,
    description TEXT DEFAULT '',
    predicted_category TEXT NOT NULL,
    confidence REAL NOT NULL,
    top_predictions TEXT DEFAULT '[]',
    model_version TEXT DEFAULT 'v1.0',
    created_at TEXT DEFAULT (datetime('now'))
);

-- Model training runs
CREATE TABLE IF NOT EXISTS model_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    accuracy REAL,
    precision_score REAL,
    recall_score REAL,
    f1_score REAL,
    training_size INTEGER,
    num_categories INTEGER,
    status TEXT DEFAULT 'active',
    trained_at TEXT DEFAULT (datetime('now'))
);

-- Dataset uploads
CREATE TABLE IF NOT EXISTS dataset_uploads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    original_filename TEXT,
    total_rows INTEGER,
    total_columns INTEGER,
    categories TEXT DEFAULT '[]',
    status TEXT DEFAULT 'uploaded',
    uploaded_at TEXT DEFAULT (datetime('now'))
);

-- App settings/metrics cache
CREATE TABLE IF NOT EXISTS app_metrics (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Audit log
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    description TEXT NOT NULL,
    details TEXT DEFAULT '{}',
    user TEXT DEFAULT 'admin',
    status TEXT DEFAULT 'success',
    ip_address TEXT DEFAULT '127.0.0.1',
    created_at TEXT DEFAULT (datetime('now'))
);

-- Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT DEFAULT 'info',
    category TEXT DEFAULT 'system',
    action_url TEXT DEFAULT '',
    is_read INTEGER DEFAULT 0,
    read_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- App settings (key-value store)
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Export job tracking
CREATE TABLE IF NOT EXISTS export_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    export_type TEXT NOT NULL,
    filename TEXT NOT NULL,
    record_count INTEGER DEFAULT 0,
    format TEXT DEFAULT 'csv',
    status TEXT DEFAULT 'completed',
    created_at TEXT DEFAULT (datetime('now'))
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_predictions_category ON prediction_history(predicted_category);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON prediction_history(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);
CREATE INDEX IF NOT EXISTS idx_notif_read ON notifications(is_read);
CREATE INDEX IF NOT EXISTS idx_notif_created ON notifications(created_at);
