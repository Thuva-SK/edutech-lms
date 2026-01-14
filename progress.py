# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file tracks how much of a lesson a student has completed.

from flask import Blueprint, request, jsonify
from flask_cors import CORS
from models import db, LessonProgress
from auth import token_required, get_current_user
from datetime import datetime
from utils.validation import role_required, validate_required_fields

progress_bp = Blueprint("progress_bp", __name__, url_prefix="/api/progress")
CORS(progress_bp)


# Get progress for a student
@progress_bp.route("", methods=["GET"])
@token_required
@role_required("student", "teacher")
def get_progress():
    user = get_current_user()
    user_id = request.args.get("user_id")

    # Validation checks
    if not user_id:
        return jsonify({"error": "Missing user_id parameter"}), 400
    if str(user.id) != user_id:
        return jsonify({"error": "Unauthorized access"}), 403

    progress_records = LessonProgress.query.filter_by(user_id=user.id).all()
    return jsonify([record.to_dict() for record in progress_records])


# Update progress (e.g., when a student finishes a video)
@progress_bp.route("", methods=["POST"])
@token_required
@validate_required_fields(["lesson_id"])
@role_required("student", "teacher")
def update_progress():
    user = get_current_user()
    data = request.get_json()
    lesson_id = data.get("lesson_id")

    progress = LessonProgress.query.filter_by(
        user_id=user.id, lesson_id=lesson_id
    ).first()
    if not progress:
        progress = LessonProgress(
            user_id=user.id,
            lesson_id=lesson_id,
            progress_percentage=0,
            last_accessed=datetime.utcnow(),
        )
        db.session.add(progress)

    progress.progress_percentage = data.get("progress", progress.progress_percentage)
    progress.last_accessed = datetime.utcnow()
    if progress.progress_percentage >= 100:
        progress.completed = True

    try:
        db.session.commit()
        return jsonify({"message": "Progress updated successfully"})
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Failed to update progress"}), 500
