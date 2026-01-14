# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file handles creating, reading, updating, and deleting lessons (CRUD).

from flask import Blueprint, jsonify, request
from models import db, Lesson
from auth import token_required, get_current_user
from utils.validation import role_required

lessons_bp = Blueprint("lessons_bp", __name__, url_prefix="/api/lessons")


# Get all lessons (public)
@lessons_bp.route("", methods=["GET"])
def get_lessons():
    lessons = Lesson.query.all()
    return jsonify([lesson.to_dict() for lesson in lessons])


# Get a single lesson by ID
@lessons_bp.route("/<int:lesson_id>", methods=["GET"])
def get_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    return jsonify(lesson.to_dict())


# Create a new lesson (Teachers only)
# Create a new lesson (Teachers only)
@lessons_bp.route("", methods=["POST"])
@token_required
@role_required("teacher")
def create_lesson():
    user = get_current_user()

    # Handle both JSON and Multipart/Form-Data
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    # Manual validation
    required = ["title", "subject", "grade", "content"]
    if not all(k in data for k in required):
        return (
            jsonify(
                {"error": "Missing required fields (title, subject, grade, content)"}
            ),
            400,
        )

    lesson = Lesson(
        title=data.get("title"),
        subject=data.get("subject"),
        grade=data.get("grade"),
        content=data.get("content"),
        teacher_id=user.id,
        attachment_type=data.get("attachment_type"),
        youtube_link=data.get("youtube_link"),
    )

    # Handle File Upload
    if "file" in request.files:
        file = request.files["file"]
        if file and file.filename != "":
            from werkzeug.utils import secure_filename
            import os
            from flask import current_app

            filename = secure_filename(file.filename)
            # Ensure unique filename to avoid overwrites (simple timestamp prepend)
            import time

            timestamp = int(time.time())
            unique_filename = f"{timestamp}_{filename}"

            upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads")
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)

            upload_path = os.path.join(upload_folder, unique_filename)
            file.save(upload_path)

            if lesson.attachment_type == "pdf":
                lesson.pdf_file = unique_filename
            elif lesson.attachment_type == "video":
                lesson.video_file = unique_filename

    db.session.add(lesson)
    db.session.commit()
    return jsonify(lesson.to_dict()), 201


@lessons_bp.route(
    "/<int:lesson_id>", methods=["PUT", "POST"]
)  # Support POST for multipart update if needed
@token_required
@role_required("teacher")
def update_lesson(lesson_id):
    user = get_current_user()
    lesson = Lesson.query.get_or_404(lesson_id)
    if lesson.teacher_id != user.id:
        return jsonify({"error": "Unauthorized"}), 403

    # Handle both JSON and Multipart/Form-Data
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    lesson.title = data.get("title", lesson.title)
    lesson.subject = data.get("subject", lesson.subject)
    lesson.grade = data.get("grade", lesson.grade)
    lesson.content = data.get("content", lesson.content)
    lesson.attachment_type = data.get("attachment_type", lesson.attachment_type)
    lesson.youtube_link = data.get("youtube_link", lesson.youtube_link)

    # Handle File Upload
    if "file" in request.files:
        file = request.files["file"]
        if file and file.filename != "":
            from werkzeug.utils import secure_filename
            import os
            from flask import current_app

            filename = secure_filename(file.filename)
            import time

            timestamp = int(time.time())
            unique_filename = f"{timestamp}_{filename}"

            upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads")
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)

            upload_path = os.path.join(upload_folder, unique_filename)
            file.save(upload_path)

            if lesson.attachment_type == "pdf":
                lesson.pdf_file = unique_filename
                lesson.video_file = None  # Clear other file types
            elif lesson.attachment_type == "video":
                lesson.video_file = unique_filename
                lesson.pdf_file = None

    db.session.commit()
    return jsonify(lesson.to_dict())


@lessons_bp.route("/<int:lesson_id>", methods=["DELETE"])
@token_required
@role_required("teacher")
def delete_lesson(lesson_id):
    user = get_current_user()
    lesson = Lesson.query.get_or_404(lesson_id)
    if lesson.teacher_id != user.id:
        return jsonify({"error": "Unauthorized"}), 403
    db.session.delete(lesson)
    db.session.commit()
    return jsonify({"message": "Lesson deleted"})
