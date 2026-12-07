"""
audit_log.py
ShopSmart Retail - Audit logging service.
Tracks every user action: predictions, CRUD, training, exports, settings changes.
"""

import os
import sys
import json
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logger = logging.getLogger(__name__)

# Action categories
ACTION_PREDICT        = "PREDICTION"
ACTION_PRODUCT_CREATE = "PRODUCT_CREATE"
ACTION_PRODUCT_UPDATE = "PRODUCT_UPDATE"
ACTION_PRODUCT_DELETE = "PRODUCT_DELETE"
ACTION_DATASET_UPLOAD = "DATASET_UPLOAD"
ACTION_DATASET_IMPORT = "DATASET_IMPORT"
ACTION_MODEL_TRAIN    = "MODEL_TRAIN"
ACTION_MODEL_EVALUATE = "MODEL_EVALUATE"
ACTION_EXPORT         = "EXPORT"
ACTION_SETTINGS       = "SETTINGS_CHANGE"
ACTION_BULK_DELETE    = "BULK_DELETE"
ACTION_HISTORY_CLEAR  = "HISTORY_CLEAR"
ACTION_NOTIFICATION   = "NOTIFICATION"


def log_action(action: str, description: str, details: dict = None,
               user: str = "admin", status: str = "success",
               ip_address: str = "127.0.0.1") -> int:
    """
    Insert an audit log entry. Returns the new record ID.
    """
    try:
        from database.db import get_db
        with get_db() as conn:
            cur = conn.execute(
                """INSERT INTO audit_log
                   (action, description, details, user, status, ip_address)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (action, description,
                 json.dumps(details or {}),
                 user, status, ip_address)
            )
            return cur.lastrowid
    except Exception as e:
        logger.warning(f"Audit log write failed: {e}")
        return -1


def get_audit_logs(page: int = 1, per_page: int = 50,
                   action_filter: str = None,
                   search: str = None,
                   date_from: str = None,
                   date_to: str = None,
                   status_filter: str = None) -> dict:
    """Retrieve paginated audit logs with optional filters."""
    from database.db import get_db
    offset = (page - 1) * per_page
    where_clauses = []
    params = []

    if action_filter:
        where_clauses.append("action = ?")
        params.append(action_filter)
    if search:
        where_clauses.append("(description LIKE ? OR user LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
    if date_from:
        where_clauses.append("created_at >= ?")
        params.append(date_from)
    if date_to:
        where_clauses.append("created_at <= ?")
        params.append(date_to + " 23:59:59")
    if status_filter:
        where_clauses.append("status = ?")
        params.append(status_filter)

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    with get_db() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM audit_log {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""SELECT * FROM audit_log {where_sql}
                ORDER BY created_at DESC LIMIT ? OFFSET ?""",
            params + [per_page, offset]
        ).fetchall()

    logs = []
    for r in rows:
        d = dict(r)
        try:
            d["details"] = json.loads(d.get("details", "{}"))
        except Exception:
            d["details"] = {}
        logs.append(d)

    return {
        "logs": logs,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, (total + per_page - 1) // per_page)
    }


def get_audit_summary() -> dict:
    """Return action counts grouped by type for the dashboard."""
    from database.db import get_db
    with get_db() as conn:
        rows = conn.execute(
            """SELECT action, COUNT(*) as count,
                      SUM(CASE WHEN status='success' THEN 1 ELSE 0 END) as success_count
               FROM audit_log
               GROUP BY action ORDER BY count DESC"""
        ).fetchall()
        recent = conn.execute(
            "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 10"
        ).fetchall()
        today = conn.execute(
            """SELECT COUNT(*) FROM audit_log
               WHERE DATE(created_at) = DATE('now')"""
        ).fetchone()[0]

    summary = {
        "by_action": {r["action"]: {"count": r["count"], "success": r["success_count"]} for r in rows},
        "total_actions": sum(r["count"] for r in rows),
        "today_actions": today,
        "recent": [dict(r) for r in recent]
    }
    return summary


def clear_audit_logs(days_older_than: int = None) -> int:
    """Clear audit logs, optionally only older than N days."""
    from database.db import get_db
    with get_db() as conn:
        if days_older_than:
            count = conn.execute(
                f"SELECT COUNT(*) FROM audit_log WHERE created_at < DATE('now', '-{days_older_than} days')"
            ).fetchone()[0]
            conn.execute(
                f"DELETE FROM audit_log WHERE created_at < DATE('now', '-{days_older_than} days')"
            )
        else:
            count = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
            conn.execute("DELETE FROM audit_log")
    return count
