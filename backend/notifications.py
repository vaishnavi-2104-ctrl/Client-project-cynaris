"""
notifications.py
ShopSmart Retail - Notification system.
Creates, retrieves, marks-read, and manages alerts for the notification center.
"""

import os
import sys
import json
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logger = logging.getLogger(__name__)

# Notification types
NOTIF_SUCCESS = "success"
NOTIF_WARNING = "warning"
NOTIF_ERROR   = "error"
NOTIF_INFO    = "info"

# Notification categories
CAT_TRAINING  = "training"
CAT_PREDICT   = "prediction"
CAT_DATASET   = "dataset"
CAT_EXPORT    = "export"
CAT_SYSTEM    = "system"
CAT_MODEL     = "model"


def create_notification(title: str, message: str,
                        notif_type: str = NOTIF_INFO,
                        category: str = CAT_SYSTEM,
                        action_url: str = None) -> int:
    """Create a new notification. Returns new record ID."""
    try:
        from database.db import get_db
        with get_db() as conn:
            cur = conn.execute(
                """INSERT INTO notifications
                   (title, message, type, category, action_url, is_read)
                   VALUES (?, ?, ?, ?, ?, 0)""",
                (title, message, notif_type, category, action_url or "")
            )
            return cur.lastrowid
    except Exception as e:
        logger.warning(f"Notification create failed: {e}")
        return -1


def get_notifications(page: int = 1, per_page: int = 30,
                      unread_only: bool = False,
                      category: str = None) -> dict:
    """Retrieve paginated notifications."""
    from database.db import get_db
    offset = (page - 1) * per_page
    where = []
    params = []
    if unread_only:
        where.append("is_read = 0")
    if category:
        where.append("category = ?")
        params.append(category)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    with get_db() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM notifications {where_sql}", params
        ).fetchone()[0]
        unread_count = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
        ).fetchone()[0]
        rows = conn.execute(
            f"""SELECT * FROM notifications {where_sql}
                ORDER BY created_at DESC LIMIT ? OFFSET ?""",
            params + [per_page, offset]
        ).fetchall()

    return {
        "notifications": [dict(r) for r in rows],
        "total": total,
        "unread_count": unread_count,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, (total + per_page - 1) // per_page)
    }


def mark_read(notif_id: int = None) -> bool:
    """Mark one or all notifications as read."""
    from database.db import get_db
    with get_db() as conn:
        if notif_id:
            conn.execute(
                "UPDATE notifications SET is_read = 1, read_at = ? WHERE id = ?",
                (datetime.now().isoformat(), notif_id)
            )
        else:
            conn.execute(
                "UPDATE notifications SET is_read = 1, read_at = ?",
                (datetime.now().isoformat(),)
            )
    return True


def delete_notification(notif_id: int) -> bool:
    from database.db import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM notifications WHERE id = ?", (notif_id,))
    return True


def clear_all_notifications() -> int:
    from database.db import get_db
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0]
        conn.execute("DELETE FROM notifications")
    return count


def get_unread_count() -> int:
    from database.db import get_db
    with get_db() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
        ).fetchone()[0]


# ── Auto-generate system notifications ───────────────────────────────────────

def notify_training_complete(model_name: str, accuracy: float, version: str):
    create_notification(
        title="Model Training Complete",
        message=f"{model_name} trained successfully. Accuracy: {accuracy*100:.2f}% | Version: {version}",
        notif_type=NOTIF_SUCCESS, category=CAT_TRAINING,
        action_url="/model-management"
    )


def notify_training_failed(error: str):
    create_notification(
        title="Model Training Failed",
        message=f"Training error: {error[:120]}",
        notif_type=NOTIF_ERROR, category=CAT_TRAINING,
        action_url="/model-management"
    )


def notify_low_confidence(product_title: str, confidence: float):
    if confidence < 0.60:
        create_notification(
            title="Low Confidence Prediction",
            message=f'"{product_title[:60]}" predicted with only {confidence*100:.1f}% confidence.',
            notif_type=NOTIF_WARNING, category=CAT_PREDICT,
            action_url="/history"
        )


def notify_dataset_uploaded(filename: str, rows: int):
    create_notification(
        title="Dataset Uploaded",
        message=f"{filename} uploaded successfully with {rows:,} records.",
        notif_type=NOTIF_INFO, category=CAT_DATASET,
        action_url="/dataset"
    )


def notify_export_ready(export_type: str, filename: str):
    create_notification(
        title="Export Ready",
        message=f"{export_type} export '{filename}' is ready to download.",
        notif_type=NOTIF_SUCCESS, category=CAT_EXPORT,
        action_url="/export-center"
    )
