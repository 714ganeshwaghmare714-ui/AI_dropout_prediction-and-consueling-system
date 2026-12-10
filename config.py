import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
    MODEL_PATH = os.path.join(os.path.dirname(__file__), "ml", "saved_models", "dropout_model.joblib")

    @classmethod
    def validate(cls):
        if not cls.SECRET_KEY or not cls.SQLALCHEMY_DATABASE_URI:
            raise RuntimeError("Set SECRET_KEY and DATABASE_URL in .env before starting.")
