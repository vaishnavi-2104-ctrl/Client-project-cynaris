"""
routes.py
ShopSmart Retail - All Flask REST API route definitions.
Registered as a Blueprint on the main app.
"""

import os
import sys
import json
import csv
import io
import logging
from datetime import datetime

from flask import (
    Blueprint, request, jsonify, send_from_directory,
    send_file, Response, stream_with_context
)
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from backend.utils import (
    success_response, error_response, allowed_file,
    safe_filename, validate_csv_dataframe, dataframe_to_csv_string
)
from backend.prediction import (
    make_prediction, make_batch_predictions,
    get_prediction_analytics, reload_model
)
from backend.model_manager import (
    start_training, get_training_state,
    get_progress_events, get_model_info
)
from database.db import (
    get_dashboard_stats, get_products, get_product_by_id,
    insert_product, update_product, delete_product,
    get_category_distribution, get_total_products,
    get_predictions, delete_prediction, clear_all_predictions,
    get_prediction_stats, bulk_insert_products, get_model_runs
)

logger = logging.getLogger(__name__)
api = Blueprint("api", __name__, url_prefix="/api")

UPLOAD_FOLDER = os.path.join(BASE_DIR, "dataset", "uploads")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


# ═══════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════

@api.route("/dashboard/stats", methods=["GET"])
def dashboard_stats():
    try:
        stats = get_dashboard_stats()
        # Enrich with prediction stats
        pred_stats = get_prediction_stats()
        stats["avg_confidence"] = pred_stats.get("avg_confidence", 0)
        stats["prediction_by_category"] = pred_stats.get("by_category", {})
        stats["daily_activity"] = pred_stats.get("daily_activity", {})
        return success_response(stats)
    except Exception as e:
        logger.exception(e)
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════
# PRODUCTS / DATASET
# ═══════════════════════════════════════════════════════

@api.route("/products", methods=["GET"])
def list_products():
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 50)), 200)
        category = request.args.get("category", "").strip() or None
        search = request.args.get("search", "").strip() or None
        result = get_products(page, per_page, category, search)
        return success_response(result)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    product = get_product_by_id(product_id)
    if not product:
        return error_response("Product not found", 404)
    return success_response(product)


@api.route("/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}
    title = (data.get("product_title") or data.get("title", "")).strip()
    description = data.get("description", "").strip()
    category = data.get("category", "").strip()

    if not title:
        return error_response("product_title is required", 400)
    if not category:
        return error_response("category is required", 400)

    try:
        pid = insert_product(
            title=title,
            description=description,
            category=category,
            price=float(data.get("price", 0)),
            rating=float(data.get("rating", 0)),
            num_reviews=int(data.get("num_reviews", 0))
        )
        return success_response({"id": pid}, "Product created successfully", 201)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/<int:product_id>", methods=["PUT"])
def update_product_route(product_id):
    data = request.get_json(silent=True) or {}
    if not get_product_by_id(product_id):
        return error_response("Product not found", 404)
    try:
        success = update_product(product_id, **data)
        if success:
            return success_response(message="Product updated successfully")
        return error_response("No valid fields to update", 400)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product_route(product_id):
    if not get_product_by_id(product_id):
        return error_response("Product not found", 404)
    try:
        delete_product(product_id)
        return success_response(message="Product deleted successfully")
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/categories", methods=["GET"])
def list_categories():
    try:
        dist = get_category_distribution()
        return success_response({
            "categories": list(dist.keys()),
            "distribution": dist,
            "total_categories": len(dist)
        })
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/stats", methods=["GET"])
def product_stats():
    try:
        total = get_total_products()
        dist = get_category_distribution()
        return success_response({
            "total_products": total,
            "total_categories": len(dist),
            "category_distribution": dist
        })
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/products/download", methods=["GET"])
def download_products():
    try:
        result = get_products(page=1, per_page=100000)
        products = result["products"]
        if not products:
            return error_response("No products to download", 404)
        df = pd.DataFrame(products)
        csv_str = dataframe_to_csv_string(df)
        return Response(
            csv_str,
            mimetype="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="products_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
            }
        )
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════
# DATASET UPLOAD
# ═══════════════════════════════════════════════════════

@api.route("/dataset/upload", methods=["POST"])
def upload_dataset():
    if "file" not in request.files:
        return error_response("No file provided", 400)

    file = request.files["file"]
    if not file.filename:
        return error_response("No file selected", 400)
    if not allowed_file(file.filename):
        return error_response("Only CSV files are allowed", 400)

    try:
        df = pd.read_csv(file)
        validation = validate_csv_dataframe(df)

        if not validation["valid"]:
            return error_response(
                "Dataset validation failed",
                400,
                {"errors": validation["errors"], "warnings": validation["warnings"]}
            )

        # Save file
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        fname = safe_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_name = f"{timestamp}_{fname}"
        save_path = os.path.join(UPLOAD_FOLDER, save_name)
        df.to_csv(save_path, index=False)

        return success_response({
            "filename": save_name,
            "original_filename": file.filename,
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "columns": list(df.columns),
            "categories": validation["info"].get("categories", {}),
            "num_categories": validation["info"].get("num_categories", 0),
            "missing_values": validation["info"].get("missing_values", {}),
            "duplicate_rows": validation["info"].get("duplicate_rows", 0),
            "warnings": validation["warnings"],
            "file_path": save_path
        }, "Dataset uploaded successfully")
    except Exception as e:
        logger.exception(e)
        return error_response(f"Upload failed: {str(e)}", 500)


@api.route("/dataset/preview", methods=["POST"])
def preview_dataset():
    """Preview a just-uploaded CSV."""
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path", "")
    rows = int(data.get("rows", 20))

    if not file_path or not os.path.exists(file_path):
        return error_response("File not found", 404)

    try:
        df = pd.read_csv(file_path, nrows=rows)
        return success_response({
            "columns": list(df.columns),
            "records": df.fillna("").to_dict(orient="records"),
            "total_rows": rows
        })
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/dataset/import", methods=["POST"])
def import_dataset():
    """Import uploaded CSV into the database."""
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path", "")
    replace = data.get("replace", False)

    if not file_path or not os.path.exists(file_path):
        return error_response("File not found", 404)

    try:
        df = pd.read_csv(file_path)
        df.columns = [c.lower().strip() for c in df.columns]

        if replace:
            from database.db import get_db
            with get_db() as conn:
                conn.execute("DELETE FROM products")

        records = df.fillna("").to_dict(orient="records")
        count = bulk_insert_products(records)

        # Also copy to raw dataset
        raw_path = os.path.join(BASE_DIR, "dataset", "raw", "products.csv")
        df.to_csv(raw_path, index=False)

        return success_response({
            "imported": count,
            "total_products": get_total_products()
        }, f"Successfully imported {count} products")
    except Exception as e:
        logger.exception(e)
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════
# PREDICTION
# ═══════════════════════════════════════════════════════

@api.route("/predict", methods=["POST"])
def predict_route():
    data = request.get_json(silent=True) or {}
    title = (data.get("product_title") or data.get("title", "")).strip()
    description = data.get("description", "").strip()
    save = data.get("save", True)

    if not title:
        return error_response("product_title is required", 400)

    result = make_prediction(title, description, save=save)
    if result.get("success"):
        return success_response(result)
    return error_response(result.get("message", "Prediction failed"), 500)


@api.route("/predict/batch", methods=["POST"])
def batch_predict_route():
    data = request.get_json(silent=True) or {}
    records = data.get("records", [])
    if not records or not isinstance(records, list):
        return error_response("'records' array is required", 400)
    if len(records) > 500:
        return error_response("Maximum 500 records per batch", 400)
    result = make_batch_predictions(records)
    return success_response(result) if result["success"] else error_response(result["message"], 500)


@api.route("/predict/reload", methods=["POST"])
def reload_model_route():
    result = reload_model()
    return success_response(result) if result["success"] else error_response(result["message"], 500)


# ═══════════════════════════════════════════════════════
# PREDICTION HISTORY
# ═══════════════════════════════════════════════════════

@api.route("/history", methods=["GET"])
def prediction_history():
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 50)), 200)
        category = request.args.get("category", "").strip() or None
        search = request.args.get("search", "").strip() or None
        sort_by = request.args.get("sort_by", "created_at")
        sort_order = request.args.get("sort_order", "desc")
        result = get_predictions(page, per_page, category, search, sort_by, sort_order)
        return success_response(result)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/history/<int:pred_id>", methods=["DELETE"])
def delete_history_item(pred_id):
    try:
        delete_prediction(pred_id)
        return success_response(message="Prediction deleted")
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/history/clear", methods=["DELETE"])
def clear_history():
    try:
        count = clear_all_predictions()
        return success_response({"deleted": count}, f"Cleared {count} predictions")
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/history/export", methods=["GET"])
def export_history():
    try:
        result = get_predictions(page=1, per_page=100000)
        predictions = result["predictions"]
        if not predictions:
            return error_response("No predictions to export", 404)
        df = pd.DataFrame(predictions)
        # Flatten top_predictions if needed
        if "top_predictions" in df.columns:
            df["top_predictions"] = df["top_predictions"].apply(
                lambda x: json.dumps(x) if isinstance(x, list) else x
            )
        csv_str = dataframe_to_csv_string(df)
        return Response(
            csv_str,
            mimetype="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="prediction_history_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
            }
        )
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/history/stats", methods=["GET"])
def history_stats():
    try:
        stats = get_prediction_stats()
        return success_response(stats)
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════
# MODEL MANAGEMENT
# ═══════════════════════════════════════════════════════

@api.route("/model/info", methods=["GET"])
def model_info():
    try:
        info = get_model_info()
        return success_response(info)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/model/train", methods=["POST"])
def train_model():
    data = request.get_json(silent=True) or {}
    csv_path = data.get("csv_path", None)
    result = start_training(csv_path)
    if result["success"]:
        return success_response(result)
    return error_response(result["message"], 409)


@api.route("/model/training/status", methods=["GET"])
def training_status():
    state = get_training_state()
    return success_response(state)


@api.route("/model/training/progress", methods=["GET"])
def training_progress_sse():
    """Server-Sent Events stream for real-time training progress."""
    def generate():
        yield f"data: {json.dumps({'stage': 'connected', 'message': 'SSE connected'})}\n\n"
        for event in get_progress_events():
            yield event

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*"
        }
    )


@api.route("/model/runs", methods=["GET"])
def model_runs():
    try:
        runs = get_model_runs()
        return success_response({"runs": runs, "total": len(runs)})
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════
# ANALYTICS
# ═══════════════════════════════════════════════════════

@api.route("/analytics/summary", methods=["GET"])
def analytics_summary():
    try:
        from ml.model_comparison import get_analytics_summary
        summary = get_analytics_summary()
        pred_stats = get_prediction_stats()
        summary["prediction_stats"] = pred_stats
        return success_response(summary)
    except Exception as e:
        return error_response(str(e), 500)


@api.route("/analytics/charts/list", methods=["GET"])
def list_charts():
    """Return available chart image URLs."""
    charts = {}
    chart_files = {
        "confusion_matrix": os.path.join(BASE_DIR, "outputs", "confusion_matrix", "confusion_matrix.png"),
        "category_distribution": os.path.join(BASE_DIR, "outputs", "charts", "category_distribution.png"),
        "model_comparison": os.path.join(BASE_DIR, "outputs", "charts", "model_comparison.png"),
        "per_category_f1": os.path.join(BASE_DIR, "outputs", "charts", "per_category_f1.png"),
    }
    for key, path in chart_files.items():
        charts[key] = {
            "available": os.path.exists(path),
            "url": f"/api/analytics/charts/{key}" if os.path.exists(path) else None
        }
    return success_response(charts)


@api.route("/analytics/charts/<chart_name>", methods=["GET"])
def serve_chart(chart_name):
    chart_map = {
        "confusion_matrix": os.path.join("confusion_matrix", "confusion_matrix.png"),
        "category_distribution": os.path.join("charts", "category_distribution.png"),
        "model_comparison": os.path.join("charts", "model_comparison.png"),
        "per_category_f1": os.path.join("charts", "per_category_f1.png"),
    }
    if chart_name not in chart_map:
        return error_response("Chart not found", 404)
    full_path = os.path.join(OUTPUTS_DIR, chart_map[chart_name])
    if not os.path.exists(full_path):
        return error_response("Chart not generated yet. Train the model first.", 404)
    return send_file(full_path, mimetype="image/png")


# ═══════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════

@api.route("/health", methods=["GET"])
def health():
    model_trained = os.path.exists(os.path.join(BASE_DIR, "models", "shopsmart_model_v1.pkl"))
    return success_response({
        "status": "healthy",
        "model_trained": model_trained,
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    })
