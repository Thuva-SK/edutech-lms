# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file handles admin features like user management and system settings.

from flask import Blueprint, jsonify, request, send_file, current_app
import json
from utils.curriculum_schema import validate_curriculum
import secrets
from models import (
    db,
    User,
    Lesson,
    Quiz,
    AdminLog,
    UserSession,
    LessonProgress,
    Curriculum,
)
from auth import token_required, get_current_user
from utils.validation import role_required
from datetime import datetime, timezone, timedelta
import os
import io
import csv

admin_bp = Blueprint("admin_bp", __name__, url_prefix="/api/admin")


def log_admin_action(action, target_type=None, target_id=None, details=None):
    admin = get_current_user()
    log = AdminLog(
        admin_id=admin.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
    )
    db.session.add(log)
    db.session.commit()


# System Overview Stats
@admin_bp.route("/stats", methods=["GET"])
@token_required
@role_required("admin")
def get_stats():
    total_users = User.query.count()
    total_lessons = Lesson.query.count()
    total_quizzes = Quiz.query.count()
    active_users = User.query.filter_by(status="active").count()

    # Calculate some extra stats for the frontend
    cpu_load = 12  # Placeholder for now
    pending_lessons = Lesson.query.filter_by(status="pending").count()
    pending_quizzes = Quiz.query.filter_by(status="pending").count()
    pending_alerts = pending_lessons + pending_quizzes

    return jsonify(
        {
            "total_users": total_users,
            "total_lessons": total_lessons,
            "total_quizzes": total_quizzes,
            "active_users": active_users,
            "cpu_load": cpu_load,
            "pending_alerts": pending_alerts,
        }
    )


# User Management
@admin_bp.route("/users", methods=["GET"])
@token_required
@role_required("admin")
def get_all_users():
    users = User.query.all()

    # Build a quick map of active session counts
    sessions = UserSession.query.filter_by(active=True).all()
    active_map = {}
    for s in sessions:
        active_map[s.user_id] = active_map.get(s.user_id, 0) + 1

    users_data = []
    for user in users:
        ud = user.to_dict()
        ud["active_sessions"] = active_map.get(user.id, 0)
        users_data.append(ud)

    return jsonify(users_data)


@admin_bp.route("/users", methods=["POST"])
@token_required
@role_required("admin")
def create_user():
    data = request.get_json() or {}
    required = ["username", "email", "role", "password"]
    missing = [r for r in required if not data.get(r)]
    if missing:
        return jsonify({"error": "Missing required fields", "fields": missing}), 400

    role = data.get("role")
    if role not in ["admin", "teacher", "student"]:
        return jsonify({"error": "Invalid role"}), 400

    if User.query.filter_by(email=data.get("email")).first():
        return jsonify({"error": "Email already in use"}), 409

    new_user = User(
        username=data.get("username"),
        email=data.get("email"),
        role=role,
        is_confirmed=data.get("is_confirmed", True),
        status=data.get("status", "active"),
    )
    new_user.set_password(data.get("password"))

    # Optional student fields
    if role == "student":
        new_user.grade = data.get("grade")
        new_user.stream = data.get("stream")
        if data.get("subjects"):
            new_user.subjects = json.dumps(data.get("subjects"))

    db.session.add(new_user)
    db.session.commit()

    log_admin_action(
        action="create_user",
        target_type="user",
        target_id=new_user.id,
        details=f"Created user {new_user.email} with role {new_user.role}",
    )

    return jsonify(new_user.to_dict()), 201


@admin_bp.route("/users/<int:user_id>", methods=["PUT"])
@token_required
@role_required("admin")
def update_user(user_id):
    data = request.get_json() or {}
    user = User.query.get_or_404(user_id)

    # Prevent changing own role/status to avoid accidental lockout
    current_admin = get_current_user()
    if (
        user.id == current_admin.id
        and data.get("role")
        and data.get("role") != current_admin.role
    ):
        return jsonify({"error": "Cannot change your own role"}), 400

    if "email" in data and data.get("email") != user.email:
        if User.query.filter_by(email=data.get("email")).first():
            return jsonify({"error": "Email already in use"}), 409
        user.email = data.get("email")

    if "username" in data:
        user.username = data.get("username")

    if "role" in data and data.get("role") in ["admin", "teacher", "student"]:
        user.role = data.get("role")

    if "status" in data and data.get("status") in ["active", "inactive", "suspended"]:
        user.status = data.get("status")

    if "password" in data and data.get("password"):
        user.set_password(data.get("password"))

    # Student-specific updates
    if user.role == "student":
        if "grade" in data:
            user.grade = data.get("grade")
        if "stream" in data:
            user.stream = data.get("stream")
        if "subjects" in data:
            user.subjects = json.dumps(data.get("subjects"))

    db.session.commit()

    log_admin_action(
        action="update_user",
        target_type="user",
        target_id=user.id,
        details=f"Updated user {user.email}",
    )

    return jsonify(user.to_dict())


@admin_bp.route("/users/<int:user_id>/reset_password", methods=["POST"])
@token_required
@role_required("admin")
def reset_user_password(user_id):
    user = User.query.get_or_404(user_id)
    # Generate temporary password (admin should share via secure channel)
    temp_pw = secrets.token_urlsafe(8)
    user.set_password(temp_pw)
    db.session.commit()

    log_admin_action(
        action="reset_password",
        target_type="user",
        target_id=user.id,
        details=f"Reset password for {user.email}",
    )

    return jsonify({"message": "Password reset", "temp_password": temp_pw})


@admin_bp.route("/users/<int:user_id>/revoke_sessions", methods=["POST"])
@token_required
@role_required("admin")
def revoke_user_sessions(user_id):
    user = User.query.get_or_404(user_id)
    # Set revocation timestamp to now (tokens issued before this are invalid)
    now = datetime.now(timezone.utc)
    user.token_revoked_at = now
    # Mark all active sessions for this user as ended
    try:
        sessions = UserSession.query.filter_by(user_id=user.id, active=True).all()
        for s in sessions:
            s.active = False
            s.ended_at = now
        db.session.commit()
    except Exception:
        db.session.rollback()

    log_admin_action(
        action="revoke_sessions",
        target_type="user",
        target_id=user.id,
        details=f"Revoked active sessions for {user.email}",
    )

    return jsonify({"message": "User sessions revoked"})


@admin_bp.route("/users/<int:user_id>/sessions", methods=["GET"])
@token_required
@role_required("admin")
def list_user_sessions(user_id):
    user = User.query.get_or_404(user_id)
    sessions = (
        UserSession.query.filter_by(user_id=user.id)
        .order_by(UserSession.issued_at.desc())
        .all()
    )
    return jsonify([s.to_dict() for s in sessions])


@admin_bp.route("/users/<int:user_id>/sessions/<int:session_id>/end", methods=["POST"])
@token_required
@role_required("admin")
def end_user_session(user_id, session_id):
    user = User.query.get_or_404(user_id)
    session = UserSession.query.filter_by(id=session_id, user_id=user.id).first_or_404()
    try:
        session.active = False
        session.ended_at = datetime.now(timezone.utc)
        db.session.commit()

        log_admin_action(
            action="end_user_session",
            target_type="session",
            target_id=session.id,
            details=f"Ended session {session.id} for user {user.email}",
        )
        return jsonify({"message": "Session ended"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to end session", "details": str(e)}), 500

    # Global Sessions Overview
    @admin_bp.route("/sessions/active", methods=["GET"])
    @token_required
    @role_required("admin")
    def get_active_sessions():
        active_count = UserSession.query.filter_by(active=True).count()
        recent = (
            UserSession.query.order_by(UserSession.last_seen.desc()).limit(50).all()
        )
        return jsonify(
            {
                "active_count": active_count,
                "recent_sessions": [s.to_dict() for s in recent],
            }
        )

    # Prune old sessions
    @admin_bp.route("/sessions/prune", methods=["POST"])
    @token_required
    @role_required("admin")
    def prune_sessions():
        data = request.get_json() or {}
        days = int(data.get("older_than_days", 30))
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        try:
            old = UserSession.query.filter(
                UserSession.last_seen < cutoff, UserSession.active.is_(True)
            ).all()
            for s in old:
                s.active = False
                s.ended_at = datetime.now(timezone.utc)
            db.session.commit()
            log_admin_action(
                action="prune_sessions",
                target_type="session",
                target_id=None,
                details=f"Pruned {len(old)} sessions older than {days} days",
            )
            return jsonify(
                {"message": f"Pruned {len(old)} sessions older than {days} days"}
            )
        except Exception as e:
            db.session.rollback()
            return (
                jsonify({"error": "Failed to prune sessions", "details": str(e)}),
                500,
            )


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@token_required
@role_required("admin")
def delete_user(user_id):
    """Delete a user from the system permanently."""
    user = User.query.get_or_404(user_id)

    # Prevent admin from deleting themselves
    current_admin = get_current_user()
    if user.id == current_admin.id:
        return jsonify({"error": "Cannot delete your own account"}), 400

    username = user.username
    db.session.delete(user)
    db.session.commit()

    log_admin_action(
        action="delete_user",
        target_type="user",
        target_id=user_id,
        details=f"Deleted user: {username}",
    )

    return jsonify({"message": f"User {username} has been permanently deleted"})


@admin_bp.route("/users/<int:user_id>/status", methods=["PUT"])
@token_required
@role_required("admin")
def update_user_status(user_id):
    data = request.get_json()
    new_status = data.get("status")
    if new_status not in ["active", "inactive", "suspended"]:
        return jsonify({"error": "Invalid status"}), 400

    user = User.query.get_or_404(user_id)
    old_status = user.status
    user.status = new_status
    db.session.commit()

    log_admin_action(
        action="update_user_status",
        target_type="user",
        target_id=user_id,
        details=f"Changed status from {old_status} to {new_status}",
    )

    return jsonify({"message": f"User status updated to {new_status}"})


# Content Approval
@admin_bp.route("/lessons/pending", methods=["GET"])
@token_required
@role_required("admin")
def get_pending_lessons():
    lessons = Lesson.query.filter_by(status="pending").all()
    return jsonify([lesson.to_dict() for lesson in lessons])


@admin_bp.route("/lessons/<int:lesson_id>/approve", methods=["POST"])
@token_required
@role_required("admin")
def approve_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    lesson.status = "approved"
    db.session.commit()

    log_admin_action(
        action="approve_lesson",
        target_type="lesson",
        target_id=lesson_id,
        details=f"Approved lesson: {lesson.title}",
    )

    return jsonify({"message": "Lesson approved"})


@admin_bp.route("/lessons/<int:lesson_id>/reject", methods=["POST"])
@token_required
@role_required("admin")
def reject_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    lesson.status = "rejected"
    db.session.commit()

    log_admin_action(
        action="reject_lesson",
        target_type="lesson",
        target_id=lesson_id,
        details=f"Rejected lesson: {lesson.title}",
    )

    return jsonify({"message": "Lesson rejected"})


@admin_bp.route("/quizzes/pending", methods=["GET"])
@token_required
@role_required("admin")
def get_pending_quizzes():
    quizzes = Quiz.query.filter_by(status="pending").all()
    return jsonify([quiz.to_dict() for quiz in quizzes])


@admin_bp.route("/quizzes/<int:quiz_id>/approve", methods=["POST"])
@token_required
@role_required("admin")
def approve_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    quiz.status = "approved"
    db.session.commit()

    log_admin_action(
        action="approve_quiz",
        target_type="quiz",
        target_id=quiz_id,
        details=f"Approved quiz: {quiz.title}",
    )

    return jsonify({"message": "Quiz approved"})


@admin_bp.route("/quizzes/<int:quiz_id>/reject", methods=["POST"])
@token_required
@role_required("admin")
def reject_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    quiz.status = "rejected"
    db.session.commit()

    log_admin_action(
        action="reject_quiz",
        target_type="quiz",
        target_id=quiz_id,
        details=f"Rejected quiz: {quiz.title}",
    )

    return jsonify({"message": "Quiz rejected"})


# Curriculum Management
@admin_bp.route("/curriculum", methods=["POST"])
@token_required
@role_required("admin")
def upload_curriculum():
    """Upload a curriculum JSON payload. Creates a new version for the given name+academic_year."""
    data = request.get_json() or {}
    required = ["name", "academic_year", "data"]
    missing = [r for r in required if not data.get(r)]
    if missing:
        return jsonify({"error": "Missing required fields", "fields": missing}), 400

    name = data["name"]
    year = data["academic_year"]
    payload = data["data"]

    # Basic server-side validation: payload must be a non-empty dict
    if not isinstance(payload, dict) or not payload:
        return (
            jsonify({"error": "Curriculum payload must be a non-empty JSON object"}),
            400,
        )

    # JSON Schema validation
    valid, errors = validate_curriculum(payload)
    if not valid:
        return (
            jsonify({"error": "Curriculum validation failed", "details": errors}),
            400,
        )

    # Determine next version
    latest = (
        Curriculum.query.filter_by(name=name, academic_year=year)
        .order_by(Curriculum.version.desc())
        .first()
    )
    next_version = 1 if not latest else latest.version + 1

    cur = Curriculum(
        name=name,
        academic_year=year,
        version=next_version,
        data=json.dumps(payload),
        enabled=data.get("enabled", True),
        uploaded_by=get_current_user().id if get_current_user() else None,
    )
    db.session.add(cur)
    db.session.commit()

    log_admin_action(
        action="upload_curriculum",
        target_type="curriculum",
        target_id=cur.id,
        details=f"Uploaded curriculum {name} ({year}) v{cur.version}",
    )

    return jsonify(cur.to_dict()), 201


@admin_bp.route("/curriculum", methods=["GET"])
@token_required
@role_required("admin")
def list_curriculum():
    items = Curriculum.query.order_by(Curriculum.uploaded_at.desc()).all()
    return jsonify([c.to_dict() for c in items])


@admin_bp.route("/curriculum/<int:cur_id>", methods=["GET"])
@token_required
@role_required("admin")
def get_curriculum(cur_id):
    cur = Curriculum.query.get_or_404(cur_id)
    return jsonify(cur.to_dict())


@admin_bp.route("/curriculum/<int:cur_id>", methods=["PUT"])
@token_required
@role_required("admin")
def update_curriculum(cur_id):
    data = request.get_json() or {}
    cur = Curriculum.query.get_or_404(cur_id)

    # Allow toggling enabled flag or uploading a new version
    if "enabled" in data:
        cur.enabled = bool(data.get("enabled"))
        db.session.commit()
        log_admin_action(
            action="toggle_curriculum",
            target_type="curriculum",
            target_id=cur.id,
            details=f"Set enabled={cur.enabled}",
        )
        return jsonify(cur.to_dict())

    if "data" in data:
        # Create a new version entry
        new_payload = data.get("data")
        # Validate new payload
        valid, errors = validate_curriculum(new_payload)
        if not valid:
            return (
                jsonify({"error": "Curriculum validation failed", "details": errors}),
                400,
            )

        new_version = Curriculum(
            name=cur.name,
            academic_year=cur.academic_year,
            version=cur.version + 1,
            data=json.dumps(new_payload),
            enabled=data.get("enabled", True),
            uploaded_by=get_current_user().id if get_current_user() else None,
        )
        db.session.add(new_version)
        db.session.commit()
        log_admin_action(
            action="upload_curriculum_version",
            target_type="curriculum",
            target_id=new_version.id,
            details=f"Uploaded v{new_version.version} for {new_version.name} ({new_version.academic_year})",
        )
        return jsonify(new_version.to_dict()), 201

    return jsonify({"error": "No valid update fields provided"}), 400


@admin_bp.route("/curriculum/academic_year/<string:year>/toggle", methods=["POST"])
@token_required
@role_required("admin")
def toggle_curriculum_by_year(year):
    """Enable or disable all curriculum entries for an academic year.
    Expects JSON: { "enabled": true|false }
    """
    data = request.get_json() or {}
    if "enabled" not in data:
        return jsonify({"error": "Missing enabled field (true/false)"}), 400

    enabled = bool(data.get("enabled"))
    try:
        items = Curriculum.query.filter_by(academic_year=year).all()
        for it in items:
            it.enabled = enabled
        db.session.commit()

        log_admin_action(
            action="toggle_curriculum_year",
            target_type="curriculum",
            target_id=None,
            details=f"Set enabled={enabled} for academic_year={year}",
        )
        return jsonify(
            {
                "message": f"Set enabled={enabled} for {len(items)} curriculum items in {year}"
            }
        )
    except Exception as e:
        db.session.rollback()
        return (
            jsonify({"error": "Failed to update curriculum items", "details": str(e)}),
            500,
        )


# Admin Logs
@admin_bp.route("/logs", methods=["GET"])
@token_required
@role_required("admin")
def get_logs():
    logs = AdminLog.query.order_by(AdminLog.timestamp.desc()).limit(100).all()
    return jsonify([log.to_dict() for log in logs])


# Backup & Restore endpoints
@admin_bp.route("/backup/db", methods=["GET"])
@token_required
@role_required("admin")
def download_db():
    # Send the sqlite DB file if present (local dev only)
    try:
        db_path = os.path.join(current_app.root_path, "instance", "edu_tech.db")
        if not os.path.exists(db_path):
            return jsonify({"error": "Database file not found"}), 404
        return send_file(
            db_path, as_attachment=True, download_name="edu_tech_backup.sqlite"
        )
    except Exception as e:
        return jsonify({"error": "Failed to prepare DB backup", "details": str(e)}), 500


@admin_bp.route("/backup/logs", methods=["GET"])
@token_required
@role_required("admin")
def export_logs():
    try:
        logs = AdminLog.query.order_by(AdminLog.timestamp.desc()).all()
        data = [entry.to_dict() for entry in logs]
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": "Failed to export logs", "details": str(e)}), 500


@admin_bp.route("/backup/logs/csv", methods=["GET"])
@token_required
@role_required("admin")
def export_logs_csv():
    try:
        logs = AdminLog.query.order_by(AdminLog.timestamp.desc()).all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "id",
                "admin_id",
                "action",
                "target_type",
                "target_id",
                "details",
                "timestamp",
            ]
        )
        for entry in logs:
            writer.writerow(
                [
                    entry.id,
                    entry.admin_id,
                    entry.action,
                    entry.target_type or "",
                    entry.target_id or "",
                    (entry.details or "").replace("\n", " "),
                    entry.timestamp.isoformat(),
                ]
            )
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode("utf-8")),
            mimetype="text/csv",
            as_attachment=True,
            download_name="admin_logs.csv",
        )
    except Exception as e:
        return jsonify({"error": "Failed to export logs CSV", "details": str(e)}), 500


@admin_bp.route("/backup/curriculum/import", methods=["POST"])
@token_required
@role_required("admin")
def import_curriculum():
    data = request.get_json() or {}
    required = ["name", "academic_year", "data"]
    missing = [r for r in required if not data.get(r)]
    if missing:
        return jsonify({"error": "Missing required fields", "fields": missing}), 400

    payload = data["data"]
    valid, errors = validate_curriculum(payload)
    if not valid:
        return (
            jsonify({"error": "Curriculum validation failed", "details": errors}),
            400,
        )

    try:
        cur = Curriculum(
            name=data["name"],
            academic_year=data["academic_year"],
            version=data.get("version", 1),
            data=json.dumps(payload),
            enabled=data.get("enabled", True),
            uploaded_by=get_current_user().id if get_current_user() else None,
        )
        db.session.add(cur)
        db.session.commit()
        log_admin_action(
            action="import_curriculum",
            target_type="curriculum",
            target_id=cur.id,
            details=f"Imported curriculum {cur.name} ({cur.academic_year}) v{cur.version}",
        )
        return jsonify(cur.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to import curriculum", "details": str(e)}), 500


# Analytics
@admin_bp.route("/analytics/summary", methods=["GET"])
@token_required
@role_required("admin")
def analytics_summary():
    try:
        total_users = User.query.count()
        one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        weekly_active = User.query.filter(User.last_activity >= one_week_ago).count()
        lesson_completions = LessonProgress.query.filter_by(completed=True).count()
        return jsonify(
            {
                "total_users": total_users,
                "weekly_active_users": weekly_active,
                "lesson_completions": lesson_completions,
            }
        )
    except Exception as e:
        return (
            jsonify({"error": "Failed to retrieve analytics", "details": str(e)}),
            500,
        )


# Timeseries analytics endpoints
@admin_bp.route("/analytics/daily_active", methods=["GET"])
@token_required
@role_required("admin")
def analytics_daily_active():
    """Return daily active user counts for the past N days (default 30)."""
    try:
        days = int(request.args.get("days", 30))
        if days < 1 or days > 365:
            days = 30

        results = []
        today = datetime.now(timezone.utc).date()
        for i in range(days - 1, -1, -1):
            day = today - timedelta(days=i)
            start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
            end = start + timedelta(days=1)
            count = (
                User.query.filter(User.last_activity >= start, User.last_activity < end)
                .distinct(User.id)
                .count()
            )
            results.append({"date": day.isoformat(), "value": count})

        return jsonify({"days": days, "series": results})
    except Exception as e:
        return (
            jsonify(
                {"error": "Failed to compute daily active users", "details": str(e)}
            ),
            500,
        )


@admin_bp.route("/analytics/daily_completions", methods=["GET"])
@token_required
@role_required("admin")
def analytics_daily_completions():
    """Return daily lesson completion counts (based on LessonProgress.last_accessed) for the past N days."""
    try:
        days = int(request.args.get("days", 30))
        if days < 1 or days > 365:
            days = 30

        results = []
        today = datetime.now(timezone.utc).date()
        for i in range(days - 1, -1, -1):
            day = today - timedelta(days=i)
            start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
            end = start + timedelta(days=1)
            count = LessonProgress.query.filter(
                LessonProgress.completed.is_(True),
                LessonProgress.last_accessed >= start,
                LessonProgress.last_accessed < end,
            ).count()
            results.append({"date": day.isoformat(), "value": count})

        return jsonify({"days": days, "series": results})
    except Exception as e:
        return (
            jsonify(
                {"error": "Failed to compute daily completions", "details": str(e)}
            ),
            500,
        )
