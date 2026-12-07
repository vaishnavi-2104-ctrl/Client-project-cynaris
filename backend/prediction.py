"""
prediction.py
ShopSmart Retail - Prediction service layer.
Bridges Flask routes with the ML predict_category module.
"""

import os
import sys
import json
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from ml.predict_category import predict, batch_predict, reload_artifacts
from database.db import insert_prediction, get_prediction_stats

logger = logging.getLogger(__name__)


def make_prediction(title: str, description: str = "", save: bool = True) -> dict:
    """
    Run prediction and optionally persist to history.
    Returns standardized response dict.
    """
    if not title or not title.strip():
        return {"success": False, "message": "Product title is required."}

    try:
        result = predict(title, description)

        if save:
            # Read model version from metadata
            meta_path = os.path.join(BASE_DIR, "models", "model_metadata.json")
            version = "v1.0"
            if os.path.exists(meta_path):
                with open(meta_path) as f:
                    version = json.load(f).get("version", "v1.0")

            pred_id = insert_prediction(
                title=title,
                description=description,
                predicted_category=result["predicted_category"],
                confidence=result["confidence"],
                top_predictions=result["top_predictions"],
                model_version=version
            )
            result["prediction_id"] = pred_id

        result["success"] = True
        return result

    except FileNotFoundError as e:
        logger.error(f"Model not loaded: {e}")
        return {
            "success": False,
            "message": "Model not trained yet. Please train the model first.",
            "error": str(e)
        }
    except ValueError as e:
        return {"success": False, "message": str(e)}
    except Exception as e:
        logger.exception(f"Prediction error: {e}")
        return {"success": False, "message": f"Prediction failed: {str(e)}"}


def make_batch_predictions(records: list) -> dict:
    """Batch predictions for multiple products."""
    try:
        results = batch_predict(records)
        # Save all successful ones
        for r in results:
            if r.get("status") == "success":
                try:
                    insert_prediction(
                        title=r["input"]["title"],
                        description=r["input"]["description"],
                        predicted_category=r["predicted_category"],
                        confidence=r["confidence"],
                        top_predictions=r.get("top_predictions", [])
                    )
                except Exception:
                    pass
        successful = sum(1 for r in results if r.get("status") == "success")
        return {
            "success": True,
            "total": len(records),
            "successful": successful,
            "failed": len(records) - successful,
            "results": results
        }
    except Exception as e:
        logger.exception(f"Batch prediction error: {e}")
        return {"success": False, "message": str(e)}


def get_prediction_analytics() -> dict:
    """Return prediction statistics for the dashboard."""
    try:
        return get_prediction_stats()
    except Exception as e:
        logger.error(f"Error getting prediction analytics: {e}")
        return {}


def reload_model():
    """Force reload model artifacts after retraining."""
    try:
        reload_artifacts()
        return {"success": True, "message": "Model reloaded successfully."}
    except Exception as e:
        return {"success": False, "message": str(e)}
