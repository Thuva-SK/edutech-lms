# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file defines the database tables (Models) for the app.

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone
import json

db = SQLAlchemy()


# User Table - Stores all student and teacher info
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="student")  # student, teacher, admin
    status = db.Column(db.String(20), default="active")  # active, inactive, suspended
    is_confirmed = db.Column(db.Boolean, default=False)  # To check if email is verified
    registered_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_activity = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    grade = db.Column(db.String(20))  # Grade level for students
    stream = db.Column(db.String(50))  # Stream for A/L students (e.g., Science, Arts)
    subjects = db.Column(db.Text)  # List of subjects stored as text (JSON)

    # Verification Token Fields
    verification_token = db.Column(db.String(100), unique=True, nullable=True)
    token_expiry = db.Column(db.DateTime, nullable=True)
    # Token revocation timestamp: tokens issued before this datetime are invalid
    token_revoked_at = db.Column(db.DateTime, nullable=True)

    # Function to hash the password before saving (security!)
    def set_password(self, password):
        self.password = generate_password_hash(password)

    # Function to check if the password is correct
    def check_password(self, password):
        return check_password_hash(self.password, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "name": self.username,  # Frontend expects 'name'
            "email": self.email,
            "role": self.role,
            "status": self.status,
            "grade": self.grade,
            "is_confirmed": self.is_confirmed,
            "registered_date": (
                self.registered_date.isoformat() if self.registered_date else None
            ),
            "last_activity": (
                self.last_activity.isoformat() if self.last_activity else None
            ),
            "token_revoked_at": (
                self.token_revoked_at.isoformat()
                if getattr(self, "token_revoked_at", None)
                else None
            ),
        }


class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending, approved, rejected
    created_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    uploaded_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # New fields for file attachments and media
    pdf_file = db.Column(db.String(500))  # Path to uploaded PDF file
    video_file = db.Column(db.String(500))  # Path to uploaded video file
    youtube_link = db.Column(db.String(500))  # YouTube video URL
    attachment_type = db.Column(db.String(20))  # 'pdf', 'video', 'youtube', 'text'

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "subject": self.subject,
            "grade": self.grade,
            "content": self.content,
            "teacher_id": self.teacher_id,
            "status": self.status,
            "created_date": (
                self.created_date.isoformat() if self.created_date else None
            ),
            "uploaded_date": (
                self.uploaded_date.isoformat() if self.uploaded_date else None
            ),
            "pdf_file": self.pdf_file,
            "video_file": self.video_file,
            "youtube_link": self.youtube_link,
            "attachment_type": self.attachment_type,
        }


class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    questions = db.Column(db.Text, nullable=False)  # JSON string of questions
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending, approved, rejected
    created_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    uploaded_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # New fields for quiz attachments
    instructions = db.Column(db.Text)  # Additional instructions for the quiz
    time_limit = db.Column(db.Integer)  # Time limit in minutes (optional)
    retake_limit = db.Column(
        db.Integer, default=3
    )  # Maximum number of attempts allowed

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "subject": self.subject,
            "grade": self.grade,
            "questions": json.loads(self.questions) if self.questions else [],
            "teacher_id": self.teacher_id,
            "status": self.status,
            "created_date": (
                self.created_date.isoformat() if self.created_date else None
            ),
            "uploaded_date": (
                self.uploaded_date.isoformat() if self.uploaded_date else None
            ),
            "instructions": self.instructions,
            "time_limit": self.time_limit,
            "retake_limit": self.retake_limit,
        }


class LessonProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lesson.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    progress_percentage = db.Column(db.Float, default=0.0)  # 0.0 to 100.0
    completed = db.Column(db.Boolean, default=False)
    last_accessed = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    time_spent = db.Column(db.Integer, default=0)  # Time spent in minutes

    def to_dict(self):
        return {
            "id": self.id,
            "lesson_id": self.lesson_id,
            "user_id": self.user_id,
            "progress_percentage": self.progress_percentage,
            "completed": self.completed,
            "last_accessed": (
                self.last_accessed.isoformat() if self.last_accessed else None
            ),
            "time_spent": self.time_spent,
        }


class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quiz.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    answers = db.Column(db.Text, nullable=False)  # Stored as JSON string
    submitted_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    score = db.Column(db.Float, default=0.0)
    total_questions = db.Column(db.Integer, default=0)
    time_taken = db.Column(db.Integer, default=0)  # Time taken in minutes
    completed = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "quiz_id": self.quiz_id,
            "student_id": self.student_id,
            "answers": json.loads(self.answers) if self.answers else [],
            "submitted_date": (
                self.submitted_date.isoformat() if self.submitted_date else None
            ),
            "score": self.score,
            "total_questions": self.total_questions,
            "time_taken": self.time_taken,
            "completed": self.completed,
        }


class AdminLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    target_type = db.Column(db.String(50))
    target_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "admin_id": self.admin_id,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
        }


class UserSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    jti = db.Column(db.String(128), unique=True, nullable=False)
    issued_at = db.Column(db.DateTime, nullable=False)
    last_seen = db.Column(db.DateTime, nullable=True)
    ip = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    ended_at = db.Column(db.DateTime, nullable=True)
    active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "jti": self.jti,
            "issued_at": self.issued_at.isoformat() if self.issued_at else None,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "ip": self.ip,
            "user_agent": self.user_agent,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "active": self.active,
        }


class Curriculum(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)  # e.g., "National Curriculum"
    academic_year = db.Column(db.String(50), nullable=False)
    version = db.Column(db.Integer, default=1)
    data = db.Column(db.Text, nullable=False)  # JSON string
    enabled = db.Column(db.Boolean, default=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "academic_year": self.academic_year,
            "version": self.version,
            "data": json.loads(self.data) if self.data else {},
            "enabled": self.enabled,
            "uploaded_by": self.uploaded_by,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
        }
