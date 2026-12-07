"""
model_comparison.py
Detailed model comparison utilities for the analytics dashboard.
"""

import os
import sys
import json
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

REPORTS_DIR = os.path.join(BASE_DIR, "outputs", "reports")
MODELS_DIR = os.path.join(BASE_DIR, "models")


def get_comparison_data() -> dict:
    """Return model comparison data from saved reports."""
    report_path = os.path.join(REPORTS_DIR, "model_comparison.json")
    if not os.path.exists(report_path):
        return {"error": "No comparison data found. Train models first."}

    with open(report_path) as f:
        data = json.load(f)
    return data


def get_model_metadata() -> dict:
    """Return current model metadata."""
    meta_path = os.path.join(MODELS_DIR, "model_metadata.json")
    if not os.path.exists(meta_path):
        return {}
    with open(meta_path) as f:
        return json.load(f)


def get_version_history() -> list:
    """Return model version history."""
    meta = get_model_metadata()
    return meta.get("version_history", [])


def get_analytics_summary() -> dict:
    """Aggregate data for the analytics page."""
    meta = get_model_metadata()
    comparison = get_comparison_data()

    nb = comparison.get("naive_bayes", {})
    lr = comparison.get("logistic_regression", {})

    return {
        "current_model": {
            "algorithm": meta.get("algorithm", "N/A"),
            "version": meta.get("version", "N/A"),
            "accuracy": meta.get("accuracy", 0),
            "precision": meta.get("precision", 0),
            "recall": meta.get("recall", 0),
            "f1_score": meta.get("f1_score", 0),
            "trained_at": meta.get("trained_at", "N/A"),
            "training_dataset_size": meta.get("training_dataset_size", 0),
            "num_categories": meta.get("num_categories", 0),
            "categories": meta.get("categories", []),
            "tfidf_features": meta.get("tfidf_features", 0),
            "status": meta.get("status", "unknown")
        },
        "model_comparison": {
            "naive_bayes": {
                "accuracy": nb.get("accuracy", 0),
                "precision": nb.get("precision", 0),
                "recall": nb.get("recall", 0),
                "f1_score": nb.get("f1_score", 0),
                "per_category": nb.get("per_category", {})
            },
            "logistic_regression": {
                "accuracy": lr.get("accuracy", 0),
                "precision": lr.get("precision", 0),
                "recall": lr.get("recall", 0),
                "f1_score": lr.get("f1_score", 0),
                "per_category": lr.get("per_category", {})
            },
            "best_model": comparison.get("best_model", "N/A")
        },
        "per_category": meta.get("per_category", {}),
        "version_history": meta.get("version_history", [])
    }
