"""
db.py
ShopSmart Retail - SQLite database connection and ORM-like helpers.
"""

import os
import sqlite3
import json
import logging
from contextlib import contextmanager
from datetime import datetime

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "shopsmart.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_db() as conn:
        with open(SCHEMA_PATH, "r") as f:
            conn.executescript(f.read())
    logger.info(f"Database initialized at {DB_PATH}")


# ─────────────────────────────────────────────
# Products
# ─────────────────────────────────────────────

def insert_product(title: str, description: str, category: str,
                   price: float = 0.0, rating: float = 0.0,
                   num_reviews: int = 0, source: str = "manual") -> int:
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO products (product_title, description, category, price, rating, num_reviews, source)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (title, description, category, price, rating, num_reviews, source)
        )
        return cur.lastrowid


def bulk_insert_products(records: list) -> int:
    """Insert multiple products. records = list of dicts."""
    with get_db() as conn:
        data = [
            (r.get("product_title", ""), r.get("description", ""),
             r.get("category", "Unknown"), r.get("price", 0.0),
             r.get("rating", 0.0), r.get("num_reviews", 0), "csv_upload")
            for r in records
        ]
        conn.executemany(
            """INSERT INTO products (product_title, description, category, price, rating, num_reviews, source)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            data
        )
        return len(data)


def get_products(page: int = 1, per_page: int = 50,
                 category: str = None, search: str = None) -> dict:
    offset = (page - 1) * per_page
    where_clauses = []
    params = []

    if category:
        where_clauses.append("category = ?")
        params.append(category)
    if search:
        where_clauses.append("(product_title LIKE ? OR description LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    with get_db() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM products {where_sql}", params
        ).fetchone()[0]

        rows = conn.execute(
            f"SELECT * FROM products {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [per_page, offset]
        ).fetchall()

    return {
        "products": [dict(r) for r in rows],
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }


def get_product_by_id(product_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def update_product(product_id: int, **fields) -> bool:
    allowed = {"product_title", "description", "category", "price", "rating", "num_reviews"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False
    updates["updated_at"] = datetime.now().isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [product_id]
    with get_db() as conn:
        conn.execute(f"UPDATE products SET {set_clause} WHERE id = ?", values)
    return True


def delete_product(product_id: int) -> bool:
    with get_db() as conn:
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return True


def get_category_distribution() -> dict:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT category, COUNT(*) as count FROM products GROUP BY category ORDER BY count DESC"
        ).fetchall()
    return {r["category"]: r["count"] for r in rows}


def get_total_products() -> int:
    with get_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]


# ─────────────────────────────────────────────
# Predictions
# ─────────────────────────────────────────────

def insert_prediction(title: str, description: str, predicted_category: str,
                      confidence: float, top_predictions: list,
                      model_version: str = "v1.0") -> int:
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO prediction_history
               (product_title, description, predicted_category, confidence, top_predictions, model_version)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (title, description, predicted_category, confidence,
             json.dumps(top_predictions), model_version)
        )
        return cur.lastrowid


def get_predictions(page: int = 1, per_page: int = 50,
                    category: str = None, search: str = None,
                    sort_by: str = "created_at", sort_order: str = "desc") -> dict:
    offset = (page - 1) * per_page
    where_clauses = []
    params = []

    if category:
        where_clauses.append("predicted_category = ?")
        params.append(category)
    if search:
        where_clauses.append("(product_title LIKE ? OR description LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
    allowed_sorts = {"created_at", "confidence", "predicted_category", "product_title"}
    sort_col = sort_by if sort_by in allowed_sorts else "created_at"
    order = "DESC" if sort_order.lower() == "desc" else "ASC"

    with get_db() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM prediction_history {where_sql}", params
        ).fetchone()[0]

        rows = conn.execute(
            f"""SELECT * FROM prediction_history {where_sql}
                ORDER BY {sort_col} {order} LIMIT ? OFFSET ?""",
            params + [per_page, offset]
        ).fetchall()

    results = []
    for r in rows:
        d = dict(r)
        try:
            d["top_predictions"] = json.loads(d.get("top_predictions", "[]"))
        except Exception:
            d["top_predictions"] = []
        results.append(d)

    return {
        "predictions": results,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }


def delete_prediction(pred_id: int) -> bool:
    with get_db() as conn:
        conn.execute("DELETE FROM prediction_history WHERE id = ?", (pred_id,))
    return True


def clear_all_predictions() -> int:
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM prediction_history").fetchone()[0]
        conn.execute("DELETE FROM prediction_history")
    return count


def get_prediction_stats() -> dict:
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM prediction_history").fetchone()[0]
        avg_conf = conn.execute(
            "SELECT AVG(confidence) FROM prediction_history"
        ).fetchone()[0] or 0
        by_cat = conn.execute(
            """SELECT predicted_category, COUNT(*) as count
               FROM prediction_history GROUP BY predicted_category ORDER BY count DESC"""
        ).fetchall()
        recent = conn.execute(
            """SELECT predicted_category, confidence, created_at, product_title
               FROM prediction_history ORDER BY created_at DESC LIMIT 10"""
        ).fetchall()
        daily = conn.execute(
            """SELECT DATE(created_at) as day, COUNT(*) as count
               FROM prediction_history
               WHERE created_at >= DATE('now', '-30 days')
               GROUP BY day ORDER BY day"""
        ).fetchall()

    return {
        "total_predictions": total,
        "avg_confidence": round(float(avg_conf), 4),
        "by_category": {r["predicted_category"]: r["count"] for r in by_cat},
        "recent": [dict(r) for r in recent],
        "daily_activity": {r["day"]: r["count"] for r in daily}
    }


# ─────────────────────────────────────────────
# Model Runs
# ─────────────────────────────────────────────

def insert_model_run(version: str, algorithm: str, accuracy: float,
                     precision_score: float, recall_score: float,
                     f1_score: float, training_size: int, num_categories: int) -> int:
    with get_db() as conn:
        # Mark all previous as inactive
        conn.execute("UPDATE model_runs SET status = 'inactive'")
        cur = conn.execute(
            """INSERT INTO model_runs
               (version, algorithm, accuracy, precision_score, recall_score,
                f1_score, training_size, num_categories, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')""",
            (version, algorithm, accuracy, precision_score, recall_score,
             f1_score, training_size, num_categories)
        )
        return cur.lastrowid


def get_model_runs() -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM model_runs ORDER BY trained_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_active_model_run() -> dict:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM model_runs WHERE status = 'active' ORDER BY trained_at DESC LIMIT 1"
        ).fetchone()
    return dict(row) if row else {}


# ─────────────────────────────────────────────
# Dashboard Stats
# ─────────────────────────────────────────────

def get_dashboard_stats() -> dict:
    import json as _json
    with get_db() as conn:
        total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        total_categories = conn.execute(
            "SELECT COUNT(DISTINCT category) FROM products"
        ).fetchone()[0]
        total_predictions = conn.execute(
            "SELECT COUNT(*) FROM prediction_history"
        ).fetchone()[0]
        active_model = conn.execute(
            "SELECT * FROM model_runs WHERE status = 'active' ORDER BY trained_at DESC LIMIT 1"
        ).fetchone()
        recent_preds = conn.execute(
            """SELECT product_title, predicted_category, confidence, created_at
               FROM prediction_history ORDER BY created_at DESC LIMIT 5"""
        ).fetchall()
        cat_dist = conn.execute(
            "SELECT category, COUNT(*) as count FROM products GROUP BY category ORDER BY count DESC"
        ).fetchall()

    model_accuracy = active_model["accuracy"] if active_model else 0
    model_version = active_model["version"] if active_model else "N/A"

    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "model_accuracy": round(float(model_accuracy), 4) if model_accuracy else 0,
        "model_accuracy_pct": f"{model_accuracy * 100:.2f}%" if model_accuracy else "N/A",
        "total_predictions": total_predictions,
        "model_version": model_version,
        "category_distribution": {r["category"]: r["count"] for r in cat_dist},
        "recent_predictions": [dict(r) for r in recent_preds]
    }
