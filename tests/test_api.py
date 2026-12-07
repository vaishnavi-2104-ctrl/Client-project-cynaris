"""
test_api.py
Integration tests for the Flask REST API endpoints.
Uses Flask test client — no running server required.
"""

import os
import sys
import json
import pytest
import tempfile
import io

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

MODEL_TRAINED = os.path.exists(os.path.join(BASE_DIR, "models", "shopsmart_model_v1.pkl"))
requires_model = pytest.mark.skipif(not MODEL_TRAINED, reason="Model not trained — run python run.py --train first")


@pytest.fixture(scope="module")
def app():
    """Create Flask test application."""
    from backend.app import create_app
    application = create_app()
    application.config["TESTING"] = True
    application.config["DEBUG"]   = False
    return application


@pytest.fixture(scope="module")
def client(app):
    return app.test_client()


# ── Health ────────────────────────────────────────────────────────────────────

class TestHealthEndpoint:

    def test_health_returns_200(self, client):
        res = client.get("/api/health")
        assert res.status_code == 200

    def test_health_returns_success(self, client):
        data = json.loads(res := client.get("/api/health").data)
        assert data["success"] is True

    def test_health_has_model_trained_field(self, client):
        data = json.loads(client.get("/api/health").data)
        assert "model_trained" in data["data"]

    def test_health_has_version(self, client):
        data = json.loads(client.get("/api/health").data)
        assert "version" in data["data"]


# ── Dashboard ─────────────────────────────────────────────────────────────────

class TestDashboardEndpoint:

    def test_dashboard_stats_returns_200(self, client):
        res = client.get("/api/dashboard/stats")
        assert res.status_code == 200

    def test_dashboard_has_required_fields(self, client):
        data = json.loads(client.get("/api/dashboard/stats").data)
        assert data["success"] is True
        d = data["data"]
        for field in ["total_products", "total_categories", "total_predictions"]:
            assert field in d, f"Missing field: {field}"

    def test_dashboard_total_products_is_int(self, client):
        data = json.loads(client.get("/api/dashboard/stats").data)
        assert isinstance(data["data"]["total_products"], int)


# ── Products CRUD ─────────────────────────────────────────────────────────────

class TestProductsEndpoints:

    def test_list_products_returns_200(self, client):
        res = client.get("/api/products")
        assert res.status_code == 200

    def test_list_products_has_pagination(self, client):
        data = json.loads(client.get("/api/products").data)
        assert "products" in data["data"]
        assert "total" in data["data"]
        assert "page" in data["data"]

    def test_list_products_with_search(self, client):
        res = client.get("/api/products?search=samsung")
        assert res.status_code == 200

    def test_list_products_with_category_filter(self, client):
        res = client.get("/api/products?category=Electronics")
        assert res.status_code == 200

    def test_create_product_success(self, client):
        payload = {
            "product_title": "Test API Product",
            "description":   "Created by automated test",
            "category":      "Electronics",
            "price":         29.99,
            "rating":        4.5
        }
        res  = client.post("/api/products", json=payload)
        data = json.loads(res.data)
        assert res.status_code == 201
        assert data["success"] is True
        assert "id" in data["data"]
        return data["data"]["id"]

    def test_create_product_missing_title_fails(self, client):
        res  = client.post("/api/products", json={"category": "Electronics"})
        data = json.loads(res.data)
        assert res.status_code == 400
        assert data["success"] is False

    def test_create_product_missing_category_fails(self, client):
        res  = client.post("/api/products", json={"product_title": "Test"})
        data = json.loads(res.data)
        assert res.status_code == 400
        assert data["success"] is False

    def test_get_product_by_id(self, client):
        # Create then fetch
        create_res = client.post("/api/products", json={
            "product_title": "Get By ID Test", "description": "desc", "category": "Books"
        })
        pid = json.loads(create_res.data)["data"]["id"]
        res  = client.get(f"/api/products/{pid}")
        data = json.loads(res.data)
        assert res.status_code == 200
        assert data["data"]["product_title"] == "Get By ID Test"

    def test_get_nonexistent_product_returns_404(self, client):
        res = client.get("/api/products/999999")
        assert res.status_code == 404

    def test_update_product(self, client):
        create_res = client.post("/api/products", json={
            "product_title": "Update Test Product", "description": "old", "category": "Clothing"
        })
        pid = json.loads(create_res.data)["data"]["id"]
        update_res = client.put(f"/api/products/{pid}", json={"description": "updated description"})
        assert json.loads(update_res.data)["success"] is True

    def test_delete_product(self, client):
        create_res = client.post("/api/products", json={
            "product_title": "Delete Me Product", "description": "temp", "category": "Books"
        })
        pid = json.loads(create_res.data)["data"]["id"]
        del_res  = client.delete(f"/api/products/{pid}")
        data = json.loads(del_res.data)
        assert data["success"] is True
        # Confirm gone
        get_res = client.get(f"/api/products/{pid}")
        assert get_res.status_code == 404

    def test_product_categories_endpoint(self, client):
        res  = client.get("/api/products/categories")
        data = json.loads(res.data)
        assert res.status_code == 200
        assert "categories" in data["data"]


# ── Prediction ────────────────────────────────────────────────────────────────

class TestPredictionEndpoints:

    @requires_model
    def test_predict_returns_200(self, client):
        res = client.post("/api/predict", json={
            "product_title": "Samsung Galaxy Smartphone",
            "description":   "Latest 5G smartphone with advanced camera"
        })
        assert res.status_code == 200

    @requires_model
    def test_predict_returns_category(self, client):
        res  = client.post("/api/predict", json={"product_title": "Nike Running Shoes", "description": "Athletic footwear"})
        data = json.loads(res.data)
        assert data["success"] is True
        assert "predicted_category" in data["data"]
        assert isinstance(data["data"]["predicted_category"], str)

    @requires_model
    def test_predict_confidence_range(self, client):
        res  = client.post("/api/predict", json={"product_title": "Harry Potter Book", "description": "Fantasy novel"})
        data = json.loads(res.data)
        conf = data["data"]["confidence"]
        assert 0.0 <= conf <= 1.0

    def test_predict_missing_title_fails(self, client):
        res  = client.post("/api/predict", json={"description": "No title provided"})
        data = json.loads(res.data)
        assert res.status_code == 400
        assert data["success"] is False

    def test_predict_non_json_fails(self, client):
        res = client.post("/api/predict", data="not json", content_type="text/plain")
        assert res.status_code in [400, 415]

    @requires_model
    def test_batch_predict(self, client):
        records = [
            {"product_title": "Samsung Phone", "description": "Smartphone"},
            {"product_title": "Yoga Mat", "description": "Exercise mat"},
        ]
        res  = client.post("/api/predict/batch", json={"records": records})
        data = json.loads(res.data)
        assert res.status_code == 200
        assert data["data"]["total"] == 2

    def test_batch_predict_no_records_fails(self, client):
        res  = client.post("/api/predict/batch", json={"records": []})
        assert res.status_code == 400


# ── Prediction History ────────────────────────────────────────────────────────

class TestPredictionHistory:

    def test_history_returns_200(self, client):
        res = client.get("/api/history")
        assert res.status_code == 200

    def test_history_has_pagination(self, client):
        data = json.loads(client.get("/api/history").data)
        assert "predictions" in data["data"]
        assert "total" in data["data"]

    def test_history_stats_returns_200(self, client):
        res = client.get("/api/history/stats")
        assert res.status_code == 200

    def test_history_with_category_filter(self, client):
        res = client.get("/api/history?category=Electronics")
        assert res.status_code == 200

    def test_history_with_search(self, client):
        res = client.get("/api/history?search=samsung")
        assert res.status_code == 200


# ── Model Management ──────────────────────────────────────────────────────────

class TestModelEndpoints:

    def test_model_info_returns_200(self, client):
        res = client.get("/api/model/info")
        assert res.status_code == 200

    def test_model_runs_returns_200(self, client):
        res = client.get("/api/model/runs")
        assert res.status_code == 200

    def test_training_status_returns_200(self, client):
        res = client.get("/api/model/training/status")
        assert res.status_code == 200


# ── Analytics ─────────────────────────────────────────────────────────────────

class TestAnalyticsEndpoints:

    def test_analytics_summary_returns_200(self, client):
        res = client.get("/api/analytics/summary")
        assert res.status_code == 200

    def test_charts_list_returns_200(self, client):
        res = client.get("/api/analytics/charts/list")
        assert res.status_code == 200

    def test_nonexistent_chart_returns_404(self, client):
        res = client.get("/api/analytics/charts/nonexistent_chart")
        assert res.status_code == 404


# ── Dataset Upload ────────────────────────────────────────────────────────────

class TestDatasetUpload:

    def _make_csv_bytes(self, valid=True):
        if valid:
            content = "product_title,description,category\n"
            content += "Samsung Phone,Great phone,Electronics\n" * 60
        else:
            content = "wrong_col1,wrong_col2\nA,B\n"
        return content.encode("utf-8")

    def test_upload_valid_csv_returns_200(self, client):
        data = {"file": (io.BytesIO(self._make_csv_bytes()), "test.csv")}
        res  = client.post("/api/dataset/upload", data=data, content_type="multipart/form-data")
        assert res.status_code == 200
        result = json.loads(res.data)
        assert result["success"] is True

    def test_upload_invalid_columns_fails(self, client):
        data = {"file": (io.BytesIO(self._make_csv_bytes(valid=False)), "bad.csv")}
        res  = client.post("/api/dataset/upload", data=data, content_type="multipart/form-data")
        result = json.loads(res.data)
        assert result["success"] is False

    def test_upload_no_file_fails(self, client):
        res  = client.post("/api/dataset/upload")
        assert res.status_code == 400

    def test_upload_non_csv_fails(self, client):
        data = {"file": (io.BytesIO(b"not a csv"), "test.txt")}
        res  = client.post("/api/dataset/upload", data=data, content_type="multipart/form-data")
        result = json.loads(res.data)
        assert result["success"] is False


# ── Frontend Routes ───────────────────────────────────────────────────────────

class TestFrontendRoutes:

    def test_index_returns_200(self, client):
        res = client.get("/")
        assert res.status_code == 200

    def test_dashboard_returns_200(self, client):
        res = client.get("/dashboard")
        assert res.status_code == 200

    def test_prediction_page_returns_200(self, client):
        res = client.get("/prediction")
        assert res.status_code == 200

    def test_analytics_page_returns_200(self, client):
        res = client.get("/analytics")
        assert res.status_code == 200

    def test_dataset_page_returns_200(self, client):
        res = client.get("/dataset")
        assert res.status_code == 200

    def test_history_page_returns_200(self, client):
        res = client.get("/history")
        assert res.status_code == 200

    def test_model_management_page_returns_200(self, client):
        res = client.get("/model-management")
        assert res.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
