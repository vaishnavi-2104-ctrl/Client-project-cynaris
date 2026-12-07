"""
data_preprocessing.py
ShopSmart Retail - Data Preprocessing Pipeline
Handles text cleaning, feature extraction, and train/test split.
"""

import re
import os
import logging
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
import joblib

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "this", "that",
    "these", "those", "it", "its", "i", "you", "he", "she", "we", "they",
    "me", "him", "her", "us", "them", "my", "your", "his", "our", "their",
    "what", "which", "who", "whom", "how", "when", "where", "why", "not",
    "no", "nor", "so", "yet", "both", "either", "neither", "as", "if",
    "then", "than", "also", "just", "very", "too", "more", "most", "such"
}


def clean_text(text: str) -> str:
    """Clean and normalize a single text string."""
    if not isinstance(text, str):
        text = str(text) if text is not None else ""
    text = text.lower()
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    tokens = [t for t in text.split() if t not in STOPWORDS and len(t) > 2]
    return " ".join(tokens)


def load_and_validate(csv_path: str) -> pd.DataFrame:
    """Load CSV and validate required columns."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset not found: {csv_path}")

    df = pd.read_csv(csv_path)
    logger.info(f"Loaded dataset: {df.shape[0]} rows, {df.shape[1]} columns")

    required = {"product_title", "description", "category"}
    missing = required - set(df.columns.str.lower())
    if missing:
        raise ValueError(f"Dataset missing required columns: {missing}")

    df.columns = [c.lower().strip() for c in df.columns]
    return df


def preprocess_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Full preprocessing pipeline for the DataFrame."""
    original_len = len(df)

    # Drop rows with missing critical fields
    df = df.dropna(subset=["product_title", "category"])
    df["description"] = df["description"].fillna("")

    # Remove duplicates
    df = df.drop_duplicates(subset=["product_title", "description"])

    # Combine title + description for richer features
    df["combined_text"] = (
        df["product_title"].astype(str) + " " +
        df["product_title"].astype(str) + " " +   # title weighted 2x
        df["description"].astype(str)
    )

    # Clean combined text
    df["cleaned_text"] = df["combined_text"].apply(clean_text)

    # Remove empty text rows
    df = df[df["cleaned_text"].str.len() > 5]

    # Normalize category labels
    df["category"] = df["category"].str.strip().str.title()

    # Remove very rare categories (fewer than 5 samples)
    cat_counts = df["category"].value_counts()
    valid_cats = cat_counts[cat_counts >= 5].index
    df = df[df["category"].isin(valid_cats)]

    logger.info(f"Preprocessing complete: {original_len} → {len(df)} rows, "
                f"{df['category'].nunique()} categories")
    return df.reset_index(drop=True)


def build_tfidf_features(
    df: pd.DataFrame,
    max_features: int = 15000,
    ngram_range: tuple = (1, 2)
) -> tuple:
    """
    Fit TF-IDF vectorizer and return (X, y, vectorizer, label_encoder).
    Returns a leakage-aware split (vectorizer fit only on train).
    """
    from sklearn.preprocessing import LabelEncoder

    le = LabelEncoder()
    y = le.fit_transform(df["category"])

    X_text = df["cleaned_text"].values

    # Stratified split BEFORE fitting vectorizer
    X_train_text, X_test_text, y_train, y_test = train_test_split(
        X_text, y, test_size=0.2, random_state=42, stratify=y
    )

    vectorizer = TfidfVectorizer(
        max_features=max_features,
        ngram_range=ngram_range,
        sublinear_tf=True,
        min_df=2,
        max_df=0.95,
        analyzer="word",
        token_pattern=r"\b[a-z][a-z0-9]*\b"
    )

    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text)

    logger.info(f"TF-IDF features: {X_train.shape[1]} | "
                f"Train: {X_train.shape[0]}, Test: {X_test.shape[0]}")

    return X_train, X_test, y_train, y_test, vectorizer, le


def save_processed_dataset(df: pd.DataFrame, output_path: str) -> None:
    """Save the preprocessed DataFrame."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    logger.info(f"Processed dataset saved to {output_path}")


def get_dataset_stats(df: pd.DataFrame) -> dict:
    """Return summary statistics for the dashboard."""
    return {
        "total_records": len(df),
        "total_categories": df["category"].nunique(),
        "category_distribution": df["category"].value_counts().to_dict(),
        "missing_values": df.isnull().sum().to_dict(),
        "duplicate_records": int(df.duplicated().sum()),
        "columns": list(df.columns),
        "avg_title_length": float(df["product_title"].str.len().mean()),
        "avg_desc_length": float(df["description"].str.len().mean())
    }
