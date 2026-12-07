"""
visualization.py
Additional visualization helpers (called on demand from API).
"""

import os
import sys
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

CHARTS_DIR = os.path.join(BASE_DIR, "outputs", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)


def plot_prediction_activity(daily_counts: dict, save_path: str = None) -> str:
    """Line chart of daily prediction activity."""
    save_path = save_path or os.path.join(CHARTS_DIR, "prediction_activity.png")
    dates = list(daily_counts.keys())
    counts = list(daily_counts.values())

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(dates, counts, marker="o", linewidth=2, color="#4361ee", markersize=5)
    ax.fill_between(dates, counts, alpha=0.15, color="#4361ee")
    ax.set_xlabel("Date")
    ax.set_ylabel("Predictions")
    ax.set_title("Daily Prediction Activity", fontsize=14, fontweight="bold")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(save_path, dpi=110, bbox_inches="tight")
    plt.close()
    return save_path


def plot_category_prediction_pie(cat_counts: dict, save_path: str = None) -> str:
    """Pie chart of predictions per category."""
    save_path = save_path or os.path.join(CHARTS_DIR, "prediction_pie.png")
    labels = list(cat_counts.keys())
    values = list(cat_counts.values())

    colors = plt.cm.get_cmap("tab20")(np.linspace(0, 1, len(labels)))
    fig, ax = plt.subplots(figsize=(10, 8))
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.1f%%",
        colors=colors, startangle=140,
        wedgeprops={"edgecolor": "white", "linewidth": 1.5}
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Predictions by Category", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(save_path, dpi=110, bbox_inches="tight")
    plt.close()
    return save_path
