"""
settings_manager.py
ShopSmart Retail - Application settings persistence.
Stores and retrieves all configurable app + ML settings in SQLite.
"""

import os
import sys
import json
import logging

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logger = logging.getLogger(__name__)

# ── Default settings ──────────────────────────────────────────────────────────
DEFAULTS = {
    # App
    "app_name":                "ShopSmart Retail",
    "app_theme":               "light",
    "app_language":            "en",
    "items_per_page":          "50",
    "auto_refresh_interval":   "30",
    "enable_notifications":    "true",
    "notification_sound":      "false",
    "sidebar_collapsed":       "false",

    # ML Model
    "tfidf_max_features":      "15000",
    "tfidf_ngram_min":         "1",
    "tfidf_ngram_max":         "2",
    "test_size":               "0.2",
    "nb_alpha":                "0.1",
    "lr_c":                    "5.0",
    "lr_max_iter":             "1000",
    "min_confidence_threshold":"0.60",
    "auto_retrain_enabled":    "false",
    "auto_retrain_threshold":  "500",

    # Prediction
    "save_predictions":        "true",
    "low_confidence_alert":    "true",
    "low_confidence_level":    "0.60",
    "max_top_predictions":     "3",

    # Export
    "default_export_format":   "csv",
    "include_description_export": "true",

    # Data Quality
    "min_title_length":        "5",
    "min_desc_length":         "10",
    "max_missing_pct":         "10",
    "flag_duplicates":         "true",
}


def get_all_settings() -> dict:
    """Return all settings as a flat dict, merging defaults with stored values."""
    try:
        from database.db import get_db
        with get_db() as conn:
            rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
        stored = {r["key"]: r["value"] for r in rows}
        return {**DEFAULTS, **stored}
    except Exception as e:
        logger.warning(f"Settings load failed: {e}")
        return dict(DEFAULTS)


def get_setting(key: str, default=None):
    """Get a single setting value."""
    settings = get_all_settings()
    return settings.get(key, default if default is not None else DEFAULTS.get(key))


def save_settings(updates: dict) -> bool:
    """Save multiple settings at once."""
    try:
        from database.db import get_db
        with get_db() as conn:
            for key, value in updates.items():
                conn.execute(
                    """INSERT INTO app_settings (key, value)
                       VALUES (?, ?)
                       ON CONFLICT(key) DO UPDATE SET value = excluded.value,
                       updated_at = datetime('now')""",
                    (key, str(value))
                )
        logger.info(f"Settings updated: {list(updates.keys())}")
        return True
    except Exception as e:
        logger.error(f"Settings save failed: {e}")
        return False


def reset_to_defaults() -> bool:
    """Reset all settings to factory defaults."""
    return save_settings(DEFAULTS)


def get_ml_config() -> dict:
    """Return ML-specific settings parsed to correct types."""
    s = get_all_settings()
    return {
        "tfidf_max_features": int(s.get("tfidf_max_features", 15000)),
        "tfidf_ngram_range": (int(s.get("tfidf_ngram_min", 1)), int(s.get("tfidf_ngram_max", 2))),
        "test_size": float(s.get("test_size", 0.2)),
        "nb_alpha": float(s.get("nb_alpha", 0.1)),
        "lr_c": float(s.get("lr_c", 5.0)),
        "lr_max_iter": int(s.get("lr_max_iter", 1000)),
        "min_confidence_threshold": float(s.get("min_confidence_threshold", 0.60)),
    }


def get_settings_grouped() -> dict:
    """Return settings organized into groups for the UI."""
    s = get_all_settings()
    return {
        "app": {k: v for k, v in s.items() if not any(k.startswith(p) for p in ["tfidf", "nb_", "lr_", "auto_retrain", "min_confidence", "max_top", "min_title", "min_desc", "max_missing", "flag_dup", "default_export", "include_desc", "save_pred", "low_conf", "auto_ret"])},
        "model": {k: v for k, v in s.items() if any(k.startswith(p) for p in ["tfidf", "nb_", "lr_", "test_size", "auto_retrain"])},
        "prediction": {k: v for k, v in s.items() if any(k.startswith(p) for p in ["save_pred", "low_conf", "max_top"])},
        "export": {k: v for k, v in s.items() if any(k.startswith(p) for p in ["default_export", "include_desc"])},
        "quality": {k: v for k, v in s.items() if any(k.startswith(p) for p in ["min_title", "min_desc", "max_miss", "flag_dup"])},
    }
