from flask_pymongo import PyMongo
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask import current_app
from pymongo.errors import PyMongoError

mongo = PyMongo()
bcrypt = Bcrypt()
login_manager = LoginManager()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"


def summarize_mongo_error(error):
    message = str(error).replace("\n", " ")

    if "SSL handshake failed" in message:
        return (
            "SSL handshake failed while connecting to MongoDB Atlas. "
            "Check Atlas Network Access/IP allowlist, TLS, and Python runtime."
        )

    if "resolution lifetime expired" in message or "DNS" in message:
        return "MongoDB SRV DNS lookup timed out. Check internet/DNS access."

    return message[:300]


def get_db():
    init_mongo_app(current_app._get_current_object())

    return mongo.db


def get_mongo_client():
    init_mongo_app(current_app._get_current_object())

    return mongo.cx


def init_mongo_app(app):
    if app.config.get("MONGO_READY"):
        return

    if app.config.get("MONGO_INIT_ATTEMPTED"):
        error = app.config.get("MONGO_ERROR", "MongoDB is not connected.")
        raise PyMongoError(error)

    try:
        mongo.init_app(app)
    except PyMongoError as exc:
        app.config["MONGO_READY"] = False
        app.config["MONGO_INIT_ATTEMPTED"] = True
        app.config["MONGO_ERROR"] = summarize_mongo_error(exc)
        raise PyMongoError(app.config["MONGO_ERROR"]) from exc

    app.config["MONGO_READY"] = True
    app.config["MONGO_INIT_ATTEMPTED"] = True
    app.config["MONGO_ERROR"] = ""
