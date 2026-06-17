from pathlib import Path

import click
from flask import Flask
from config import DevelopmentConfig
from app.extensions import bcrypt, login_manager
 
 
def create_app(config_class=DevelopmentConfig):
    project_root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        static_folder=str(project_root / "static"),
        static_url_path="/static",
    )
    app.config.from_object(config_class)

    if not app.config.get("MONGO_URI"):
        raise RuntimeError("MONGO_URI is missing. Add it to the project .env file.")
 
    # Initialize extensions. Mongo is initialized lazily on first DB use so
    # public pages can load even when Atlas/DNS is temporarily unavailable.
    app.config["MONGO_READY"] = False
    app.config["MONGO_INIT_ATTEMPTED"] = False
    app.config["MONGO_ERROR"] = ""
    bcrypt.init_app(app)
    login_manager.init_app(app)

    @app.cli.command("init-db")
    def init_db_command():
        from app.models import init_db

        if init_db(app):
            click.echo("MongoDB indexes and starter common passwords are ready.")
        else:
            click.echo("MongoDB setup failed. Check Atlas network access/TLS.")
 
    # Register blueprints
    from app.auth import auth
    from app.routes import main
 
    app.register_blueprint(auth)
    app.register_blueprint(main)
 
    return app
 
