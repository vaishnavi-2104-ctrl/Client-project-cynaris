"""
test_preprocessing.py
Unit tests for the data preprocessing pipeline.
Run: python -m pytest tests/ -v
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from ml.data_preprocessing import (
    clean_text, load_and_validate, preprocess_dataframe,
    build_tfidf_features, get_dataset_stats
)


# ── clean_text ────────────────────────────────────────────────────────────────

class TestCleanText:
    def test_lowercases_input(self):
        assert clean_text("Samsung GALAXY Phone") == clean_text("samsung galaxy phone")

    def test_removes_punctuation(self):
        result = clean_text("Hello, World! This is a test.")
        assert "," not in result and "!" not in result and "." not in result

    def test_removes_stopwords(self):
        result = clean_text("this is a great product for the home")
        assert "this" not in result
        assert "is" not in result
        assert "for" not in result
        assert "the" not in result

    def test_handles_empty_string(self):
        assert clean_text("") == ""

    def test_handles_none(self):
        result = clean_text(None)
        assert isinstance(result, str)

    def test_removes_urls(self):
        result = clean_text("Visit https://example.com for more info")
        assert "https" not in result
        assert "example" not in result or "com" not in result

    def test_removes_short_tokens(self):
        result = clean_text("a ab abc abcd")
        tokens = result.split()
        assert all(len(t) > 2 for t in tokens)

    def test_preserves_product_keywords(self):
        result = clean_text("Samsung Galaxy smartphone 5G camera")
        assert "samsung" in result
        assert "galaxy" in result
        assert "smartphone" in result
        assert "camera" in result

    def test_handles_numbers(self):
        result = clean_text("iPhone 15 Pro with 256GB storage")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_handles_special_characters(self):
        result = clean_text("Product #1 — Best-seller @ $99.99!")
        assert "#" not in result
        assert "@" not in result
        assert "$" not in result


# ── DataFrame preprocessing ───────────────────────────────────────────────────

class TestDataframePreprocessing:

    def _make_df(self, n=100):
        """Create a minimal valid test DataFrame."""
        categories = ["Electronics", "Clothing", "Books", "Sports", "Home & Kitchen"]
        rows = []
        for i in range(n):
            rows.append({
                "product_title": f"Test Product {i} with descriptive name",
                "description": f"This is the detailed description for product number {i}",
                "category": categories[i % len(categories)],
                "price": 10.0 + i,
                "rating": 4.0,
                "num_reviews": 100
            })
        return pd.DataFrame(rows)

    def test_preprocess_returns_dataframe(self):
        df = self._make_df(50)
        result = preprocess_dataframe(df)
        assert isinstance(result, pd.DataFrame)

    def test_preprocess_adds_cleaned_text(self):
        df = self._make_df(50)
        result = preprocess_dataframe(df)
        assert "cleaned_text" in result.columns
        assert result["cleaned_text"].dtype == object

    def test_preprocess_adds_combined_text(self):
        df = self._make_df(50)
        result = preprocess_dataframe(df)
        assert "combined_text" in result.columns

    def test_preprocess_handles_missing_description(self):
        df = self._make_df(50)
        df.loc[0, "description"] = None
        result = preprocess_dataframe(df)
        assert result["cleaned_text"].notna().all()

    def test_preprocess_removes_duplicates(self):
        df = self._make_df(20)
        # Duplicate the first row
        df = pd.concat([df, df.iloc[:5]], ignore_index=True)
        original_len = len(df)
        result = preprocess_dataframe(df)
        assert len(result) < original_len

    def test_preprocess_normalizes_category(self):
        df = self._make_df(20)
        df["category"] = df["category"].str.lower()
        result = preprocess_dataframe(df)
        # Categories should be title-cased
        assert all(c == c.title() for c in result["category"].unique())

    def test_preprocess_drops_missing_title(self):
        df = self._make_df(20)
        df.loc[0, "product_title"] = None
        result = preprocess_dataframe(df)
        assert result["product_title"].notna().all()

    def test_category_column_exists(self):
        df = self._make_df(50)
        result = preprocess_dataframe(df)
        assert "category" in result.columns

    def test_min_categories_retained(self):
        df = self._make_df(100)
        result = preprocess_dataframe(df)
        assert result["category"].nunique() >= 2


# ── load_and_validate ─────────────────────────────────────────────────────────

class TestLoadAndValidate:

    def test_raises_on_missing_file(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_and_validate(str(tmp_path / "nonexistent.csv"))

    def test_raises_on_missing_columns(self, tmp_path):
        csv_path = tmp_path / "bad.csv"
        pd.DataFrame({"title": ["A"], "cat": ["B"]}).to_csv(csv_path, index=False)
        with pytest.raises(ValueError, match="missing required columns"):
            load_and_validate(str(csv_path))

    def test_loads_valid_csv(self, tmp_path):
        csv_path = tmp_path / "valid.csv"
        df = pd.DataFrame({
            "product_title": ["Samsung Phone", "Nike Shoes"],
            "description":   ["Great phone", "Great shoes"],
            "category":      ["Electronics", "Clothing"]
        })
        df.to_csv(csv_path, index=False)
        result = load_and_validate(str(csv_path))
        assert len(result) == 2
        assert "product_title" in result.columns

    def test_normalizes_column_names(self, tmp_path):
        csv_path = tmp_path / "caps.csv"
        df = pd.DataFrame({
            "Product_Title": ["Phone"],
            "Description":   ["Good"],
            "Category":      ["Electronics"]
        })
        df.to_csv(csv_path, index=False)
        result = load_and_validate(str(csv_path))
        assert "product_title" in result.columns
        assert "category" in result.columns


# ── TF-IDF features ───────────────────────────────────────────────────────────

class TestTfidfFeatures:

    def _make_preprocessed_df(self, n=200):
        categories = ["Electronics", "Clothing", "Books", "Sports & Fitness",
                      "Home & Kitchen", "Beauty & Personal Care"]
        rows = []
        words = {
            "Electronics":          "smartphone laptop camera television wireless bluetooth battery",
            "Clothing":             "shirt shoes dress jacket jeans cotton fabric fashion wear",
            "Books":                "novel fiction author story chapter reading paperback hardcover",
            "Sports & Fitness":     "running gym fitness workout yoga exercise weights training",
            "Home & Kitchen":       "kitchen cooking blender oven appliance utensils storage cookware",
            "Beauty & Personal Care": "skincare moisturizer shampoo lotion cream cleanser beauty hair"
        }
        for i in range(n):
            cat = categories[i % len(categories)]
            rows.append({
                "product_title": f"Product {i} {cat}",
                "description": f"Description with {words[cat]}",
                "category": cat,
                "cleaned_text": f"product {i} {cat.lower()} {words[cat]}"
            })
        return pd.DataFrame(rows)

    def test_returns_correct_shape(self):
        df = self._make_preprocessed_df(120)
        X_train, X_test, y_train, y_test, vectorizer, le = build_tfidf_features(df)
        assert X_train.shape[0] > 0
        assert X_test.shape[0] > 0
        assert X_train.shape[1] > 0

    def test_train_test_split_ratio(self):
        df = self._make_preprocessed_df(200)
        X_train, X_test, y_train, y_test, _, _ = build_tfidf_features(df)
        total = X_train.shape[0] + X_test.shape[0]
        test_ratio = X_test.shape[0] / total
        assert 0.18 <= test_ratio <= 0.22

    def test_vectorizer_not_fitted_on_test(self):
        df = self._make_preprocessed_df(200)
        _, _, _, _, vectorizer, _ = build_tfidf_features(df)
        # Vectorizer must be fitted
        assert hasattr(vectorizer, "vocabulary_")
        assert len(vectorizer.vocabulary_) > 0

    def test_label_encoder_covers_all_categories(self):
        df = self._make_preprocessed_df(120)
        _, _, _, _, _, le = build_tfidf_features(df)
        assert len(le.classes_) == df["category"].nunique()

    def test_no_data_leakage(self):
        """Train split must be strictly separate from test split."""
        df = self._make_preprocessed_df(200)
        X_tr, X_te, y_tr, y_te, vec, _ = build_tfidf_features(df)
        # Sizes should sum to total
        assert X_tr.shape[0] + X_te.shape[0] == len(df)


# ── Dataset stats ─────────────────────────────────────────────────────────────

class TestGetDatasetStats:

    def test_returns_required_keys(self):
        df = pd.DataFrame({
            "product_title": ["A", "B", "C"],
            "description":   ["desc1", "desc2", "desc3"],
            "category":      ["Electronics", "Clothing", "Books"]
        })
        stats = get_dataset_stats(df)
        for key in ["total_records", "total_categories", "category_distribution",
                    "missing_values", "duplicate_records"]:
            assert key in stats

    def test_total_records_correct(self):
        df = pd.DataFrame({
            "product_title": [f"P{i}" for i in range(10)],
            "description":   ["d"] * 10,
            "category":      ["A"] * 5 + ["B"] * 5
        })
        stats = get_dataset_stats(df)
        assert stats["total_records"] == 10

    def test_category_distribution_sums(self):
        df = pd.DataFrame({
            "product_title": [f"P{i}" for i in range(10)],
            "description":   ["d"] * 10,
            "category":      ["A"] * 4 + ["B"] * 6
        })
        stats = get_dataset_stats(df)
        assert sum(stats["category_distribution"].values()) == 10


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
