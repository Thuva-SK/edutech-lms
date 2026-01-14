from flask import Blueprint, request, jsonify
from auth import token_required
import ai_service
import logging

ai_bp = Blueprint("ai_bp", __name__)
logger = logging.getLogger(__name__)


@ai_bp.route("/ai/tutor", methods=["POST"])
@token_required
def ai_tutor():
    try:
        data = request.json
        if not data or "query" not in data:
            return jsonify({"error": "No query provided"}), 400

        query = data["query"]
        response = ai_service.get_ai_tutor_response(query)

        return jsonify({"response": response})
    except Exception as e:
        logger.error(f"Error in ai_tutor endpoint: {e}")
        return jsonify({"error": "Internal server error"}), 500


@ai_bp.route("/ai/generate", methods=["POST"])
@token_required
def ai_generate():
    try:
        # Check if user is teacher or admin
        from flask import g

        if g.current_user.role not in ["teacher", "admin"]:
            return jsonify({"error": "Unauthorized"}), 403

        data = request.json
        if not data or "topic" not in data:
            return jsonify({"error": "No topic provided"}), 400

        topic = data["topic"]
        content = ai_service.generate_content(topic)

        return jsonify({"content": content})
    except Exception as e:
        logger.error(f"Error in ai_generate endpoint: {e}")
        return jsonify({"error": "Internal server error"}), 500
