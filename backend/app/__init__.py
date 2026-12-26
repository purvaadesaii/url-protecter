import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

from app.routes.api import api


def create_app():
    project_dir = Path(__file__).resolve().parents[1]
    load_dotenv(project_dir / ".env")

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "development-only-change-me")
    app.config["FLASK_DEBUG"] = os.getenv("FLASK_DEBUG", "0")
    app.config["MODEL_PATH"] = project_dir / os.getenv(
        "MODEL_PATH", "ml/models/url_model.joblib"
    )
    app.register_blueprint(api, url_prefix="/api")

    @app.get("/")
    def dashboard():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app
