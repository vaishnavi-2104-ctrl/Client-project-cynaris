"""
config.py
ShopSmart Retail - Application Configuration
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "shopsmart-retail-secret-2024")
    DEBUG = os.environ.get("FLASK_DEBUG", "True") == "True"
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", 5000))

    # Paths
    BASE_DIR = BASE_DIR
    FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
    MODELS_DIR = os.path.join(BASE_DIR, "models")
    DATASET_DIR = os.path.join(BASE_DIR, "dataset")
    OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
    LOGS_DIR = os.path.join(BASE_DIR, "logs")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "dataset", "uploads")

    # Upload settings
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    ALLOWED_EXTENSIONS = {"csv"}

    # ML settings
    TFIDF_MAX_FEATURES = 15000
    TFIDF_NGRAM_RANGE = (1, 2)
    TEST_SIZE = 0.2
    RANDOM_STATE = 42
    MIN_ACCURACY_TARGET = 0.82

    # CORS
    CORS_ORIGINS = ["http://localhost:5000", "http://127.0.0.1:5000"]

    @staticmethod
    def ensure_dirs():
        dirs = [
            Config.MODELS_DIR,
            Config.UPLOAD_FOLDER,
            os.path.join(Config.DATASET_DIR, "raw"),
            os.path.join(Config.DATASET_DIR, "processed"),
            os.path.join(Config.OUTPUTS_DIR, "confusion_matrix"),
            os.path.join(Config.OUTPUTS_DIR, "charts"),
            os.path.join(Config.OUTPUTS_DIR, "reports"),
            os.path.join(Config.OUTPUTS_DIR, "predictions"),
            Config.LOGS_DIR,
        ]
        for d in dirs:
            os.makedirs(d, exist_ok=True)
