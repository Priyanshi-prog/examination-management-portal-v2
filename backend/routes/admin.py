from flask import Blueprint, request, jsonify
from datetime import datetime
from models import (db, User, ExaminerProfile, Course, Examination,
                    ExaminationRubric, ExaminationSlot, Booking)
from utils import role_required, refresh_slot, slot_to_dict, booking_to_dict
from tasks import send_credentials_email, send_daily_reminders, send_monthly_report
from cache import cache_get, cache_set, cache_clear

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
    full_slots = ExaminationSlot.query.filter_by(status="Full").count()
    pending_eval = sum(1 for b in Booking.query.filter_by(status="Booked").all() if not b.evaluation)
    unpublished = Examination.query.filter_by(results_published=False).filter(
        Examination.status.in_(["Closed", "Completed"])).count()
    by_status = {}
    for e in Examination.query.all():
        by_status[e.status] = by_status.get(e.status, 0) + 1
    return jsonify({
        "courses": Course.query.count(),
        "examinations": Examination.query.count(),
        "examiners": User.query.filter_by(role="examiner").count(),
        "students": User.query.filter_by(role="student").count(),
        "slots": ExaminationSlot.query.count(),
        "bookings": Booking.query.count(),
        "full_slots": full_slots,
        "pending_evaluations": pending_eval,
        "results_to_publish": unpublished,
        "by_status": by_status,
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

EXAM_TYPES = ("Viva", "Practical", "Project Demo", "Assessment")
EXAM_STATUSES = ("Draft", "Slot Creation", "Booking Open", "Closed", "Completed")


def parse_date(text):
    """Turn '2026-12-01' into a date, or None if empty/invalid."""
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def rubric_to_dict(r):
    return {
        "id": r.id,
        "examination_id": r.examination_id,
        "criterion_name": r.criterion_name,
        "max_marks": r.max_marks,
        "weightage": r.weightage,
        "description": r.description,
    }


def exam_to_dict(e, with_rubrics=False):
    d = {
        "id": e.id,
        "course_id": e.course_id,
        "course_name": e.course.name,
        "name": e.name,
        "exam_type": e.exam_type,
        "duration_minutes": e.duration_minutes,
        "max_marks": e.max_marks,
        "instructions": e.instructions,
        "slot_creation_start": str(e.slot_creation_start) if e.slot_creation_start else None,
        "slot_creation_end": str(e.slot_creation_end) if e.slot_creation_end else None,
        "booking_start": str(e.booking_start) if e.booking_start else None,
        "booking_end": str(e.booking_end) if e.booking_end else None,
        "status": e.status,
        "results_published": e.results_published,
        "examiners": [{"id": p.id, "name": p.user.full_name} for p in e.examiners],
        "slot_examiners": [
            {"id": p.id, "name": p.user.full_name}
            for p in {s.examiner for s in e.slots}
        ],
    }
    if with_rubrics:
        d["rubrics"] = [rubric_to_dict(r) for r in e.rubrics]
    return d


def apply_exam_fields(exam, data):
    """Copy allowed fields from the request into the exam. Returns an error text or None."""
    if "name" in data:
        exam.name = (data["name"] or "").strip()
    if "exam_type" in data:
        if data["exam_type"] not in EXAM_TYPES:
            return "Invalid examination type"
        exam.exam_type = data["exam_type"]
    if "duration_minutes" in data:
        try:
            exam.duration_minutes = int(data["duration_minutes"])
        except (TypeError, ValueError):
            return "Duration must be a number"
    if "max_marks" in data:
        try:
            exam.max_marks = float(data["max_marks"])
        except (TypeError, ValueError):
            return "Maximum marks must be a number"
    if "instructions" in data:
        exam.instructions = data["instructions"]
    for field in ("slot_creation_start", "slot_creation_end", "booking_start", "booking_end"):
        if field in data:
            value = parse_date(data[field])
            if data[field] and value is None:
                return field + " must be a date like 2026-12-01"
            setattr(exam, field, value)
    if "status" in data:
        if data["status"] not in EXAM_STATUSES:
            return "Invalid status"
        exam.status = data["status"]
    if "examiner_ids" in data:
        profiles = ExaminerProfile.query.filter(
            ExaminerProfile.id.in_(data["examiner_ids"] or [])).all()
        exam.examiners = profiles
    return None


@admin_bp.route("/examinations", methods=["GET"])
@role_required("admin")
def list_exams():
    q = (request.args.get("q") or "").strip()
    query = Examination.query
    if q:
        like = "%" + q + "%"
        if q.isdigit():
            query = query.filter(db.or_(Examination.name.ilike(like),
                                        Examination.id == int(q)))
        else:
            query = query.filter(Examination.name.ilike(like))
    return jsonify([exam_to_dict(e) for e in query.order_by(Examination.id).all()])


@admin_bp.route("/examinations/<int:exam_id>", methods=["GET"])
@role_required("admin")
def get_exam(exam_id):
    key = "exams:detail:" + str(exam_id)
    data = cache_get(key)
    if data is None:
        exam = db.session.get(Examination, exam_id)
        if not exam:
            return jsonify({"error": "Examination not found"}), 404
        data = exam_to_dict(exam, with_rubrics=True)
        cache_set(key, data, 300)
    return jsonify(data)


@admin_bp.route("/examinations", methods=["POST"])
@role_required("admin")
def create_exam():
    data = request.get_json(silent=True) or {}
    course = db.session.get(Course, data.get("course_id") or 0)
    if not course:
        return jsonify({"error": "Choose a valid course"}), 400
    if not (data.get("name") or "").strip():
        return jsonify({"error": "Examination name is required"}), 400

    exam = Examination(course_id=course.id, name="", exam_type="Viva",
                       duration_minutes=30, max_marks=100)
    error = apply_exam_fields(exam, data)
    if error:
        return jsonify({"error": error}), 400
    db.session.add(exam)
    cache_clear("exams:")
    db.session.commit()
    return jsonify(exam_to_dict(exam, with_rubrics=True)), 201


@admin_bp.route("/examinations/<int:exam_id>", methods=["PUT"])
@role_required("admin")
def update_exam(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found"}), 404
    error = apply_exam_fields(exam, request.get_json(silent=True) or {})
    if error:
        return jsonify({"error": error}), 400
    cache_clear("exams:")
    db.session.commit()
    return jsonify(exam_to_dict(exam, with_rubrics=True))


@admin_bp.route("/examinations/<int:exam_id>", methods=["DELETE"])
@role_required("admin")
def delete_exam(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found"}), 404
    if exam.slots:
        return jsonify({"error": "This examination already has slots. Set it to Closed instead."}), 409
    db.session.delete(exam)
    cache_clear("exams:")
    db.session.commit()
    return jsonify({"message": "Examination deleted"})


@admin_bp.route("/examinations/<int:exam_id>/rubrics", methods=["POST"])
@role_required("admin")
def add_rubric(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found"}), 404
    data = request.get_json(silent=True) or {}
    name = (data.get("criterion_name") or "").strip()
    try:
        max_marks = float(data.get("max_marks"))
    except (TypeError, ValueError):
        return jsonify({"error": "Maximum marks must be a number"}), 400
    if not name or max_marks <= 0:
        return jsonify({"error": "Criterion name and positive marks are required"}), 400

    rubric = ExaminationRubric(
        examination_id=exam.id, criterion_name=name, max_marks=max_marks,
        weightage=float(data.get("weightage") or 0), description=data.get("description"))
    db.session.add(rubric)
    cache_clear("exams:")
    db.session.commit()
    return jsonify(rubric_to_dict(rubric)), 201


@admin_bp.route("/rubrics/<int:rubric_id>", methods=["PUT"])
@role_required("admin")
def update_rubric(rubric_id):
    rubric = db.session.get(ExaminationRubric, rubric_id)
    if not rubric:
        return jsonify({"error": "Rubric not found"}), 404
    data = request.get_json(silent=True) or {}
    rubric.criterion_name = (data.get("criterion_name") or rubric.criterion_name).strip()
    if "max_marks" in data:
        try:
            rubric.max_marks = float(data["max_marks"])
        except (TypeError, ValueError):
            return jsonify({"error": "Maximum marks must be a number"}), 400
    if "weightage" in data:
        rubric.weightage = float(data["weightage"] or 0)
    rubric.description = data.get("description", rubric.description)
    cache_clear("exams:")
    db.session.commit()
    return jsonify(rubric_to_dict(rubric))


@admin_bp.route("/rubrics/<int:rubric_id>", methods=["DELETE"])
@role_required("admin")
def delete_rubric(rubric_id):
    rubric = db.session.get(ExaminationRubric, rubric_id)
    if not rubric:
        return jsonify({"error": "Rubric not found"}), 404
    db.session.delete(rubric)
    cache_clear("exams:")
    db.session.commit()
    return jsonify({"message": "Rubric deleted"})


def examiner_to_dict(p):
    return {
        "id": p.id,
        "user_id": p.user_id,
        "name": p.user.full_name,
        "email": p.user.email,
        "phone": p.user.phone,
        "department": p.department,
        "contact_details": p.contact_details,
        "status": p.status,
    }


@admin_bp.route("/examiners", methods=["GET"])
@role_required("admin")
def list_examiners():
    q = (request.args.get("q") or "").strip()
    query = ExaminerProfile.query.join(User, ExaminerProfile.user_id == User.id)
    if q:
        like = "%" + q + "%"
        conds = [User.full_name.ilike(like), User.email.ilike(like)]
        if q.isdigit():
            conds.append(ExaminerProfile.id == int(q))
        query = query.filter(db.or_(*conds))
    return jsonify([examiner_to_dict(p) for p in query.order_by(ExaminerProfile.id).all()])


@admin_bp.route("/examiners", methods=["POST"])
@role_required("admin")
def create_examiner():
    data = request.get_json(silent=True) or {}
    name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, email and a password of 6+ characters are required"}), 400
    if "@" not in email:
        return jsonify({"error": "Enter a valid email"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "This email is already registered"}), 409

    user = User(full_name=name, email=email, role="examiner", phone=data.get("phone"))
    user.set_password(password)
    db.session.add(user)
    db.session.flush()   # gives user.id before commit
    profile = ExaminerProfile(user_id=user.id, department=data.get("department"),
                              contact_details=data.get("contact_details"),
                              status="Approved")
    db.session.add(profile)
    db.session.commit()
    try:
        send_credentials_email.delay(email, name, password)
    except Exception:
        pass   # a mail/queue problem must not block creating the examiner
    return jsonify(examiner_to_dict(profile)), 201


@admin_bp.route("/examiners/<int:profile_id>/status", methods=["PUT"])
@role_required("admin")
def set_examiner_status(profile_id):
    profile = db.session.get(ExaminerProfile, profile_id)
    if not profile:
        return jsonify({"error": "Examiner not found"}), 404
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("Pending", "Approved", "Deactivated"):
        return jsonify({"error": "Status must be Pending, Approved or Deactivated"}), 400
    profile.status = status
    db.session.commit()
    return jsonify(examiner_to_dict(profile))


@admin_bp.route("/students", methods=["GET"])
@role_required("admin")
def list_students():
    q = (request.args.get("q") or "").strip()
    query = User.query.filter_by(role="student")
    if q:
        like = "%" + q + "%"
        conds = [User.full_name.ilike(like), User.email.ilike(like)]
        if q.isdigit():
            conds.append(User.id == int(q))
        query = query.filter(db.or_(*conds))
    return jsonify([{"id": u.id, "name": u.full_name, "email": u.email,
                     "phone": u.phone, "is_active": u.is_active}
                    for u in query.order_by(User.id).all()])


@admin_bp.route("/slots", methods=["GET"])
@role_required("admin")
def all_slots():
    return jsonify([slot_to_dict(s) for s in ExaminationSlot.query.order_by(ExaminationSlot.date).all()])


@admin_bp.route("/bookings", methods=["GET"])
@role_required("admin")
def all_bookings():
    q = (request.args.get("q") or "").strip()
    query = Booking.query.join(User, Booking.student_id == User.id)
    if q:
        like = "%" + q + "%"
        conds = [User.full_name.ilike(like)]
        if q.isdigit():
            conds.append(Booking.id == int(q))
            conds.append(User.id == int(q))
        query = query.filter(db.or_(*conds))
    return jsonify([booking_to_dict(b) for b in query.order_by(Booking.id.desc()).all()])


@admin_bp.route("/bookings/<int:booking_id>/reschedule", methods=["PUT"])
@role_required("admin")
def reschedule(booking_id):
    b = db.session.get(Booking, booking_id)
    new = db.session.get(ExaminationSlot, (request.get_json(silent=True) or {}).get("slot_id") or 0)
    if not b or b.status != "Booked":
        return jsonify({"error": "Only a Booked booking can be rescheduled"}), 400
    if not new or new.examination_id != b.examination_id:
        return jsonify({"error": "Choose a slot of the same examination"}), 400
    if new.status != "Available" or new.available_seats <= 0:
        return jsonify({"error": "That slot is full or unavailable"}), 409
    old = b.slot
    b.slot_id = new.id
    db.session.flush()
    db.session.refresh(old)
    db.session.refresh(new)
    refresh_slot(old)
    refresh_slot(new)
    db.session.commit()
    return jsonify(booking_to_dict(b))




@admin_bp.route("/slots/<int:slot_id>/examiner", methods=["PUT"])
@role_required("admin")
def change_slot_examiner(slot_id):
    data = request.get_json(silent=True) or {}

    s = db.session.get(ExaminationSlot, slot_id)
    if not s:
        return jsonify({"error": "Slot not found"}), 404

    try:
        examiner_id = int(data.get("examiner_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Select a valid examiner"}), 400

    p = db.session.get(ExaminerProfile, examiner_id)

    if not p or p.status != "Approved":
        return jsonify({"error": "Approved examiner not found"}), 400

    # Update the slot examiner
    s.examiner_id = p.id

    # Update the examination's examiner assignment too
    exam = s.examination

    # Keep other examiners who have slots for this examination
    slot_examiner_ids = {
        slot.examiner_id for slot in exam.slots
    }

    exam.examiners = [
        examiner for examiner in exam.examiners
        if examiner.id in slot_examiner_ids
    ]

    if p not in exam.examiners:
        exam.examiners.append(p)

    cache_clear("exams:")
    db.session.commit()

    return jsonify(slot_to_dict(s))




@admin_bp.route("/examinations/<int:exam_id>/publish", methods=["PUT"])
@role_required("admin")
def publish_results(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found"}), 404
    exam.results_published = bool((request.get_json(silent=True) or {}).get("publish", True))
    cache_clear("exams:")
    db.session.commit()
    return jsonify({"results_published": exam.results_published})


@admin_bp.route("/jobs/reminders", methods=["POST"])
@role_required("admin")
def run_reminders():
    send_daily_reminders.delay()
    return jsonify({"message": "Reminder job queued"}), 202


@admin_bp.route("/jobs/monthly-report", methods=["POST"])
@role_required("admin")
def run_monthly_report():
    send_monthly_report.delay()
    return jsonify({"message": "Monthly report job queued"}), 202