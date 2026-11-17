from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from models import (db, User, ExaminerProfile, Examination, ExaminationSlot,
                    Booking, Evaluation, EvaluationScore)
from utils import role_required, refresh_slot, slot_to_dict, booking_to_dict

examiner_bp = Blueprint("examiner", __name__, url_prefix="/api/examiner")


def me():
    return ExaminerProfile.query.filter_by(user_id=int(get_jwt_identity())).first()


def my_bookings(p):
    return (Booking.query.join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
            .filter(ExaminationSlot.examiner_id == p.id))


@examiner_bp.route("/dashboard", methods=["GET"])
@role_required("examiner")
def dashboard():
    p = me()
    booked = my_bookings(p).filter(Booking.status.in_(["Booked", "Completed"])).count()
    pending = [b for b in my_bookings(p).filter(Booking.status == "Booked").all() if not b.evaluation]
    return jsonify({
        "assigned_examinations": len(p.examinations),
        "slots": len(p.slots),
        "students_booked": booked,
        "pending_evaluations": len(pending),
    })


@examiner_bp.route("/examinations", methods=["GET"])
@role_required("examiner")
def my_exams():
    return jsonify([{"id": e.id, "name": e.name, "course": e.course.name, "exam_type": e.exam_type,
                     "duration_minutes": e.duration_minutes, "status": e.status,
                     "slot_creation_start": str(e.slot_creation_start),
                     "slot_creation_end": str(e.slot_creation_end),
                     "rubrics": [{"id": r.id, "criterion_name": r.criterion_name,
                                  "max_marks": r.max_marks} for r in e.rubrics]}
                    for e in me().examinations])


@examiner_bp.route("/slots", methods=["GET"])
@role_required("examiner")
def my_slots():
    return jsonify([slot_to_dict(s) for s in me().slots])


def read_slot_fields(data, slot):
    try:
        slot.date = datetime.strptime(data["date"], "%Y-%m-%d").date()
        slot.start_time = datetime.strptime(data["start_time"], "%H:%M").time()
        slot.end_time = datetime.strptime(data["end_time"], "%H:%M").time()
        slot.max_capacity = int(data.get("max_capacity", 1))
    except (KeyError, ValueError, TypeError):
        return "Date (YYYY-MM-DD), start/end time (HH:MM) and capacity are required"
    if slot.start_time >= slot.end_time or slot.max_capacity < 1:
        return "End time must be after start time and capacity at least 1"
    slot.meeting_link = data.get("meeting_link")
    return None


@examiner_bp.route("/slots", methods=["POST"])
@role_required("examiner")
def create_slot():
    p = me()
    data = request.get_json(silent=True) or {}
    exam = db.session.get(Examination, data.get("examination_id") or 0)
    if not exam or exam not in p.examinations:
        return jsonify({"error": "This examination is not assigned to you"}), 403
    if exam.status != "Slot Creation":
        return jsonify({"error": "Slot creation is not open for this examination"}), 403
    slot = ExaminationSlot(examination_id=exam.id, examiner_id=p.id)
    error = read_slot_fields(data, slot)
    today = datetime.now().date()
    if (exam.slot_creation_start and today < exam.slot_creation_start) or \
       (exam.slot_creation_end and today > exam.slot_creation_end):
        return jsonify({"error": "Today is outside the slot creation window"}), 403
    if error:
        return jsonify({"error": error}), 400
    slot.available_seats = slot.max_capacity
    db.session.add(slot)
    db.session.commit()
    return jsonify(slot_to_dict(slot)), 201


def own_editable_slot(slot_id):
    s = db.session.get(ExaminationSlot, slot_id)
    if not s or s.examiner_id != me().id:
        return None, (jsonify({"error": "Slot not found"}), 404)
    if s.examination.status in ("Booking Open", "Closed", "Completed") or \
            any(b.status == "Booked" for b in s.bookings):
        return None, (jsonify({"error": "Slots cannot be changed once student booking has started"}), 403)
    return s, None


@examiner_bp.route("/slots/<int:slot_id>", methods=["PUT"])
@role_required("examiner")
def update_slot(slot_id):
    s, err = own_editable_slot(slot_id)
    if err:
        return err
    error = read_slot_fields(request.get_json(silent=True) or {}, s)
    if error:
        return jsonify({"error": error}), 400
    s.available_seats = s.max_capacity
    db.session.commit()
    return jsonify(slot_to_dict(s))


@examiner_bp.route("/slots/<int:slot_id>", methods=["DELETE"])
@role_required("examiner")
def delete_slot(slot_id):
    s, err = own_editable_slot(slot_id)
    if err:
        return err
    db.session.delete(s)
    db.session.commit()
    return jsonify({"message": "Slot removed"})


@examiner_bp.route("/students", methods=["GET"])
@role_required("examiner")
def my_students():
    return jsonify([booking_to_dict(b) for b in my_bookings(me()).filter(Booking.status != "Cancelled").all()])


@examiner_bp.route("/evaluate/<int:booking_id>", methods=["POST"])
@role_required("examiner")
def evaluate(booking_id):
    p = me()
    b = db.session.get(Booking, booking_id)
    if not b or b.slot.examiner_id != p.id:
        return jsonify({"error": "You can only evaluate students booked in your own slots"}), 403
    if b.status == "Cancelled":
        return jsonify({"error": "This booking was cancelled"}), 400
    data = request.get_json(silent=True) or {}
    rubrics = {r.id: r for r in b.examination.rubrics}
    total, rows = 0.0, []
    for item in data.get("scores", []):
        r = rubrics.get(item.get("rubric_id"))
        try:
            marks = float(item.get("marks"))
        except (TypeError, ValueError):
            return jsonify({"error": "Marks must be numbers"}), 400
        if not r or marks < 0 or marks > r.max_marks:
            return jsonify({"error": "Marks must be between 0 and the criterion maximum"}), 400
        total += marks
        rows.append(EvaluationScore(rubric_id=r.id, marks=marks))
    if not rows:
        return jsonify({"error": "Give marks for at least one criterion"}), 400

    ev = b.evaluation or Evaluation(booking_id=b.id, student_id=b.student_id, examiner_id=p.id)
    ev.scores = rows
    ev.total_marks = total
    ev.remarks = data.get("remarks")
    ev.evaluation_date = datetime.utcnow()
    ev.status = "Submitted"
    b.status = "Completed"
    db.session.add(ev)
    db.session.commit()
    return jsonify(booking_to_dict(b))