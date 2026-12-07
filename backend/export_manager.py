"""
export_manager.py
ShopSmart Retail - Export center.
Generates CSV, JSON, and Excel exports for products, predictions, reports, and audit logs.
"""

import os
import sys
import json
import csv
import io
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

EXPORTS_DIR = os.path.join(BASE_DIR, "outputs", "exports")
os.makedirs(EXPORTS_DIR, exist_ok=True)

logger = logging.getLogger(__name__)


def _timestamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


# ── CSV Exports ───────────────────────────────────────────────────────────────

def export_products_csv() -> tuple:
    """Export all products as CSV. Returns (filename, csv_string)."""
    from database.db import get_products
    result = get_products(page=1, per_page=100000)
    products = result["products"]
    if not products:
        return None, None

    output = io.StringIO()
    fieldnames = ["id", "product_title", "description", "category",
                  "price", "rating", "num_reviews", "source", "created_at"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(products)

    fname = f"products_export_{_timestamp()}.csv"
    _save_export_record("Products CSV", fname, len(products), "csv")
    return fname, output.getvalue()


def export_predictions_csv(category: str = None, date_from: str = None,
                           date_to: str = None) -> tuple:
    """Export prediction history as CSV."""
    from database.db import get_predictions
    result = get_predictions(page=1, per_page=100000, category=category)
    predictions = result["predictions"]

    output = io.StringIO()
    fieldnames = ["id", "product_title", "description", "predicted_category",
                  "confidence", "model_version", "created_at"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for p in predictions:
        p.pop("top_predictions", None)
        writer.writerow(p)

    fname = f"predictions_export_{_timestamp()}.csv"
    _save_export_record("Predictions CSV", fname, len(predictions), "csv")
    return fname, output.getvalue()


def export_audit_csv() -> tuple:
    """Export audit log as CSV."""
    from backend.audit_log import get_audit_logs
    result = get_audit_logs(page=1, per_page=100000)
    logs = result["logs"]

    output = io.StringIO()
    fieldnames = ["id", "action", "description", "user", "status", "ip_address", "created_at"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(logs)

    fname = f"audit_log_export_{_timestamp()}.csv"
    _save_export_record("Audit Log CSV", fname, len(logs), "csv")
    return fname, output.getvalue()


# ── JSON Exports ──────────────────────────────────────────────────────────────

def export_products_json() -> tuple:
    from database.db import get_products
    result = get_products(page=1, per_page=100000)
    products = result["products"]
    fname = f"products_export_{_timestamp()}.json"
    data = json.dumps({"exported_at": datetime.now().isoformat(), "total": len(products), "products": products}, indent=2, default=str)
    _save_export_record("Products JSON", fname, len(products), "json")
    return fname, data


def export_predictions_json() -> tuple:
    from database.db import get_predictions
    result = get_predictions(page=1, per_page=100000)
    preds = result["predictions"]
    fname = f"predictions_export_{_timestamp()}.json"
    data = json.dumps({"exported_at": datetime.now().isoformat(), "total": len(preds), "predictions": preds}, indent=2, default=str)
    _save_export_record("Predictions JSON", fname, len(preds), "json")
    return fname, data


def export_model_report_json() -> tuple:
    """Export full model metadata and comparison as JSON."""
    from ml.model_comparison import get_analytics_summary
    summary = get_analytics_summary()
    fname = f"model_report_{_timestamp()}.json"
    data = json.dumps({"exported_at": datetime.now().isoformat(), "report": summary}, indent=2, default=str)
    _save_export_record("Model Report JSON", fname, 1, "json")
    return fname, data


# ── Excel Export (using openpyxl if available, fallback CSV) ─────────────────

def export_full_excel() -> tuple:
    """Export products + predictions + model info into a multi-sheet Excel file."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from database.db import get_products, get_predictions

        wb = openpyxl.Workbook()

        # ── Sheet 1: Products
        ws_prod = wb.active
        ws_prod.title = "Products"
        prod_headers = ["ID", "Product Title", "Description", "Category", "Price", "Rating", "Reviews", "Created At"]
        for col, h in enumerate(prod_headers, 1):
            cell = ws_prod.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="4361EE")
            cell.alignment = Alignment(horizontal="center")

        products = get_products(page=1, per_page=100000)["products"]
        for row_idx, p in enumerate(products, 2):
            ws_prod.cell(row=row_idx, column=1, value=p.get("id"))
            ws_prod.cell(row=row_idx, column=2, value=p.get("product_title", ""))
            ws_prod.cell(row=row_idx, column=3, value=(p.get("description") or "")[:200])
            ws_prod.cell(row=row_idx, column=4, value=p.get("category", ""))
            ws_prod.cell(row=row_idx, column=5, value=p.get("price", 0))
            ws_prod.cell(row=row_idx, column=6, value=p.get("rating", 0))
            ws_prod.cell(row=row_idx, column=7, value=p.get("num_reviews", 0))
            ws_prod.cell(row=row_idx, column=8, value=p.get("created_at", ""))
        ws_prod.column_dimensions["B"].width = 40
        ws_prod.column_dimensions["C"].width = 50
        ws_prod.column_dimensions["D"].width = 25

        # ── Sheet 2: Predictions
        ws_pred = wb.create_sheet("Predictions")
        pred_headers = ["ID", "Product Title", "Predicted Category", "Confidence %", "Model Version", "Timestamp"]
        for col, h in enumerate(pred_headers, 1):
            cell = ws_pred.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="7209B7")
            cell.alignment = Alignment(horizontal="center")

        preds = get_predictions(page=1, per_page=100000)["predictions"]
        for row_idx, p in enumerate(preds, 2):
            ws_pred.cell(row=row_idx, column=1, value=p.get("id"))
            ws_pred.cell(row=row_idx, column=2, value=p.get("product_title", ""))
            ws_pred.cell(row=row_idx, column=3, value=p.get("predicted_category", ""))
            ws_pred.cell(row=row_idx, column=4, value=round(p.get("confidence", 0) * 100, 2))
            ws_pred.cell(row=row_idx, column=5, value=p.get("model_version", ""))
            ws_pred.cell(row=row_idx, column=6, value=p.get("created_at", ""))
        ws_pred.column_dimensions["B"].width = 40

        # ── Sheet 3: Model Info
        ws_model = wb.create_sheet("Model Info")
        try:
            from ml.model_comparison import get_analytics_summary
            summary = get_analytics_summary()
            cm = summary.get("current_model", {})
            info_rows = [
                ("Algorithm", cm.get("algorithm", "N/A")),
                ("Version", cm.get("version", "N/A")),
                ("Accuracy", f"{cm.get('accuracy', 0)*100:.2f}%"),
                ("Precision", f"{cm.get('precision', 0)*100:.2f}%"),
                ("Recall", f"{cm.get('recall', 0)*100:.2f}%"),
                ("F1 Score", f"{cm.get('f1_score', 0)*100:.2f}%"),
                ("Training Size", cm.get("training_dataset_size", 0)),
                ("Categories", cm.get("num_categories", 0)),
                ("Trained At", cm.get("trained_at", "N/A")),
            ]
            ws_model.cell(row=1, column=1, value="Metric").font = Font(bold=True)
            ws_model.cell(row=1, column=2, value="Value").font = Font(bold=True)
            for row_idx, (k, v) in enumerate(info_rows, 2):
                ws_model.cell(row=row_idx, column=1, value=k)
                ws_model.cell(row=row_idx, column=2, value=str(v))
            ws_model.column_dimensions["A"].width = 20
            ws_model.column_dimensions["B"].width = 25
        except Exception:
            pass

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        fname = f"shopsmart_full_export_{_timestamp()}.xlsx"
        _save_export_record("Full Excel Export", fname, len(products) + len(preds), "excel")
        return fname, output.getvalue(), "excel"

    except ImportError:
        # Fallback to CSV if openpyxl not installed
        fname, data = export_products_csv()
        return fname, data.encode("utf-8"), "csv"


# ── Report Summary ────────────────────────────────────────────────────────────

def generate_summary_report() -> dict:
    """Generate a comprehensive summary report dict for the reports page."""
    from database.db import (get_total_products, get_category_distribution,
                              get_prediction_stats, get_model_runs)
    from ml.model_comparison import get_analytics_summary

    try:
        analytics = get_analytics_summary()
    except Exception:
        analytics = {}

    pred_stats  = get_prediction_stats()
    cat_dist    = get_category_distribution()
    model_runs  = get_model_runs()
    total_prods = get_total_products()

    return {
        "generated_at": datetime.now().isoformat(),
        "overview": {
            "total_products": total_prods,
            "total_categories": len(cat_dist),
            "total_predictions": pred_stats.get("total_predictions", 0),
            "avg_confidence": pred_stats.get("avg_confidence", 0),
            "total_model_versions": len(model_runs)
        },
        "model": analytics.get("current_model", {}),
        "comparison": analytics.get("model_comparison", {}),
        "category_distribution": cat_dist,
        "prediction_by_category": pred_stats.get("by_category", {}),
        "per_category_performance": analytics.get("per_category", {}),
        "version_history": analytics.get("version_history", []),
        "daily_activity": pred_stats.get("daily_activity", {})
    }


# ── Export Records (tracking) ─────────────────────────────────────────────────

def _save_export_record(export_type: str, filename: str, record_count: int, fmt: str):
    try:
        from database.db import get_db
        with get_db() as conn:
            conn.execute(
                """INSERT INTO export_jobs (export_type, filename, record_count, format, status)
                   VALUES (?, ?, ?, ?, 'completed')""",
                (export_type, filename, record_count, fmt)
            )
    except Exception as e:
        logger.warning(f"Export record save failed: {e}")


def get_export_history(limit: int = 20) -> list:
    try:
        from database.db import get_db
        with get_db() as conn:
            rows = conn.execute(
                "SELECT * FROM export_jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []
