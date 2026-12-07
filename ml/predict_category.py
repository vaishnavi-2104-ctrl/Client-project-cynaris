"""
predict_category.py
ShopSmart Retail - Inference module.
Loads saved model artifacts and predicts product category from title + description.
"""

import os
import sys
import joblib
import logging
import numpy as np
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from ml.data_preprocessing import clean_text

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(BASE_DIR, "models")

_model = None
_vectorizer = None
_label_encoder = None


def load_model_artifacts():
    """Load model artifacts (singleton, loaded once per process)."""
    global _model, _vectorizer, _label_encoder

    if _model is not None:
        return _model, _vectorizer, _label_encoder

    model_path = os.path.join(MODELS_DIR, "shopsmart_model_v1.pkl")
    vec_path = os.path.join(MODELS_DIR, "vectorizer.pkl")
    le_path = os.path.join(MODELS_DIR, "label_encoder.pkl")

    if not all(os.path.exists(p) for p in [model_path, vec_path, le_path]):
        raise FileNotFoundError(
            "Model artifacts not found. Run ml/train_model.py first to train the model."
        )

    _model = joblib.load(model_path)
    _vectorizer = joblib.load(vec_path)
    _label_encoder = joblib.load(le_path)
    logger.info("Model artifacts loaded successfully.")
    return _model, _vectorizer, _label_encoder


def reload_artifacts():
    """Force reload artifacts (after retraining)."""
    global _model, _vectorizer, _label_encoder
    _model = _vectorizer = _label_encoder = None
    return load_model_artifacts()


def predict(title: str, description: str = "") -> dict:
    """
    Predict the product category from title and description.

    Returns:
        {
            "predicted_category": str,
            "confidence": float,          # 0.0 to 1.0
            "confidence_pct": str,        # "87.34%"
            "top_predictions": [          # top 3 predictions
                {"category": str, "confidence": float}, ...
            ],
            "timestamp": str
        }
    """
    model, vectorizer, label_encoder = load_model_artifacts()

    if not title or not title.strip():
        raise ValueError("Product title cannot be empty.")

    # Combine title (weighted 2x) + description
    combined = f"{title} {title} {description}".strip()
    cleaned = clean_text(combined)

    if len(cleaned) < 3:
        raise ValueError("Text too short after preprocessing. Provide more details.")

    X = vectorizer.transform([cleaned])

    # Predict probabilities
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(X)[0]
        predicted_idx = np.argmax(proba)
        confidence = float(proba[predicted_idx])

        # Top 3 predictions
        top_indices = np.argsort(proba)[::-1][:3]
        top_predictions = [
            {
                "category": label_encoder.classes_[i],
                "confidence": round(float(proba[i]), 4),
                "confidence_pct": f"{proba[i] * 100:.2f}%"
            }
            for i in top_indices
        ]
    else:
        predicted_idx = model.predict(X)[0]
        confidence = 1.0
        top_predictions = [{"category": label_encoder.classes_[predicted_idx], "confidence": 1.0}]

    predicted_category = label_encoder.classes_[predicted_idx]

    return {
        "predicted_category": predicted_category,
        "confidence": round(confidence, 4),
        "confidence_pct": f"{confidence * 100:.2f}%",
        "top_predictions": top_predictions,
        "timestamp": datetime.now().isoformat(),
        "input": {
            "title": title,
            "description": description
        }
    }


def batch_predict(records: list) -> list:
    """
    Predict categories for a list of records.
    Each record: {"product_title": str, "description": str}
    """
    model, vectorizer, label_encoder = load_model_artifacts()
    results = []

    for rec in records:
        try:
            result = predict(rec.get("product_title", ""), rec.get("description", ""))
            results.append({"status": "success", **result})
        except Exception as e:
            results.append({"status": "error", "message": str(e), "input": rec})

    return results


if __name__ == "__main__":
    # Quick test
    test_cases = [
        ("Samsung Galaxy S23 Smartphone 5G", "Latest flagship smartphone with 200MP camera and 5000mAh battery"),
        ("Nike Air Max Running Shoes", "Lightweight and breathable running shoes with air cushion sole"),
        ("Instant Pot 7-in-1 Pressure Cooker", "Electric multi-cooker for pressure cooking, slow cooking, and steaming"),
        ("Atomic Habits by James Clear", "Best selling self-help book about building good habits and breaking bad ones"),
        ("Whey Protein Powder Vanilla", "High protein supplement for muscle building and post workout recovery"),
    ]

    print("\n" + "=" * 70)
    print("PREDICTION TEST RESULTS")
    print("=" * 70)
    for title, desc in test_cases:
        result = predict(title, desc)
        print(f"\nTitle      : {title}")
        print(f"Category   : {result['predicted_category']}")
        print(f"Confidence : {result['confidence_pct']}")
        print(f"Top 3      : {[(p['category'], p['confidence_pct']) for p in result['top_predictions']]}")
