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

def refresh_slot(slot):
    """Recalculate seats and Full/Available status from active bookings."""
    taken = sum(1 for b in slot.bookings if b.status in ("Booked", "Completed"))
    slot.available_seats = slot.max_capacity - taken
    if slot.status in ("Available", "Full"):
        slot.status = "Full" if slot.available_seats <= 0 else "Available"


def slot_to_dict(s):
    return {
        "id": s.id, "examination_id": s.examination_id,
        "exam_name": s.examination.name,
        "examiner_id": s.examiner_id, "examiner_name": s.examiner.user.full_name,
        "date": str(s.date), "start_time": s.start_time.strftime("%H:%M"),
        "end_time": s.end_time.strftime("%H:%M"),
        "max_capacity": s.max_capacity, "available_seats": s.available_seats,
        "status": s.status, "meeting_link": s.meeting_link,
    }


def booking_to_dict(b, show_result=True):
    s = b.slot
    d = {
        "id": b.id, "student_id": b.student_id, "student_name": b.student.full_name,
        "examination_id": b.examination_id, "exam_name": b.examination.name,
        "course": b.examination.course.name, "slot_id": s.id, "date": str(s.date),
        "start_time": s.start_time.strftime("%H:%M"), "end_time": s.end_time.strftime("%H:%M"),
        "examiner": s.examiner.user.full_name, "status": b.status,
        "booking_date": b.booking_date.strftime("%Y-%m-%d %H:%M"),
        "max_marks": b.examination.max_marks,
        "marks": None, "remarks": None,
    }
    if b.evaluation and show_result:
        d["marks"] = b.evaluation.total_marks
        d["remarks"] = b.evaluation.remarks
    return d