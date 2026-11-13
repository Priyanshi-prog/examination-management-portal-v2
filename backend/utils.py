from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def role_required(*roles):
    """Allow a route only for users whose role is in `roles`."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()          # token must be present and valid
            if get_jwt().get("role") not in roles:
                return jsonify({"error": "Access denied for your role"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator