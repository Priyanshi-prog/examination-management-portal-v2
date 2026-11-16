from flask import Blueprint, request, jsonify
from models import db, User, Course, Examination, ExaminationSlot, Booking
from utils import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def course_to_dict(c):
    return {
        "id": c.id,
        "code": c.code,
        "name": c.name,
        "description": c.description,
        "status": c.status,
    }


@admin_bp.route("/stats", methods=["GET"])
@role_required("admin")
def stats():
    return jsonify({
        "courses": Course.query.count(),
        "examinations": Examination.query.count(),
        "examiners": User.query.filter_by(role="examiner").count(),
        "students": User.query.filter_by(role="student").count(),
        "slots": ExaminationSlot.query.count(),
        "bookings": Booking.query.count(),
    })


@admin_bp.route("/courses", methods=["GET"])
@role_required("admin")
def list_courses():
    q = (request.args.get("q") or "").strip()
    query = Course.query
    if q:
        like = "%" + q + "%"
        query = query.filter(db.or_(Course.name.ilike(like), Course.code.ilike(like)))
    return jsonify([course_to_dict(c) for c in query.order_by(Course.id).all()])


@admin_bp.route("/courses", methods=["POST"])
@role_required("admin")
def create_course():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "Course code and name are required"}), 400
    if Course.query.filter_by(code=code).first():
        return jsonify({"error": "A course with this code already exists"}), 409

    course = Course(code=code, name=name, description=data.get("description"))
    db.session.add(course)
    db.session.commit()
    return jsonify(course_to_dict(course)), 201


@admin_bp.route("/courses/<int:course_id>", methods=["PUT"])
@role_required("admin")
def update_course(course_id):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found"}), 404
    data = request.get_json(silent=True) or {}

    new_code = (data.get("code") or course.code).strip().upper()
    clash = Course.query.filter_by(code=new_code).first()
    if clash and clash.id != course.id:
        return jsonify({"error": "A course with this code already exists"}), 409

    course.code = new_code
    course.name = (data.get("name") or course.name).strip()
    course.description = data.get("description", course.description)
    if data.get("status") in ("Active", "Inactive"):
        course.status = data["status"]
    db.session.commit()
    return jsonify(course_to_dict(course))


@admin_bp.route("/courses/<int:course_id>", methods=["DELETE"])
@role_required("admin")
def delete_course(course_id):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found"}), 404
    if course.examinations:
        return jsonify({"error": "This course has examinations. Set it to Inactive instead."}), 409
    db.session.delete(course)
    db.session.commit()
    return jsonify({"message": "Course deleted"})