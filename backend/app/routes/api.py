from flask import Blueprint, current_app, jsonify, request

from app.services.database import DatabaseError, get_dashboard_data, save_detection
from app.services.detector import DetectorError, classify_url

api = Blueprint("api", __name__)


@api.post("/analyze")
def analyze():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("url"), str):
        return jsonify({"error": "Send a JSON object with a URL string."}), 400

    try:
        result = classify_url(payload["url"], current_app.config["MODEL_PATH"])
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except DetectorError as error:
        current_app.logger.error("URL detector unavailable: %s", error)
        return jsonify({"error": "The detection model is not ready. Train it first."}), 503

    try:
        result["id"] = save_detection(result)
    except DatabaseError as error:
        current_app.logger.error("Could not save detection: %s", error)
        return jsonify({
            "error": "The URL was analyzed, but history could not be saved. "
                     "Check the MySQL setup and try again."
        }), 503
    return jsonify(result)


@api.get("/dashboard")
def dashboard_data():
    try:
        return jsonify(get_dashboard_data())
    except DatabaseError as error:
        current_app.logger.error("Could not load dashboard history: %s", error)
        return jsonify({
            "error": "Cannot load detection history. Check that MySQL is running "
                     "and the database schema has been installed."
        }), 503
