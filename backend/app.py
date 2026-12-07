"""
app.py
ShopSmart Retail - Flask application factory.
"""

import os
import sys
import logging

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from flask import Flask, send_from_directory, redirect
from backend.config import Config
from backend.utils import setup_logging
from backend.routes import api
from database.db import init_db


def create_app() -> Flask:
    Config.ensure_dirs()
    setup_logging(os.path.join(Config.LOGS_DIR, "application.log"))

    app = Flask(
        __name__,
        static_folder=Config.FRONTEND_DIR,
        static_url_path=""
    )
    app.config.from_object(Config)
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    # Initialize database
    init_db()

    # Seed database from CSV if products table is empty
    _seed_database_if_empty()

    # Register API blueprints
    app.register_blueprint(api)
    from backend.routes_extended import api_ext
    app.register_blueprint(api_ext)

    # ── Frontend routes ──────────────────────────────
    @app.route("/")
    def index():
        return send_from_directory(Config.FRONTEND_DIR, "index.html")

    @app.route("/dashboard")
    def dashboard():
        return send_from_directory(Config.FRONTEND_DIR, "dashboard.html")

    @app.route("/prediction")
    def prediction():
        return send_from_directory(Config.FRONTEND_DIR, "prediction.html")

    @app.route("/analytics")
    def analytics():
        return send_from_directory(Config.FRONTEND_DIR, "analytics.html")

    @app.route("/dataset")
    def dataset():
        return send_from_directory(Config.FRONTEND_DIR, "dataset.html")

    @app.route("/model-management")
    def model_management():
        return send_from_directory(Config.FRONTEND_DIR, "model_management.html")

    @app.route("/history")
    def history():
        return send_from_directory(Config.FRONTEND_DIR, "history.html")

    @app.route("/reports")
    def reports():
        return send_from_directory(Config.FRONTEND_DIR, "reports.html")

    @app.route("/settings")
    def settings():
        return send_from_directory(Config.FRONTEND_DIR, "settings.html")

    @app.route("/notifications")
    def notifications():
        return send_from_directory(Config.FRONTEND_DIR, "notifications.html")

    @app.route("/comparison")
    def comparison():
        return send_from_directory(Config.FRONTEND_DIR, "comparison.html")

    @app.route("/data-quality")
    def data_quality():
        return send_from_directory(Config.FRONTEND_DIR, "data_quality.html")

    @app.route("/export-center")
    def export_center():
        return send_from_directory(Config.FRONTEND_DIR, "export_center.html")

    @app.route("/audit-log")
    def audit_log():
        return send_from_directory(Config.FRONTEND_DIR, "audit_log.html")

    # Static assets
    @app.route("/css/<path:filename>")
    def serve_css(filename):
        return send_from_directory(os.path.join(Config.FRONTEND_DIR, "css"), filename)

    @app.route("/js/<path:filename>")
    def serve_js(filename):
        return send_from_directory(os.path.join(Config.FRONTEND_DIR, "js"), filename)

    @app.route("/assets/<path:filename>")
    def serve_assets(filename):
        return send_from_directory(os.path.join(Config.FRONTEND_DIR, "assets"), filename)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return {"success": False, "message": "Resource not found"}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"success": False, "message": "Internal server error"}, 500

    @app.errorhandler(413)
    def request_too_large(e):
        return {"success": False, "message": "File too large (max 50MB)"}, 413

    # CORS headers
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
        return response

    logging.getLogger(__name__).info("ShopSmart Retail application initialized.")
    return app


def _seed_database_if_empty():
    """Populate the database with the CSV dataset if the products table is empty."""
    try:
        from database.db import get_total_products, bulk_insert_products
        if get_total_products() > 0:
            return

        raw_path = os.path.join(BASE_DIR, "dataset", "raw", "products.csv")
        if not os.path.exists(raw_path):
            logging.getLogger(__name__).info("Generating synthetic dataset for initial seed...")
            from ml.generate_dataset import generate_dataset
            generate_dataset(5000, raw_path)

        import pandas as pd
        df = pd.read_csv(raw_path)
        df.columns = [c.lower().strip() for c in df.columns]
        records = df.fillna("").to_dict(orient="records")
        count = bulk_insert_products(records)
        logging.getLogger(__name__).info(f"Seeded database with {count} products.")
    except Exception as e:
        logging.getLogger(__name__).warning(f"Database seeding skipped: {e}")
