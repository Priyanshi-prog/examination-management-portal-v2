from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models import db, User


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

DASHBOARD_FOR_ROLE = {
    "admin": "/admin",
    "examiner": "/examiner",
    "student": "/student",
}


def user_to_dict(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    }


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"error": "Name, email and password are required"}), 400
    if "@" not in email:
        return jsonify({"error": "Enter a valid email"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    phone = (data.get("phone") or "").strip()
    if not phone.isdigit() or len(phone) != 10:
        return jsonify({"error": "Enter a valid 10-digit phone number"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "This email is already registered"}), 409

    # Role is always "student" here: the client can never choose its own role.
    user = User(full_name=name, email=email, role="student", phone=phone)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "Registration successful", "user": user_to_dict(user)}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401
    if not user.is_active:
        return jsonify({"error": "Your account is deactivated"}), 403
    if user.role == "examiner":
        profile = user.examiner_profile
        if not profile or profile.status != "Approved":
            return jsonify({"error": "Your examiner account is not approved yet"}), 403

    token = create_access_token(identity=str(user.id),
                                additional_claims={"role": user.role})
    return jsonify({
        "token": token,
        "user": user_to_dict(user),
        "dashboard": DASHBOARD_FOR_ROLE[user.role],
    })


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    return jsonify(user_to_dict(user))


