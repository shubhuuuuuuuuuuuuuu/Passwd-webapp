import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def add_mongo_timeouts(uri):
    if not uri:
        return uri

    options = []
    if "serverSelectionTimeoutMS=" not in uri:
        options.append("serverSelectionTimeoutMS=5000")
    if "connectTimeoutMS=" not in uri:
        options.append("connectTimeoutMS=5000")

    if not options:
        return uri

    separator = "&" if "?" in uri else "?"
    return f"{uri}{separator}{'&'.join(options)}"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    MONGO_URI = add_mongo_timeouts(os.getenv("MONGO_URI"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
