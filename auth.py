# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file handles user login, registration, and security stuff like tokens.

import logging
from flask import Blueprint, request, jsonify, g, current_app, redirect
from models import db, User, UserSession
import uuid
from functools import wraps
import jwt
from datetime import datetime, timedelta, timezone
from typing import Callable, Any, Tuple, Union
import os
import requests
import secrets
import json
from config import get_config
from utils.validation import role_required

# Create a blueprint for authentication routes
auth_bp = Blueprint("auth_bp", __name__)

config = get_config()
# Get the secret key for signing tokens (important for security!)
JWT_SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY", getattr(config, "SECRET_KEY", "default-secret-key-change-this")
)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


# This is a decorator to check if the user is logged in
# It looks for a token in the request headers
def token_required(f: Callable) -> Callable:
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Allow OPTIONS requests (needed for cross-origin checks)
        if request.method == "OPTIONS":
            return f(*args, **kwargs)

        logger.debug(f"JWT_SECRET_KEY used: {JWT_SECRET_KEY}")
        logger.debug(f"Request path: {request.path}, method: {request.method}")
        token = request.headers.get("Authorization")

        # Check if token is there
        if not token:
            logger.debug("Token is missing in request headers")
            return jsonify({"error": "Token is missing"}), 401

        try:
            # Remove 'Bearer ' from the token string if it's there
            if token.startswith("Bearer "):
                token = token[7:]

            # Decode the token to get user info
            data = jwt.decode(token, JWT_SECRET_KEY, algorithms=["HS256"])
            logger.debug(f"Token decoded successfully, user_id: {data.get('user_id')}")
            current_user = db.session.get(User, data["user_id"])

            if not current_user:
                logger.debug("Current user not found for token user_id")
                return jsonify({"error": "User not found"}), 401

            logger.debug(f"User found: id={current_user.id}, role={current_user.role}")
            logger.debug(f"User email: {current_user.email}, confirmed: {current_user.is_confirmed}")
            logger.debug(f"User status: {current_user.status}")

            # Make sure email is confirmed and account is active
            if not current_user.is_confirmed:
                logger.debug("User email not confirmed")
                return jsonify({"error": "Email not confirmed"}), 401

            if getattr(current_user, "status", "active") != "active":
                logger.debug(f"User account not active: status={current_user.status}")
                return jsonify({"error": "User account is not active"}), 403

            # Check token issuance time against any revocation timestamp
            iat = data.get("iat")
            if iat:
                try:
                    token_issue = datetime.fromtimestamp(int(iat), timezone.utc)
                    revoked_at = getattr(current_user, "token_revoked_at", None)
                    if revoked_at and revoked_at.tzinfo is None:
                        revoked_at = revoked_at.replace(tzinfo=timezone.utc)
                    # Only reject tokens that were issued strictly before the revocation time.
                    # Use strict inequality to avoid rejecting tokens issued at the exact same
                    # timestamp as the revocation (race conditions during immediate re-login).
                    if revoked_at and token_issue < revoked_at:
                        logger.debug(
                            f"Token issued at {token_issue} was revoked at {revoked_at}"
                        )
                        return jsonify({"error": "Token has been revoked"}), 401
                except Exception:
                    # If iat can't be parsed, reject token for safety
                    logger.debug("Failed to parse token iat; rejecting token")
                    return jsonify({"error": "Invalid token"}), 401

            # Save current user so we can use it in the route
            g.current_user = current_user
            logger.debug(f"Set g.current_user to user with role: {current_user.role}")

            # If token contains a jti, update session last_seen
            jti = data.get("jti")
            if jti:
                try:
                    session = UserSession.query.filter_by(
                        jti=jti, user_id=current_user.id, active=True
                    ).first()
                    if session:
                        session.last_seen = datetime.now(timezone.utc)
                        db.session.commit()
                        g.current_session = session
                except Exception:
                    db.session.rollback()

        except jwt.ExpiredSignatureError:
            logger.debug("Token has expired")
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError as e:
            logger.debug(f"Invalid token: {e}")
            return jsonify({"error": "Invalid token"}), 401

        return f(*args, **kwargs)

    return decorated_function


@auth_bp.route("/users", methods=["GET"])
@token_required
def get_users():
    try:
        # Pagination parameters with defaults
        page = request.args.get("page", default=1, type=int)
        limit = request.args.get("limit", default=10, type=int)
        role_filter = request.args.get("role", default=None, type=str)
        email_filter = request.args.get("email", default=None, type=str)
        query = User.query

        if role_filter:
            query = query.filter(User.role == role_filter)
        if email_filter:
            query = query.filter(User.email.ilike(f"%{email_filter}%"))

        pagination = query.paginate(page=page, per_page=limit, error_out=False)
        users = pagination.items

        users_data = []
        for user in users:
            users_data.append(
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": user.role,
                    "is_confirmed": user.is_confirmed,
                }
            )

        response = {
            "users": users_data,
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        }

        return jsonify(response)
    except Exception as e:
        import logging

        logging.error(f"Error in get_users endpoint: {e}")
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route("/me", methods=["GET"])
@token_required
def get_me():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "grade": user.grade,
            "stream": user.stream,
            "subjects": (
                user.subjects
                if isinstance(user.subjects, list)
                else json.loads(user.subjects) if user.subjects else []
            ),
            "full_name": user.username,  # For now, username is used as full_name or add field later
        }
    )


@auth_bp.route("/profile", methods=["PUT"])
@token_required
def update_profile():
    user = get_current_user()
    data = request.get_json()

    if not data:
        return jsonify({"error": "No data provided"}), 400

    # Update common fields
    if "full_name" in data:
        # Note: If we had a full_name field we'd use it.
        # For now, let's treat the username as the display name if it's changing.
        # Although changing username might break things depending on logic.
        # In student_profile.html, user is editing 'username' in DiceBear but 'full_name' as text.
        # Let's just update username for now as the display name.
        user.username = data.get("full_name", user.username)

    if "username" in data:
        user.username = data.get("username", user.username)

    if "password" in data and data.get("password"):
        user.set_password(data.get("password"))

    # If student specific fields are present and user is student
    if user.role == "student":
        if "grade" in data:
            user.grade = data.get("grade")
        # We could add the complex subject logic here too, but for simplicity:
        if "subjects" in data:
            user.subjects = json.dumps(data.get("subjects"))

    try:
        db.session.commit()
        return jsonify({"message": "Profile updated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# These will be set from current_app.config in the functions


def get_current_user():
    return g.current_user if hasattr(g, "current_user") else None


# Mirror: provide an admin-only endpoint to get active session summary (convenience)
@auth_bp.route("/admin/sessions/active", methods=["GET"])
@token_required
@role_required("admin")
def admin_active_sessions():
    try:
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
    except Exception as e:
        return jsonify({"error": "Failed to get sessions", "details": str(e)}), 500


def validate_required_fields(data, required_fields):
    if not data:
        return jsonify({"error": "No data provided"}), 400
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400
    return None


def db_operation_with_error_handling(
    operation_func: Callable[[], Any], success_message: Union[str, None] = None
) -> Union[Tuple[Any, int], Any]:
    try:
        result = operation_func()
        db.session.commit()
        if success_message:
            return jsonify({"message": success_message}), 201
        return result
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500


def generate_verification_token() -> Tuple[str, datetime]:
    """Generates a secure random token and expiry time."""
    token = secrets.token_urlsafe(32)
    # Token valid for 24 hours
    expiry = datetime.now(timezone.utc) + timedelta(hours=24)
    return token, expiry


def send_confirmation_email(user: User, token: str):
    try:
        FRONTEND_BASE_URL = current_app.config.get(
            "FRONTEND_BASE_URL", "http://localhost:5000"
        )
        confirm_url = f"{FRONTEND_BASE_URL}/api/confirm_email?token={token}"

        service_id = current_app.config.get("EMAILJS_SERVICE_ID")
        template_id = current_app.config.get("EMAILJS_TEMPLATE_ID")
        user_id = current_app.config.get("EMAILJS_USER_ID")
        private_key = current_app.config.get("EMAILJS_PRIVATE_KEY")

        if not all([service_id, template_id, user_id, private_key]):
            logger.error("EmailJS credentials not configured")
            return

        payload = {
            "service_id": service_id,
            "template_id": template_id,
            "user_id": user_id,
            "accessToken": private_key,
            "template_params": {
                "to_name": user.username,
                "to_email": user.email,
                "email": user.email,
                "recipient": user.email,
                "reply_to": user.email,
                "link": confirm_url,
                "url": confirm_url,
                "verification_link": confirm_url,
                "message": (
                    f"Please confirm your email by clicking the link below:\n"
                    f"{confirm_url}\n\n"
                    f"This link will expire in 24 hours."
                ),
                "confirm_url": confirm_url,
            },
        }

        response = requests.post(
            "https://api.emailjs.com/api/v1.0/email/send", json=payload
        )

        if response.status_code == 200:
            logger.debug(f"Sent confirmation email to {user.email}")
        else:
            logger.error(f"Failed to send email via EmailJS: {response.text}")

    except Exception as e:
        logger.error(f"Failed to send confirmation email to {user.email}: {e}")
        raise


@auth_bp.route("/login", methods=["POST"])
def login_auth():
    try:
        data = request.json
        validation_error = validate_required_fields(data, ["email", "password"])
        if validation_error:
            return validation_error

        user = User.query.filter_by(email=data["email"]).first()
        if not user:
            return jsonify({"error": "Email does not exist"}), 401

        # Check email confirmed
        if not user.is_confirmed:
            return (
                jsonify(
                    {
                        "error": (
                            "Email not confirmed. Please verify your email before logging in."
                        )
                    }
                ),
                401,
            )

        if not user.check_password(data["password"]):
            return jsonify({"error": "Incorrect password"}), 401

        # Generate a unique session id (jti) and include in token
        jti = str(uuid.uuid4())
        now_ts = int(datetime.now(timezone.utc).timestamp())
        token = jwt.encode(
            {
                "user_id": user.id,
                "exp": datetime.now(timezone.utc) + timedelta(hours=24),
                "iat": now_ts,
                "jti": jti,
            },
            JWT_SECRET_KEY,
            algorithm="HS256",
        )

        # Create a persistent UserSession entry before returning the token
        try:
            session = UserSession(
                user_id=user.id,
                jti=jti,
                issued_at=datetime.fromtimestamp(now_ts, timezone.utc),
                last_seen=datetime.fromtimestamp(now_ts, timezone.utc),
                ip=request.remote_addr,
                user_agent=request.headers.get("User-Agent"),
            )
            db.session.add(session)
            db.session.commit()
        except Exception:
            db.session.rollback()

        redirect_url = None
        if user.role == "admin":
            redirect_url = "admin_control_panel.html"
        elif user.role == "teacher":
            redirect_url = "teacher_dashboard.html"
        elif user.role == "student":
            redirect_url = "student_dashboard.html"

        return jsonify(
            {
                "message": "Login successful",
                "token": token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "role": user.role,
                    "grade": user.grade,
                    "email": user.email,
                },
                "redirect": redirect_url,
            }
        )
    except Exception as e:
        logger.error(f"Error in login_auth: {e}")
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route("/register", methods=["POST"])
def register_auth():
    try:
        data = request.json
        logger.debug(f"Register data: {data}")
        phase = data.get("phase", 1)

        if phase == 1:
            validation_error = validate_required_fields(
                data, ["username", "email", "password", "confirm_password"]
            )
            if validation_error:
                return validation_error
            if data["password"] != data["confirm_password"]:
                return jsonify({"error": "Passwords do not match"}), 400

            # Check for existing email
            if User.query.filter_by(email=data["email"]).first():
                return (
                    jsonify(
                        {
                            "error": "User with this email already exists",
                            "field": "email",
                        }
                    ),
                    409,
                )

            # Check for existing username
            if User.query.filter_by(username=data["username"]).first():
                return (
                    jsonify(
                        {"error": "Username is already taken", "field": "username"}
                    ),
                    409,
                )

            return (
                jsonify(
                    {
                        "message": "Phase 1 completed successfully",
                        "phase": 1,
                        "user_data": {
                            "username": data["username"],
                            "email": data["email"],
                        },
                    }
                ),
                200,
            )

        elif phase == 2:
            validation_error = validate_required_fields(
                data, ["username", "email", "password", "role"]
            )
            if validation_error:
                return validation_error

            existing_user = User.query.filter_by(email=data["email"]).first()
            if existing_user:
                return jsonify({"error": "User with this email already exists"}), 409

            role = data["role"]

            if role not in ["teacher", "student"]:
                return jsonify({"error": "Invalid role selected"}), 400

            is_testing = data.get("is_testing", False)

            if role == "teacher":

                def register_teacher_operation():
                    # Generate verification token
                    token, expiry = generate_verification_token()

                    new_user = User(
                        username=data["username"],
                        email=data["email"],
                        role="teacher",
                        is_confirmed=is_testing,
                        verification_token=token if not is_testing else None,
                        token_expiry=expiry if not is_testing else None,
                    )
                    new_user.set_password(data["password"])
                    db.session.add(new_user)
                    db.session.flush()  # flush to generate id before sending email

                    db.session.commit()
                    if not is_testing:
                        # send confirmation email in non-testing env
                        send_confirmation_email(new_user, token)
                    return (
                        jsonify(
                            {
                                "message": (
                                    "Registration successful. Please check your email to confirm your account."
                                    if not is_testing
                                    else "Registration successful (testing mode)."
                                ),
                                "user_id": new_user.id,
                                "role": "teacher",
                                "redirect": "user_login.html",
                            }
                        ),
                        201,
                    )

                return db_operation_with_error_handling(register_teacher_operation)

            elif role == "student":
                validation_error = validate_required_fields(data, ["grade"])
                if validation_error:
                    return validation_error
                grade_str = data["grade"]

                # Validate grade format
                try:
                    grade_num = int(grade_str.replace("Grade ", ""))
                except ValueError:
                    return jsonify({"error": "Invalid grade format"}), 400

                subjects = []
                stream = None

                # Import curriculum utils
                from utils.curriculum import (
                    get_subjects_for_grade,
                    STREAMS,
                )

                if 1 <= grade_num <= 5:
                    # Fixed subjects
                    subjects = get_subjects_for_grade(grade_str)

                elif 6 <= grade_num <= 9:
                    # Fixed + 1 Aesthetic
                    validation_error = validate_required_fields(
                        data, ["aesthetic_subject"]
                    )
                    if validation_error:
                        return validation_error

                    aesthetic_subject = data["aesthetic_subject"]
                    from utils.curriculum import (
                        GRADE_6_TO_9_SUBJECTS,
                        GRADE_6_TO_9_AESTHETIC_SUBJECTS,
                    )

                    if aesthetic_subject not in GRADE_6_TO_9_AESTHETIC_SUBJECTS:
                        return jsonify({"error": "Invalid aesthetic subject"}), 400

                    subjects = GRADE_6_TO_9_SUBJECTS + [aesthetic_subject]

                elif 10 <= grade_num <= 11:
                    validation_error = validate_required_fields(
                        data,
                        ["basket_subject_1", "basket_subject_2", "basket_subject_3"],
                    )
                    if validation_error:
                        return validation_error

                    basket_selections = {
                        "basket1": data["basket_subject_1"],
                        "basket2": data["basket_subject_2"],
                        "basket3": data["basket_subject_3"],
                    }

                    subjects = get_subjects_for_grade(
                        grade_str, basket_selections=basket_selections
                    )

                    from utils.curriculum import (
                        GRADE_10_TO_11_BASKET_1,
                        GRADE_10_TO_11_BASKET_2,
                        GRADE_10_TO_11_BASKET_3,
                    )

                    if basket_selections["basket1"] not in GRADE_10_TO_11_BASKET_1:
                        return jsonify({"error": "Invalid subject for Basket 1"}), 400
                    if basket_selections["basket2"] not in GRADE_10_TO_11_BASKET_2:
                        return jsonify({"error": "Invalid subject for Basket 2"}), 400
                    if basket_selections["basket3"] not in GRADE_10_TO_11_BASKET_3:
                        return jsonify({"error": "Invalid subject for Basket 3"}), 400

                elif 12 <= grade_num <= 13:
                    validation_error = validate_required_fields(data, ["stream"])
                    if validation_error:
                        return validation_error
                    stream = data["stream"]

                    if stream not in STREAMS:
                        return jsonify({"error": "Invalid stream selected"}), 400

                    subjects = get_subjects_for_grade(grade_str, stream=stream)

                else:
                    return jsonify({"error": "Grade not supported"}), 400

                # Convert subjects list to JSON string
                subjects_json = json.dumps(subjects)

                def register_student_operation():
                    # Generate verification token
                    token, expiry = generate_verification_token()

                    new_user = User(
                        username=data["username"],
                        email=data["email"],
                        role="student",
                        grade=grade_str,
                        stream=stream,
                        subjects=subjects_json,
                        is_confirmed=is_testing,
                        verification_token=token if not is_testing else None,
                        token_expiry=expiry if not is_testing else None,
                    )
                    new_user.set_password(data["password"])
                    db.session.add(new_user)
                    db.session.flush()  # flush to generate id before sending email

                    db.session.commit()
                    if not is_testing:
                        # send confirmation email in non-testing env
                        try:
                            send_confirmation_email(new_user, token)
                        except Exception as e:
                            logger.error(f"Failed to send confirmation email: {e}")
                            # Continue without failing the registration
                    return (
                        jsonify(
                            {
                                "message": (
                                    "Registration successful. Please check your email to confirm your account."
                                    if not is_testing
                                    else "Registration successful (testing mode)."
                                ),
                                "user_id": new_user.id,
                                "role": "student",
                                "grade": grade_str,
                                "stream": stream,
                                "subjects": subjects,  # Return list
                                "redirect": "user_login.html",
                            }
                        ),
                        201,
                    )

                return db_operation_with_error_handling(register_student_operation)

            else:
                return jsonify({"error": "Invalid registration phase"}), 400
    except Exception as e:
        logger.error(f"Error in register_auth: {e}")
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route("/confirm_email", methods=["GET"])
def confirm_email():
    token = request.args.get("token")
    if not token:
        # Redirect to error page or pending page with message
        return redirect("/email_verification_pending.html?error=missing_token")

    try:
        # Find user by token
        user = User.query.filter_by(verification_token=token).first()

        if not user:
            # Token not found
            logger.warning(f"Invalid verification token used: {token}")
            return redirect("/email_verification_pending.html?error=invalid")

        # Check expiry
        expiry = user.token_expiry
        if expiry:
            # Make sure expiry is timezone aware if it isn't
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)

            if expiry < datetime.now(timezone.utc):
                logger.warning(f"Expired verification token for user {user.email}")
                return redirect("/email_verification_pending.html?error=expired")

        if user.is_confirmed:
            # Already confirmed
            return redirect("/email_verified_success.html")

        # Success: Verify user and clear token
        user.is_confirmed = True
        user.verification_token = None
        user.token_expiry = None
        db.session.commit()

        # Redirect to success page after confirmation
        return redirect("/email_verified_success.html")

    except Exception as e:
        import traceback

        logger.error(f"Error checking verification token: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        return redirect("/email_verification_pending.html?error=server_error")


# Dictionary to track resend requests (email -> timestamp)
# In production, use Redis or database for this
resend_cooldown = {}


@auth_bp.route("/resend_verification", methods=["POST"])
def resend_verification():
    """
    Resend verification email to user
    Rate limited to prevent spam
    """
    try:
        data = request.json
        validation_error = validate_required_fields(data, ["email"])
        if validation_error:
            return validation_error

        email = data["email"]

        # Check rate limiting (60 seconds cooldown)
        import time

        current_time = time.time()
        if email in resend_cooldown:
            time_since_last = current_time - resend_cooldown[email]
            if time_since_last < 60:
                remaining = int(60 - time_since_last)
                return (
                    jsonify(
                        {
                            "error": f"Please wait {remaining} seconds before requesting another email"
                        }
                    ),
                    429,
                )

        # Find user
        user = User.query.filter_by(email=email).first()
        if not user:
            # Don't reveal if email exists or not (security)
            return (
                jsonify(
                    {
                        "message": "If the email exists, a verification link has been sent."
                    }
                ),
                200,
            )

        # Check if already verified
        if user.is_confirmed:
            return (
                jsonify({"error": "Email is already verified. You can log in now."}),
                400,
            )

        # Generate NEW token
        token, expiry = generate_verification_token()

        # Update user record
        user.verification_token = token
        user.token_expiry = expiry
        db.session.commit()

        # Send email
        try:
            send_confirmation_email(user, token)
            resend_cooldown[email] = current_time
            logger.info(f"Resent verification email to {email}")
            return (
                jsonify(
                    {
                        "message": "Verification email has been resent. Please check your inbox."
                    }
                ),
                200,
            )
        except Exception as e:
            logger.error(f"Failed to resend verification email: {e}")
            return (
                jsonify(
                    {
                        "error": "Failed to send verification email. Please try again later."
                    }
                ),
                500,
            )

    except Exception as e:
        logger.error(f"Error in resend_verification: {e}")
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    """Logout current user by revoking tokens issued before now."""
    try:
        user = get_current_user()
        if not user:
            return jsonify({"error": "User not found"}), 404

        now = datetime.now(timezone.utc)
        user.token_revoked_at = now
        # Mark current session ended if available
        try:
            session = getattr(g, "current_session", None)
            if session:
                session.ended_at = now
                session.active = False
                db.session.commit()
            else:
                db.session.commit()
        except Exception:
            db.session.rollback()

        # Clear client-side session expected; server simply marks tokens revoked
        return jsonify({"message": "Logged out successfully"})
    except Exception as e:
        logger.error(f"Error in logout: {e}")
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route("/verification_status/<email>", methods=["GET"])
def verification_status(email):
    """
    Check if an email is verified
    Used by frontend to show appropriate UI
    """
    try:
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"exists": False, "verified": False}), 200

        return (
            jsonify(
                {"exists": True, "verified": user.is_confirmed, "email": user.email}
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error in verification_status: {e}")
        return jsonify({"error": "Internal server error"}), 500


# Test endpoint removed for production security
# For testing email functionality during development, use a proper testing framework
# or create a temporary admin-only endpoint with proper authentication
