"""
utils.py
ShopSmart Retail - Shared utility functions for the Flask backend.
"""

import os
import csv
import json
import logging
import io
from datetime import datetime
from functools import wraps
from flask import jsonify, request

logger = logging.getLogger(__name__)


def success_response(data=None, message="Success", status_code=200):
    return jsonify({
        "success": True,
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat()
    }), status_code


def error_response(message="An error occurred", status_code=400, details=None):
    resp = {
        "success": False,
        "message": message,
        "timestamp": datetime.now().isoformat()
    }
    if details:
        resp["details"] = details
    return jsonify(resp), status_code


def validate_json(*required_fields):
    """Decorator: validates JSON body contains required fields."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not request.is_json:
                return error_response("Request must be JSON", 415)
            data = request.get_json(silent=True)
            if data is None:
                return error_response("Invalid JSON body", 400)
            missing = [field for field in required_fields if not data.get(field)]
            if missing:
                return error_response(
                    f"Missing required fields: {', '.join(missing)}", 400
                )
            return f(*args, **kwargs)
        return decorated
    return decorator


def allowed_file(filename: str, allowed_extensions=None) -> bool:
    allowed_extensions = allowed_extensions or {"csv"}
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def safe_filename(filename: str) -> str:
    """Sanitize filename."""
    keep = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
    name = "".join(c if c in keep else "_" for c in filename)
    return name or "upload.csv"


def validate_csv_dataframe(df) -> dict:
    """Validate uploaded DataFrame has required columns and adequate data."""
    errors = []
    warnings = []
    info = {}

    df.columns = [c.lower().strip() for c in df.columns]
    info["columns"] = list(df.columns)
    info["total_rows"] = len(df)

    required = {"product_title", "category"}
    missing_required = required - set(df.columns)
    if missing_required:
        errors.append(f"Missing required columns: {list(missing_required)}")

    if len(df) < 50:
        errors.append(f"Dataset too small ({len(df)} rows). Minimum 50 rows required.")
    elif len(df) < 500:
        warnings.append(f"Small dataset ({len(df)} rows). More data improves accuracy.")

    if "category" in df.columns:
        n_cats = df["category"].nunique()
        info["categories"] = df["category"].value_counts().to_dict()
        info["num_categories"] = n_cats
        if n_cats < 2:
            errors.append("Dataset must contain at least 2 categories.")
        small_cats = df["category"].value_counts()
        small_cats = small_cats[small_cats < 5].to_dict()
        if small_cats:
            warnings.append(f"Categories with < 5 samples (may be dropped): {list(small_cats.keys())}")

    null_counts = df.isnull().sum().to_dict()
    info["missing_values"] = null_counts
    info["duplicate_rows"] = int(df.duplicated().sum())

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "info": info
    }


def dataframe_to_csv_string(df) -> str:
    """Convert DataFrame to CSV string for download."""
    output = io.StringIO()
    df.to_csv(output, index=False)
    return output.getvalue()


def format_confidence(confidence: float) -> str:
    return f"{confidence * 100:.2f}%"


def get_file_size(path: str) -> str:
    if not os.path.exists(path):
        return "0 B"
    size = os.path.getsize(path)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def setup_logging(log_path: str):
    """Configure application-wide logging."""
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[
            logging.FileHandler(log_path, mode="a", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
