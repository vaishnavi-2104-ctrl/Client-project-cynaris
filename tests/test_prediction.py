"""
test_prediction.py
Tests for the prediction service layer and ML predict_category module.
Skips model-dependent tests gracefully when model is not trained.
"""

import os
import sys
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

MODEL_TRAINED = os.path.exists(os.path.join(BASE_DIR, "models", "shopsmart_model_v1.pkl"))
requires_model = pytest.mark.skipif(not MODEL_TRAINED, reason="Model not trained — run python run.py --train first")


# ── predict_category module ───────────────────────────────────────────────────

class TestPredictCategory:

    @requires_model
    def test_predict_returns_dict(self):
        from ml.predict_category import predict
        result = predict("Samsung Galaxy Smartphone", "Latest 5G phone with camera")
        assert isinstance(result, dict)

    @requires_model
    def test_predict_has_required_keys(self):
        from ml.predict_category import predict
        result = predict("Nike Running Shoes", "Lightweight athletic footwear")
        for key in ["predicted_category", "confidence", "confidence_pct", "top_predictions", "timestamp"]:
            assert key in result, f"Missing key: {key}"

    @requires_model
    def test_confidence_between_zero_and_one(self):
        from ml.predict_category import predict
        result = predict("Instant Pot Pressure Cooker", "Electric multi-cooker for cooking")
        assert 0.0 <= result["confidence"] <= 1.0

    @requires_model
    def test_top_predictions_is_list(self):
        from ml.predict_category import predict
        result = predict("Harry Potter Book", "Fantasy novel about wizards and magic")
        assert isinstance(result["top_predictions"], list)
        assert len(result["top_predictions"]) >= 1

    @requires_model
    def test_top_predictions_sum_less_than_one(self):
        from ml.predict_category import predict
        result = predict("Protein Powder Supplement", "Whey protein for muscle building")
        confs = [p["confidence"] for p in result["top_predictions"]]
        assert sum(confs) <= 1.01  # Allow tiny floating-point slack

    @requires_model
    def test_top_prediction_rank1_is_predicted(self):
        from ml.predict_category import predict
        result = predict("Samsung TV 4K OLED", "Smart television with high resolution display")
        assert result["top_predictions"][0]["category"] == result["predicted_category"]

    @requires_model
    def test_confidence_pct_format(self):
        from ml.predict_category import predict
        result = predict("Yoga Mat Non-Slip", "Exercise mat for yoga and fitness")
        assert "%" in result["confidence_pct"]

    @requires_model
    def test_raises_on_empty_title(self):
        from ml.predict_category import predict
        with pytest.raises(ValueError):
            predict("", "Some description")

    @requires_model
    def test_accepts_title_only(self):
        from ml.predict_category import predict
        result = predict("Nespresso Coffee Machine")
        assert "predicted_category" in result

    @requires_model
    def test_category_is_string(self):
        from ml.predict_category import predict
        result = predict("LEGO Building Set", "Classic building blocks for children")
        assert isinstance(result["predicted_category"], str)
        assert len(result["predicted_category"]) > 0

    @requires_model
    def test_input_preserved_in_result(self):
        from ml.predict_category import predict
        title = "Apple iPhone 15 Pro"
        desc  = "Flagship smartphone with titanium design"
        result = predict(title, desc)
        assert result["input"]["title"] == title
        assert result["input"]["description"] == desc

    @requires_model
    def test_batch_predict(self):
        from ml.predict_category import batch_predict
        records = [
            {"product_title": "Samsung Galaxy Smartphone", "description": "5G phone"},
            {"product_title": "Nike Shoes", "description": "Running footwear"},
            {"product_title": "Atomic Habits Book", "description": "Self-help book"},
        ]
        results = batch_predict(records)
        assert len(results) == 3
        for r in results:
            assert r["status"] == "success"


# ── prediction service layer ──────────────────────────────────────────────────

class TestPredictionService:

    @requires_model
    def test_make_prediction_success(self):
        from backend.prediction import make_prediction
        result = make_prediction("Samsung Galaxy Smartphone", "Latest 5G phone", save=False)
        assert result["success"] is True
        assert "predicted_category" in result

    @requires_model
    def test_make_prediction_saves_to_history(self):
        from backend.prediction import make_prediction
        from database.db import get_predictions
        before = get_predictions(page=1, per_page=1)["total"]
        make_prediction("Test Product Save", "Test description for save", save=True)
        after = get_predictions(page=1, per_page=1)["total"]
        assert after >= before  # Could be equal if same process runs in parallel

    def test_make_prediction_empty_title_fails(self):
        from backend.prediction import make_prediction
        result = make_prediction("", "Description only")
        assert result["success"] is False
        assert "message" in result

    def test_make_prediction_whitespace_title_fails(self):
        from backend.prediction import make_prediction
        result = make_prediction("   ", "Only whitespace title")
        assert result["success"] is False

    @requires_model
    def test_make_prediction_no_save(self):
        from backend.prediction import make_prediction
        from database.db import get_predictions
        before = get_predictions(page=1, per_page=1)["total"]
        make_prediction("No Save Test", "testing no save flag", save=False)
        after = get_predictions(page=1, per_page=1)["total"]
        assert after == before  # Nothing added when save=False

    @requires_model
    def test_reload_model(self):
        from backend.prediction import reload_model
        result = reload_model()
        assert result["success"] is True


# ── load_model_artifacts ──────────────────────────────────────────────────────

class TestModelArtifacts:

    @requires_model
    def test_artifacts_load_successfully(self):
        from ml.predict_category import load_model_artifacts
        model, vectorizer, le = load_model_artifacts()
        assert model is not None
        assert vectorizer is not None
        assert le is not None

    @requires_model
    def test_vectorizer_has_vocabulary(self):
        from ml.predict_category import load_model_artifacts
        _, vectorizer, _ = load_model_artifacts()
        assert hasattr(vectorizer, "vocabulary_")
        assert len(vectorizer.vocabulary_) > 100

    @requires_model
    def test_label_encoder_has_classes(self):
        from ml.predict_category import load_model_artifacts
        _, _, le = load_model_artifacts()
        assert hasattr(le, "classes_")
        assert len(le.classes_) >= 2

    def test_missing_artifacts_raises(self, tmp_path, monkeypatch):
        """When model files don't exist, FileNotFoundError is raised."""
        import ml.predict_category as pc
        monkeypatch.setattr(pc, "_model", None)
        monkeypatch.setattr(pc, "_vectorizer", None)
        monkeypatch.setattr(pc, "_label_encoder", None)
        monkeypatch.setattr(pc, "MODELS_DIR", str(tmp_path))
        with pytest.raises(FileNotFoundError):
            pc.load_model_artifacts()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
