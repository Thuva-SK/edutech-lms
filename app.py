from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from models import db, User
from dotenv import load_dotenv
from config import get_config
import os
from utils.logging_setup import setup_logging
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Allow cross-origin requests (needed for frontend to talk to backend)
# I enabled credentials so we can send cookies if needed
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

# Security headers (Talisman helps with HTTPS and other security stuff)
Talisman(app, content_security_policy=None, force_https=False)

# Rate limiter to stop people from spamming the API
redis_url = os.environ.get("REDIS_URL")
if redis_url:
    # Use Redis if available (for production)
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["1000 per hour", "100 per minute"],
        storage_uri=redis_url,
    )
else:
    # Use memory if Redis is not there (for local testing)
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["1000 per hour", "100 per minute"],
        storage_uri="memory://",
    )
limiter.init_app(app)

# Load configuration
config_class = get_config()
app.config.from_object(config_class)

# Setup logging to see what's happening
setup_logging(app)


# Global error handler
# If something goes wrong, return a JSON error instead of crashing
@app.errorhandler(Exception)
def handle_exception(e):
    from werkzeug.exceptions import HTTPException

    if isinstance(e, HTTPException):
        return jsonify({"error": e.description}), e.code
    return jsonify({"error": "Internal Server Error"}), 500


# Folder for uploaded files
UPLOAD_FOLDER = app.config.get("UPLOAD_FOLDER", "uploads")

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Initialize the database
db.init_app(app)

# Initialize migrations (for database changes)
migrate = Migrate(app, db)

# Register Blueprints (these are like mini-apps for different features)
from auth import auth_bp  # noqa: E402
from lessons import lessons_bp  # noqa: E402
from quizzes import quizzes_bp  # noqa: E402
from teacher import teacher_bp  # noqa: E402
from student import students_bp  # noqa: E402
from progress import progress_bp  # noqa: E402
from ai_routes import ai_bp  # noqa: E402
from admin import admin_bp  # noqa: E402
from contact import contact_bp  # noqa: E402

# Registering the blueprints with the app
app.register_blueprint(auth_bp, url_prefix="/api")  # Auth routes start with /api
app.register_blueprint(lessons_bp)
app.register_blueprint(quizzes_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(students_bp)
app.register_blueprint(progress_bp)
app.register_blueprint(ai_bp, url_prefix="/api")
app.register_blueprint(admin_bp)
app.register_blueprint(contact_bp)

# Serve static files and pages


@app.route("/pages/<path:filename>")
@limiter.exempt
def serve_pages(filename):
    return send_from_directory("pages", filename)


@app.route("/css/<path:filename>")
@limiter.exempt
def serve_css(filename):
    return send_from_directory("css", filename)


@app.route("/public/<path:filename>")
@limiter.exempt
def serve_public(filename):
    return send_from_directory("public", filename)


@app.route("/uploads/<path:filename>")
@limiter.exempt
def serve_uploads(filename):
    return send_from_directory("uploads", filename)


@app.route("/")
@limiter.exempt
def index():
    return send_from_directory("pages", "landing_page.html")


@app.route("/user_registration.html")
@limiter.exempt
def serve_user_registration():
    return send_from_directory("pages", "user_registration.html")


@app.route("/email_verification_pending.html")
@limiter.exempt
def serve_email_verification_pending():
    return send_from_directory("pages", "email_verification_pending.html")


@app.route("/email_verified_success.html")
@limiter.exempt
def serve_email_verified_success():
    return send_from_directory("pages", "email_verified_success.html")


@app.route("/user_login.html")
@limiter.exempt
def serve_user_login():
    return send_from_directory("pages", "user_login.html")


@app.route("/landing_page.html")
@limiter.exempt
def serve_landing_page():
    return send_from_directory("pages", "landing_page.html")


@app.route("/student_dashboard.html")
@limiter.exempt
def serve_student_dashboard():
    return send_from_directory("pages", "student_dashboard.html")


@app.route("/student_lessons.html")
@limiter.exempt
def serve_student_lessons():
    return send_from_directory("pages", "student_lessons.html")


@app.route("/student_quizzes.html")
@limiter.exempt
def serve_student_quizzes():
    return send_from_directory("pages", "student_quizzes.html")


@app.route("/quiz_room.html")
@limiter.exempt
def serve_quiz_room():
    return send_from_directory("pages", "quiz_room.html")


@app.route("/student_ai_tutor.html")
@limiter.exempt
def serve_student_ai_tutor():
    return send_from_directory("pages", "student_ai_tutor.html")


@app.route("/student_profile.html")
@limiter.exempt
def serve_student_profile():
    return send_from_directory("pages", "student_profile.html")


@app.route("/teacher_dashboard.html")
@limiter.exempt
def serve_teacher_dashboard():
    return send_from_directory("pages", "teacher_dashboard.html")


@app.route("/teacher_lessons.html")
@limiter.exempt
def serve_teacher_lessons():
    return send_from_directory("pages", "teacher_lessons.html")


@app.route("/teacher_quizzes.html")
@limiter.exempt
def serve_teacher_quizzes():
    return send_from_directory("pages", "teacher_quizzes.html")


@app.route("/admin_dashboard.html")
@limiter.exempt
def serve_admin_dashboard():
    return send_from_directory("pages", "admin_control_panel.html")


@app.route("/admin_control_panel.html")
@limiter.exempt
def serve_admin_control_panel():
    return send_from_directory("pages", "admin_control_panel.html")


@app.route("/terms.html")
@limiter.exempt
def serve_terms():
    return send_from_directory("pages", "terms.html")


@app.route("/lesson_page.html")
@limiter.exempt
def serve_lesson_page():
    return send_from_directory("pages", "lesson_page.html")


@app.route("/lessons.html")
@limiter.exempt
def serve_lessons():
    return send_from_directory("pages", "lessons.html")


@app.route("/teacher_profile.html")
@limiter.exempt
def serve_teacher_profile():
    return send_from_directory("pages", "teacher_profile.html")


@app.route("/contact.html")
@limiter.exempt
def serve_contact():
    return send_from_directory("pages", "contact.html")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

        # Create default admin user
        admin_email = "edutechlmsofficial@gmail.com"
        admin_password = "edutechlms123"

        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                username="Admin",
                email=admin_email,
                role="admin",
                status="active",
                is_confirmed=True,
            )
            admin.set_password(admin_password)
            db.session.add(admin)
            db.session.commit()
            print(f"Default admin created: {admin_email}")
    app.run(debug=app.config["DEBUG"])
    # Trigger reload for DB updates details.
