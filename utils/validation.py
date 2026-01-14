from functools import wraps
from flask import request, jsonify, g


def validate_required_fields(required_fields):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            data = request.get_json(silent=True)
            if not data:
                return jsonify({"error": "No data provided"}), 400
            missing_fields = [field for field in required_fields if not data.get(field)]
            if missing_fields:
                return (
                    jsonify(
                        {"error": "Missing required fields", "fields": missing_fields}
                    ),
                    400,
                )
            return f(*args, **kwargs)

        return decorated_function

    return decorator


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            import logging

            logger = logging.getLogger(__name__)
            user = getattr(g, "current_user", None)
            role = user.role if user else "None"
            logger.info(
                f"RBAC Check: User={user.username if user else 'Anonymous'}, Role={role}, Allowed={allowed_roles}"
            )
            if not user or role not in allowed_roles:
                logger.warning(f"RBAC FAILED: User={user.username if user else 'Anonymous'}, Role={role}")
                return (
                    jsonify({"error": "Unauthorized", "required_roles": allowed_roles}),
                    403,
                )
            return f(*args, **kwargs)

        return decorated_function

    return decorator


def authorize_teacher(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        import logging

        logger = logging.getLogger(__name__)
        user = getattr(g, "current_user", None)
        role = user.role if user else "None"
        logger.info(f"Teacher Auth Check: User={user.username if user else 'Anonymous'}, Role={role}")
        if not user or role != "teacher":
            logger.warning(
                f"Teacher Auth FAILED: User={user.username if user else 'Anonymous'}, Role={role}"
            )
            return jsonify({"error": "Unauthorized", "required_role": "teacher"}), 403
        return f(*args, **kwargs)

    return decorated_function
