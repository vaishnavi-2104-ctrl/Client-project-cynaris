"""
evaluate_model.py
ShopSmart Retail - Model Evaluation and Visualization
Generates confusion matrix, charts, and detailed performance reports.
"""

import os
import sys
import json
import logging
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for server use
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, classification_report
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(BASE_DIR, "models")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
REPORTS_DIR = os.path.join(OUTPUTS_DIR, "reports")
CHARTS_DIR = os.path.join(OUTPUTS_DIR, "charts")
CM_DIR = os.path.join(OUTPUTS_DIR, "confusion_matrix")


def load_artifacts():
    """Load model, vectorizer, and label encoder."""
    model = joblib.load(os.path.join(MODELS_DIR, "shopsmart_model_v1.pkl"))
    vectorizer = joblib.load(os.path.join(MODELS_DIR, "vectorizer.pkl"))
    label_encoder = joblib.load(os.path.join(MODELS_DIR, "label_encoder.pkl"))
    return model, vectorizer, label_encoder


def generate_confusion_matrix(y_true, y_pred, class_names, save_path: str) -> str:
    """Generate and save a styled confusion matrix heatmap."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    cm = confusion_matrix(y_true, y_pred)
    cm_norm = cm.astype("float") / cm.sum(axis=1)[:, np.newaxis]

    fig, ax = plt.subplots(figsize=(14, 11))
    sns.heatmap(
        cm_norm,
        annot=True,
        fmt=".2f",
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names,
        linewidths=0.5,
        ax=ax
    )
    ax.set_xlabel("Predicted Category", fontsize=13, labelpad=12)
    ax.set_ylabel("Actual Category", fontsize=13, labelpad=12)
    ax.set_title("Confusion Matrix — Normalized", fontsize=16, fontweight="bold", pad=20)
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close()
    logger.info(f"Confusion matrix saved: {save_path}")
    return save_path


def generate_model_comparison_chart(comparison_data: dict, save_path: str) -> str:
    """Bar chart comparing NB vs LR on 4 metrics."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    metrics = ["accuracy", "precision", "recall", "f1_score"]
    labels = ["Accuracy", "Precision", "Recall", "F1 Score"]

    nb = [comparison_data["naive_bayes"].get(m, 0) for m in metrics]
    lr = [comparison_data["logistic_regression"].get(m, 0) for m in metrics]

    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))
    bars1 = ax.bar(x - width / 2, nb, width, label="Naive Bayes", color="#4361ee", alpha=0.85)
    bars2 = ax.bar(x + width / 2, lr, width, label="Logistic Regression", color="#f72585", alpha=0.85)

    ax.set_xlabel("Metric", fontsize=12)
    ax.set_ylabel("Score", fontsize=12)
    ax.set_title("Model Performance Comparison", fontsize=15, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylim(0, 1.1)
    ax.legend(fontsize=11)
    ax.yaxis.grid(True, alpha=0.3)

    for bar in bars1:
        ax.annotate(f"{bar.get_height():.3f}",
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=9)
    for bar in bars2:
        ax.annotate(f"{bar.get_height():.3f}",
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=9)

    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close()
    logger.info(f"Model comparison chart saved: {save_path}")
    return save_path


def generate_category_distribution_chart(df: pd.DataFrame, save_path: str) -> str:
    """Horizontal bar chart of category distribution."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    cat_counts = df["category"].value_counts().sort_values()

    colors = plt.cm.get_cmap("tab20")(np.linspace(0, 1, len(cat_counts)))
    fig, ax = plt.subplots(figsize=(11, 7))
    bars = ax.barh(cat_counts.index, cat_counts.values, color=colors, edgecolor="white")

    for bar, val in zip(bars, cat_counts.values):
        ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
                str(val), va="center", ha="left", fontsize=10)

    ax.set_xlabel("Number of Products", fontsize=12)
    ax.set_title("Product Category Distribution", fontsize=15, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_xlim(0, cat_counts.max() * 1.15)
    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close()
    logger.info(f"Category distribution chart saved: {save_path}")
    return save_path


def generate_per_category_f1_chart(per_category: dict, save_path: str) -> str:
    """Per-category F1 score bar chart."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    cats = list(per_category.keys())
    f1s = [per_category[c]["f1_score"] for c in cats]

    sorted_data = sorted(zip(f1s, cats), key=lambda x: x[0])
    f1s_sorted = [x[0] for x in sorted_data]
    cats_sorted = [x[1] for x in sorted_data]

    colors = ["#e63946" if f < 0.75 else "#2196F3" if f < 0.88 else "#4CAF50" for f in f1s_sorted]

    fig, ax = plt.subplots(figsize=(11, 7))
    bars = ax.barh(cats_sorted, f1s_sorted, color=colors, edgecolor="white")

    for bar, val in zip(bars, f1s_sorted):
        ax.text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2,
                f"{val:.3f}", va="center", ha="left", fontsize=10)

    ax.set_xlabel("F1 Score", fontsize=12)
    ax.set_title("Per-Category F1 Score", fontsize=15, fontweight="bold")
    ax.set_xlim(0, 1.1)
    ax.axvline(x=0.80, color="red", linestyle="--", linewidth=1.2, alpha=0.6, label="Target 0.80")
    ax.legend(fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close()
    logger.info(f"Per-category F1 chart saved: {save_path}")
    return save_path


def run_full_evaluation() -> dict:
    """
    Load saved model, run full evaluation, generate all charts and reports.
    Returns paths to generated artifacts.
    """
    from ml.data_preprocessing import load_and_validate, preprocess_dataframe, build_tfidf_features

    dataset_path = os.path.join(BASE_DIR, "dataset", "processed", "products_clean.csv")
    if not os.path.exists(dataset_path):
        dataset_path = os.path.join(BASE_DIR, "dataset", "raw", "products.csv")

    df = load_and_validate(dataset_path)
    df = preprocess_dataframe(df)

    model, vectorizer, label_encoder = load_artifacts()

    X_train, X_test, y_train, y_test, _, _ = build_tfidf_features(df)
    # Re-transform test with loaded vectorizer
    from sklearn.model_selection import train_test_split
    X_text = df["cleaned_text"].values
    y_all = label_encoder.transform(df["category"])
    _, X_test_text, _, y_test = train_test_split(
        X_text, y_all, test_size=0.2, random_state=42, stratify=y_all
    )
    X_test_tfidf = vectorizer.transform(X_test_text)
    y_pred = model.predict(X_test_tfidf)

    class_names = label_encoder.classes_

    # Confusion matrix
    cm_path = os.path.join(CM_DIR, "confusion_matrix.png")
    generate_confusion_matrix(y_test, y_pred, class_names, cm_path)

    # Category distribution
    cat_chart = os.path.join(CHARTS_DIR, "category_distribution.png")
    generate_category_distribution_chart(df, cat_chart)

    # Load comparison data for comparison chart
    report_path = os.path.join(REPORTS_DIR, "model_comparison.json")
    comp_chart = os.path.join(CHARTS_DIR, "model_comparison.png")
    if os.path.exists(report_path):
        with open(report_path) as f:
            comp_data = json.load(f)
        generate_model_comparison_chart(comp_data, comp_chart)

    # Per-category F1
    metadata_path = os.path.join(MODELS_DIR, "model_metadata.json")
    f1_chart = os.path.join(CHARTS_DIR, "per_category_f1.png")
    if os.path.exists(metadata_path):
        with open(metadata_path) as f:
            meta = json.load(f)
        per_cat = meta.get("per_category", {})
        if per_cat:
            generate_per_category_f1_chart(per_cat, f1_chart)

    # Save classification report
    report = classification_report(y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0)
    report_out = os.path.join(REPORTS_DIR, "classification_report.json")
    os.makedirs(REPORTS_DIR, exist_ok=True)
    with open(report_out, "w") as f:
        json.dump({
            "report": report,
            "generated_at": datetime.now().isoformat()
        }, f, indent=2)

    return {
        "confusion_matrix": cm_path,
        "category_distribution": cat_chart,
        "model_comparison": comp_chart,
        "f1_chart": f1_chart,
        "classification_report": report_out
    }


if __name__ == "__main__":
    results = run_full_evaluation()
    print("\nEvaluation artifacts:")
    for k, v in results.items():
        print(f"  {k}: {v}")
