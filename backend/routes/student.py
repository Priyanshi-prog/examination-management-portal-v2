from datetime import date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from models import db, User, Examination, ExaminationSlot, Booking
from utils import role_required, refresh_slot, slot_to_dict, booking_to_dict
import os
from flask import send_from_directory
from celery.result import AsyncResult
from celery_app import celery
from config import BASE_DIR
from tasks import export_history_csv
from cache import cache_get, cache_set

student_bp = Blueprint("student", __name__, url_prefix="/api/student")


def uid():
    return int(get_jwt_identity())


@student_bp.route("/examinations", methods=["GET"])
@role_required("student")
def exams():
    q = (request.args.get("q") or "").strip()
    etype = request.args.get("type") or ""

    key = "exams:list:" + q.lower() + ":" + etype
    rows = cache_get(key)
    if rows is None:
        query = Examination.query.filter(Examination.status != "Draft")
        if q:
            query = query.filter(Examination.name.ilike("%" + q + "%"))
        if etype:
            query = query.filter(Examination.exam_type == etype)
        rows = [{"id": e.id, "name": e.name, "course": e.course.name, "exam_type": e.exam_type,
                 "duration_minutes": e.duration_minutes, "max_marks": e.max_marks,
                 "instructions": e.instructions, "status": e.status,
                 "booking_start": str(e.booking_start), "booking_end": str(e.booking_end)}
                for e in query.order_by(Examination.id).all()]
        cache_set(key, rows, 120)

    # "already_booked" is per student, so it is never cached
    mine = {b.examination_id for b in Booking.query.filter_by(student_id=uid())
            .filter(Booking.status.in_(["Booked", "Completed"])).all()}
    return jsonify([dict(r, already_booked=r["id"] in mine) for r in rows])


@student_bp.route("/examinations/<int:exam_id>/slots", methods=["GET"])
@role_required("student")
def exam_slots(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam or exam.status != "Booking Open":
        return jsonify([])
    slots = ExaminationSlot.query.filter_by(examination_id=exam_id, status="Available").all()
    return jsonify([slot_to_dict(s) for s in slots])


@student_bp.route("/bookings", methods=["POST"])
@role_required("student")
def book():
    slot = db.session.get(ExaminationSlot, (request.get_json(silent=True) or {}).get("slot_id") or 0)
    if not slot:
        return jsonify({"error": "Slot not found"}), 404
    exam = slot.examination
    if exam.status != "Booking Open":
        return jsonify({"error": "Slot booking is closed for this examination"}), 403
    today = date.today()
    if (exam.booking_start and today < exam.booking_start) or \
       (exam.booking_end and today > exam.booking_end):
        return jsonify({"error": "Today is outside the booking window of this examination"}), 403
    if slot.status != "Available" or slot.available_seats <= 0:
        return jsonify({"error": "This slot is full"}), 409
    dup = Booking.query.filter_by(student_id=uid(), examination_id=exam.id) \
        .filter(Booking.status.in_(["Booked", "Completed"])).first()
    if dup:
        return jsonify({"error": "You have already booked this examination"}), 409

    b = Booking(student_id=uid(), slot_id=slot.id, examination_id=exam.id)
    db.session.add(b)
    db.session.flush()
    db.session.refresh(slot)
    refresh_slot(slot)
    db.session.commit()
    return jsonify(booking_to_dict(b)), 201


@student_bp.route("/bookings/<int:booking_id>/cancel", methods=["PUT"])
@role_required("student")
def cancel(booking_id):
    b = db.session.get(Booking, booking_id)
    if not b or b.student_id != uid():
        return jsonify({"error": "Booking not found"}), 404
    if b.status != "Booked":
        return jsonify({"error": "Only active bookings can be cancelled"}), 400
    e = b.examination
    if e.status != "Booking Open" or (e.booking_end and date.today() > e.booking_end):
        return jsonify({"error": "The booking deadline has passed"}), 403
    b.status = "Cancelled"
    db.session.flush()
    db.session.refresh(b.slot)
    refresh_slot(b.slot)
    db.session.commit()
    return jsonify(booking_to_dict(b))


@student_bp.route("/bookings", methods=["GET"])
@role_required("student")
def my_bookings():
    rows = Booking.query.filter_by(student_id=uid()).order_by(Booking.id.desc()).all()
    return jsonify([booking_to_dict(b, show_result=b.examination.results_published) for b in rows])


@student_bp.route("/dashboard", methods=["GET"])
@role_required("student")
def dashboard():
    rows = Booking.query.filter_by(student_id=uid()).all()
    return jsonify({
        "available_examinations": Examination.query.filter_by(status="Booking Open").count(),
        "upcoming": sum(1 for b in rows if b.status == "Booked"),
        "completed": sum(1 for b in rows if b.status == "Completed"),
        "published_results": sum(1 for b in rows if b.evaluation and b.examination.results_published),
    })


@student_bp.route("/profile", methods=["GET", "PUT"])
@role_required("student")
def profile():
    u = db.session.get(User, uid())
    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        u.full_name = (data.get("full_name") or u.full_name).strip()
        u.phone = data.get("phone", u.phone)
        if data.get("password"):
            if len(data["password"]) < 6:
                return jsonify({"error": "Password must be at least 6 characters"}), 400
            u.set_password(data["password"])
        db.session.commit()
    return jsonify({"full_name": u.full_name, "email": u.email, "phone": u.phone})

EXPORT_DIR = os.path.join(BASE_DIR, "exports")


@student_bp.route("/export", methods=["POST"])
@role_required("student")
def start_export():
    task = export_history_csv.delay(uid())
    return jsonify({"task_id": task.id}), 202


@student_bp.route("/export/<task_id>", methods=["GET"])
@role_required("student")
def export_status(task_id):
    result = AsyncResult(task_id, app=celery)
    if result.successful():
        return jsonify({"state": "done", "file": result.result})
    if result.failed():
        return jsonify({"state": "failed"})
    return jsonify({"state": "pending"})


@student_bp.route("/export/download/<filename>", methods=["GET"])
@role_required("student")
def export_download(filename):
    # A student may only download files that belong to them
    if not filename.startswith("history_" + str(uid()) + "_"):
        return jsonify({"error": "Not allowed"}), 403
    return send_from_directory(EXPORT_DIR, filename, as_attachment=True)