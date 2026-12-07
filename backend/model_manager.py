"""
model_manager.py
ShopSmart Retail - Model training orchestration and version management.
Runs training in a background thread and streams progress via SSE.
"""

import os
import sys
import json
import threading
import logging
import queue
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from database.db import insert_model_run, get_model_runs, get_active_model_run

logger = logging.getLogger(__name__)

# Global training state
_training_state = {
    "is_training": False,
    "progress": 0,
    "stage": "idle",
    "message": "",
    "result": None,
    "error": None,
    "started_at": None
}
_state_lock = threading.Lock()

# SSE queue for progress events
_progress_queue = queue.Queue(maxsize=200)


def _emit_progress(stage: str, progress: int, message: str):
    """Update training state and push to SSE queue."""
    global _training_state
    with _state_lock:
        _training_state.update({
            "stage": stage,
            "progress": progress,
            "message": message
        })
    event = json.dumps({"stage": stage, "progress": progress, "message": message,
                        "timestamp": datetime.now().isoformat()})
    try:
        _progress_queue.put_nowait(event)
    except queue.Full:
        pass
    logger.info(f"[Training {progress}%] {stage}: {message}")


def _run_training(csv_path: str = None):
    """Background training worker."""
    global _training_state
    with _state_lock:
        _training_state["is_training"] = True
        _training_state["error"] = None
        _training_state["result"] = None
        _training_state["started_at"] = datetime.now().isoformat()

    try:
        _emit_progress("loading", 5, "Loading and validating dataset...")
        from ml.data_preprocessing import load_and_validate, preprocess_dataframe, build_tfidf_features, save_processed_dataset

        raw_path = csv_path or os.path.join(BASE_DIR, "dataset", "raw", "products.csv")
        if not os.path.exists(raw_path):
            _emit_progress("generating", 8, "Generating synthetic dataset (5000 products)...")
            from ml.generate_dataset import generate_dataset
            generate_dataset(5000, raw_path)

        _emit_progress("preprocessing", 15, "Preprocessing text data...")
        df = load_and_validate(raw_path)
        df = preprocess_dataframe(df)
        processed_path = os.path.join(BASE_DIR, "dataset", "processed", "products_clean.csv")
        save_processed_dataset(df, processed_path)

        _emit_progress("vectorizing", 30, "Building TF-IDF feature matrix...")
        X_train, X_test, y_train, y_test, vectorizer, label_encoder = build_tfidf_features(df)

        _emit_progress("training_nb", 45, "Training Multinomial Naive Bayes...")
        from ml.train_model import train_naive_bayes, evaluate_model
        nb_model = train_naive_bayes(X_train, y_train)
        nb_metrics = evaluate_model(nb_model, X_test, y_test, label_encoder)

        _emit_progress("training_lr", 65, "Training Logistic Regression...")
        from ml.train_model import train_logistic_regression
        lr_model = train_logistic_regression(X_train, y_train)
        lr_metrics = evaluate_model(lr_model, X_test, y_test, label_encoder)

        _emit_progress("selecting", 78, f"Selecting best model (NB: {nb_metrics['accuracy']:.3f}, LR: {lr_metrics['accuracy']:.3f})...")

        if lr_metrics["accuracy"] >= nb_metrics["accuracy"]:
            best_model, best_metrics, best_name = lr_model, lr_metrics, "Logistic Regression"
        else:
            best_model, best_metrics, best_name = nb_model, nb_metrics, "Multinomial Naive Bayes"

        _emit_progress("saving", 88, f"Saving {best_name} artifacts...")
        from ml.train_model import save_model_artifacts
        metadata = {
            "algorithm": best_name,
            "training_dataset": raw_path,
            "training_dataset_size": len(df),
            "num_categories": int(df["category"].nunique()),
            "categories": df["category"].unique().tolist(),
            "accuracy": best_metrics["accuracy"],
            "precision": best_metrics["precision"],
            "recall": best_metrics["recall"],
            "f1_score": best_metrics["f1_score"],
            "tfidf_features": int(vectorizer.get_feature_names_out().shape[0]),
            "per_category": best_metrics.get("per_category", {}),
            "comparison": {
                "naive_bayes": nb_metrics,
                "logistic_regression": lr_metrics
            }
        }
        version = save_model_artifacts(best_model, vectorizer, label_encoder, best_name, metadata)

        # Save to DB
        insert_model_run(
            version=version,
            algorithm=best_name,
            accuracy=best_metrics["accuracy"],
            precision_score=best_metrics["precision"],
            recall_score=best_metrics["recall"],
            f1_score=best_metrics["f1_score"],
            training_size=len(df),
            num_categories=int(df["category"].nunique())
        )

        # Save comparison report
        report_path = os.path.join(BASE_DIR, "outputs", "reports", "model_comparison.json")
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, "w") as f:
            json.dump({
                "naive_bayes": nb_metrics,
                "logistic_regression": lr_metrics,
                "best_model": best_name,
                "generated_at": datetime.now().isoformat()
            }, f, indent=2)

        _emit_progress("generating_charts", 94, "Generating evaluation charts...")
        try:
            from ml.evaluate_model import (
                generate_confusion_matrix, generate_model_comparison_chart,
                generate_category_distribution_chart, generate_per_category_f1_chart
            )
            from sklearn.model_selection import train_test_split
            import numpy as np

            X_text = df["cleaned_text"].values
            y_all = label_encoder.transform(df["category"])
            _, X_test_text, _, y_test_arr = train_test_split(
                X_text, y_all, test_size=0.2, random_state=42, stratify=y_all
            )
            X_test_tfidf = vectorizer.transform(X_test_text)
            y_pred = best_model.predict(X_test_tfidf)
            class_names = label_encoder.classes_

            cm_path = os.path.join(BASE_DIR, "outputs", "confusion_matrix", "confusion_matrix.png")
            generate_confusion_matrix(y_test_arr, y_pred, class_names, cm_path)
            comp_chart = os.path.join(BASE_DIR, "outputs", "charts", "model_comparison.png")
            generate_model_comparison_chart(metadata["comparison"], comp_chart)
            cat_chart = os.path.join(BASE_DIR, "outputs", "charts", "category_distribution.png")
            generate_category_distribution_chart(df, cat_chart)
            if best_metrics.get("per_category"):
                f1_chart = os.path.join(BASE_DIR, "outputs", "charts", "per_category_f1.png")
                generate_per_category_f1_chart(best_metrics["per_category"], f1_chart)
        except Exception as chart_err:
            logger.warning(f"Chart generation warning: {chart_err}")

        # Reload model in prediction service
        from ml.predict_category import reload_artifacts
        reload_artifacts()

        result = {
            "success": True,
            "version": version,
            "best_model": best_name,
            "accuracy": best_metrics["accuracy"],
            "precision": best_metrics["precision"],
            "recall": best_metrics["recall"],
            "f1_score": best_metrics["f1_score"],
            "training_samples": len(df),
            "num_categories": int(df["category"].nunique()),
            "message": f"Training complete! {best_name} | Accuracy: {best_metrics['accuracy']:.2%}"
        }

        with _state_lock:
            _training_state["result"] = result
        _emit_progress("complete", 100, result["message"])

    except Exception as e:
        logger.exception(f"Training failed: {e}")
        with _state_lock:
            _training_state["error"] = str(e)
        _emit_progress("error", 0, f"Training failed: {str(e)}")
    finally:
        with _state_lock:
            _training_state["is_training"] = False


def start_training(csv_path: str = None) -> dict:
    """Start model training in a background thread."""
    with _state_lock:
        if _training_state["is_training"]:
            return {"success": False, "message": "Training already in progress."}

    thread = threading.Thread(target=_run_training, args=(csv_path,), daemon=True)
    thread.start()
    return {"success": True, "message": "Training started. Watch progress via /api/training/progress"}


def get_training_state() -> dict:
    with _state_lock:
        return dict(_training_state)


def get_progress_events():
    """Generator for SSE progress stream."""
    while True:
        try:
            event = _progress_queue.get(timeout=30)
            yield f"data: {event}\n\n"
        except queue.Empty:
            yield f"data: {json.dumps({'heartbeat': True})}\n\n"
            with _state_lock:
                if not _training_state["is_training"]:
                    break


def get_model_info() -> dict:
    """Return full model information for the model management page."""
    meta_path = os.path.join(BASE_DIR, "models", "model_metadata.json")
    if not os.path.exists(meta_path):
        return {"status": "not_trained", "message": "No model trained yet."}

    with open(meta_path) as f:
        meta = json.load(f)

    db_runs = get_model_runs()
    active = get_active_model_run()

    return {
        "current_model": {
            "version": meta.get("version", "N/A"),
            "algorithm": meta.get("algorithm", "N/A"),
            "trained_at": meta.get("trained_at", "N/A"),
            "training_dataset_size": meta.get("training_dataset_size", 0),
            "num_categories": meta.get("num_categories", 0),
            "categories": meta.get("categories", []),
            "accuracy": meta.get("accuracy", 0),
            "precision": meta.get("precision", 0),
            "recall": meta.get("recall", 0),
            "f1_score": meta.get("f1_score", 0),
            "tfidf_features": meta.get("tfidf_features", 0),
            "status": meta.get("status", "active"),
            "per_category": meta.get("per_category", {})
        },
        "comparison": meta.get("comparison", {}),
        "version_history": meta.get("version_history", []),
        "db_runs": db_runs
    }
