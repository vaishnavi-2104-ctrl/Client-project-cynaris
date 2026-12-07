"""
train_model.py
ShopSmart Retail - Model Training Pipeline
Trains Multinomial Naive Bayes and Logistic Regression, selects best model.
"""

import os
import sys
import json
import logging
import joblib
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, classification_report
)

# Allow imports from project root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from ml.data_preprocessing import (
    load_and_validate, preprocess_dataframe,
    build_tfidf_features, save_processed_dataset
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(BASE_DIR, "logs", "application.log"), mode="a")
    ]
)
logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(BASE_DIR, "models")
DATASET_RAW = os.path.join(BASE_DIR, "dataset", "raw", "products.csv")
DATASET_PROCESSED = os.path.join(BASE_DIR, "dataset", "processed", "products_clean.csv")
METADATA_PATH = os.path.join(MODELS_DIR, "model_metadata.json")


def evaluate_model(model, X_test, y_test, label_encoder):
    """Compute comprehensive metrics for a trained model."""
    y_pred = model.predict(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, average="weighted", zero_division=0)
    recall = recall_score(y_test, y_pred, average="weighted", zero_division=0)
    f1 = f1_score(y_test, y_pred, average="weighted", zero_division=0)

    class_names = label_encoder.classes_
    report = classification_report(
        y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0
    )

    return {
        "accuracy": round(float(accuracy), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1_score": round(float(f1), 4),
        "classification_report": report,
        "per_category": {
            cat: {
                "precision": round(report[cat]["precision"], 4),
                "recall": round(report[cat]["recall"], 4),
                "f1_score": round(report[cat]["f1-score"], 4),
                "support": int(report[cat]["support"])
            }
            for cat in class_names if cat in report
        }
    }


def train_naive_bayes(X_train, y_train):
    """Train a Multinomial Naive Bayes classifier."""
    model = MultinomialNB(alpha=0.1)
    model.fit(X_train, y_train)
    logger.info("Multinomial Naive Bayes trained.")
    return model


def train_logistic_regression(X_train, y_train):
    """Train a Logistic Regression classifier."""
    model = LogisticRegression(
        max_iter=1000,
        C=5.0,
        solver="lbfgs",
        multi_class="multinomial",
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    logger.info("Logistic Regression trained.")
    return model


def save_model_artifacts(model, vectorizer, label_encoder, model_name: str, metadata: dict):
    """Persist model, vectorizer, label encoder, and metadata."""
    os.makedirs(MODELS_DIR, exist_ok=True)

    model_path = os.path.join(MODELS_DIR, "shopsmart_model_v1.pkl")
    vec_path = os.path.join(MODELS_DIR, "vectorizer.pkl")
    le_path = os.path.join(MODELS_DIR, "label_encoder.pkl")

    joblib.dump(model, model_path)
    joblib.dump(vectorizer, vec_path)
    joblib.dump(label_encoder, le_path)

    # Update metadata
    existing_history = []
    if os.path.exists(METADATA_PATH):
        with open(METADATA_PATH, "r") as f:
            existing = json.load(f)
            existing_history = existing.get("version_history", [])

    version = f"v{len(existing_history) + 1}.0"
    metadata.update({
        "model_name": model_name,
        "version": version,
        "trained_at": datetime.now().isoformat(),
        "model_path": model_path,
        "vectorizer_path": vec_path,
        "label_encoder_path": le_path,
        "status": "active",
        "version_history": existing_history + [{
            "version": version,
            "algorithm": model_name,
            "trained_at": datetime.now().isoformat(),
            "accuracy": metadata.get("accuracy", 0),
            "f1_score": metadata.get("f1_score", 0)
        }]
    })

    with open(METADATA_PATH, "w") as f:
        json.dump(metadata, f, indent=2)

    logger.info(f"Model artifacts saved. Version: {version}, Accuracy: {metadata.get('accuracy')}")
    return version


def run_training_pipeline(csv_path: str = None) -> dict:
    """
    Full training pipeline. Returns training results dict.
    Can be called from Flask API or CLI.
    """
    csv_path = csv_path or DATASET_RAW

    # --- Generate dataset if not present ---
    if not os.path.exists(csv_path):
        logger.info("Dataset not found. Generating synthetic dataset...")
        from ml.generate_dataset import generate_dataset
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        generate_dataset(5000, csv_path)

    # --- Load & preprocess ---
    logger.info("Loading and preprocessing dataset...")
    df = load_and_validate(csv_path)
    df = preprocess_dataframe(df)
    save_processed_dataset(df, DATASET_PROCESSED)

    # --- Build TF-IDF features ---
    logger.info("Building TF-IDF features...")
    X_train, X_test, y_train, y_test, vectorizer, label_encoder = build_tfidf_features(df)

    # --- Train both models ---
    logger.info("Training Multinomial Naive Bayes...")
    nb_model = train_naive_bayes(X_train, y_train)
    nb_metrics = evaluate_model(nb_model, X_test, y_test, label_encoder)

    logger.info("Training Logistic Regression...")
    lr_model = train_logistic_regression(X_train, y_train)
    lr_metrics = evaluate_model(lr_model, X_test, y_test, label_encoder)

    # --- Select best model ---
    logger.info(f"NB Accuracy: {nb_metrics['accuracy']:.4f} | LR Accuracy: {lr_metrics['accuracy']:.4f}")

    if lr_metrics["accuracy"] >= nb_metrics["accuracy"]:
        best_model = lr_model
        best_metrics = lr_metrics
        best_name = "Logistic Regression"
    else:
        best_model = nb_model
        best_metrics = nb_metrics
        best_name = "Multinomial Naive Bayes"

    logger.info(f"Best model: {best_name} (Accuracy: {best_metrics['accuracy']:.4f})")

    # --- Save artifacts ---
    metadata = {
        "algorithm": best_name,
        "training_dataset": csv_path,
        "training_dataset_size": len(df),
        "num_categories": df["category"].nunique(),
        "categories": df["category"].unique().tolist(),
        "accuracy": best_metrics["accuracy"],
        "precision": best_metrics["precision"],
        "recall": best_metrics["recall"],
        "f1_score": best_metrics["f1_score"],
        "tfidf_features": int(vectorizer.get_feature_names_out().shape[0]),
        "comparison": {
            "naive_bayes": nb_metrics,
            "logistic_regression": lr_metrics
        }
    }

    version = save_model_artifacts(best_model, vectorizer, label_encoder, best_name, metadata)

    # --- Save comparison report ---
    report_path = os.path.join(BASE_DIR, "outputs", "reports", "model_comparison.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({
            "naive_bayes": nb_metrics,
            "logistic_regression": lr_metrics,
            "best_model": best_name,
            "generated_at": datetime.now().isoformat()
        }, f, indent=2)

    result = {
        "success": True,
        "version": version,
        "best_model": best_name,
        "accuracy": best_metrics["accuracy"],
        "precision": best_metrics["precision"],
        "recall": best_metrics["recall"],
        "f1_score": best_metrics["f1_score"],
        "training_samples": len(df),
        "num_categories": df["category"].nunique(),
        "comparison": {
            "naive_bayes": {
                "accuracy": nb_metrics["accuracy"],
                "f1_score": nb_metrics["f1_score"]
            },
            "logistic_regression": {
                "accuracy": lr_metrics["accuracy"],
                "f1_score": lr_metrics["f1_score"]
            }
        },
        "per_category": best_metrics["per_category"],
        "message": f"Training complete. Best model: {best_name} with {best_metrics['accuracy']:.2%} accuracy."
    }

    logger.info(result["message"])
    return result


if __name__ == "__main__":
    result = run_training_pipeline()
    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"Best Model     : {result['best_model']}")
    print(f"Accuracy       : {result['accuracy']:.4f} ({result['accuracy']:.2%})")
    print(f"Precision      : {result['precision']:.4f}")
    print(f"Recall         : {result['recall']:.4f}")
    print(f"F1 Score       : {result['f1_score']:.4f}")
    print(f"Training Rows  : {result['training_samples']}")
    print(f"Categories     : {result['num_categories']}")
    print(f"Model Version  : {result['version']}")
    print("=" * 60)
