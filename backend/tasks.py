import csv
import os
from datetime import date, datetime, timedelta
from html import escape

from celery_app import celery
from config import BASE_DIR
from mailer import send_email

EXPORT_DIR = os.path.join(BASE_DIR, "exports")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
ADMIN_EMAIL = os.environ.get("EMP_ADMIN_EMAIL", "admin@emp.com")


def _app():
    # Imported here (not at the top) to avoid a circular import with app.py
    from app import app
    return app


@celery.task(name="tasks.send_credentials_email")
def send_credentials_email(email, name, password):
    body = (
        "<p>Hello " + escape(name) + ",</p>"
        "<p>Your examiner account for the Examination Portal has been created.</p>"
        "<p><b>Email:</b> " + escape(email) + "<br><b>Password:</b> " + escape(password) + "</p>"
        "<p>Please log in and keep these details safe.</p>"
    )
    return send_email(email, "Your Examination Portal examiner account", body)


@celery.task(name="tasks.send_daily_reminders")
def send_daily_reminders():
    from models import Booking, ExaminationSlot
    sent = 0
    with _app().app_context():
        today = date.today()
        last_day = today + timedelta(days=1)
        rows = (Booking.query
                .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
                .filter(Booking.status == "Booked",
                        ExaminationSlot.date >= today,
                        ExaminationSlot.date <= last_day)
                .all())
        for b in rows:
            s, e = b.slot, b.examination
            body = (
                "<p>Hello " + escape(b.student.full_name) + ",</p>"
                "<p>This is a reminder for your upcoming examination.</p>"
                "<ul>"
                "<li><b>Examination:</b> " + escape(e.name) + "</li>"
                "<li><b>Date and time:</b> " + str(s.date) + ", "
                + s.start_time.strftime("%H:%M") + " to " + s.end_time.strftime("%H:%M") + "</li>"
                "<li><b>Examiner:</b> " + escape(s.examiner.user.full_name) + "</li>"
                "<li><b>Instructions:</b> " + escape(e.instructions or "None") + "</li>"
                "</ul>"
            )
            send_email(b.student.email, "Reminder: " + e.name, body)
            sent += 1
    return sent


@celery.task(name="tasks.send_monthly_report")
def send_monthly_report():
    from models import Booking, ExaminationSlot
    with _app().app_context():
        first_this = date.today().replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)

        rows = (Booking.query
                .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
                .filter(ExaminationSlot.date >= first_prev,
                        ExaminationSlot.date <= last_prev,
                        Booking.status != "Cancelled")
                .all())
        exams = {b.examination_id for b in rows}
        students = {b.student_id for b in rows}
        completed = [b for b in rows if b.status == "Completed"]
        evaluated = [b for b in rows if b.evaluation]
        pending = [b for b in rows if b.status == "Booked" and not b.evaluation]

        counts = {}
        for b in evaluated:
            name = b.slot.examiner.user.full_name
            counts[name] = counts.get(name, 0) + 1
        top = sorted(counts.items(), key=lambda x: -x[1])[:3]
        examiners_involved = len({b.slot.examiner_id for b in rows})

        month_label = first_prev.strftime("%B %Y")
        top_html = "".join("<li>" + escape(n) + " (" + str(c) + " evaluations)</li>" for n, c in top) \
            or "<li>No evaluations this month</li>"
        body = (
            "<h2>Monthly Examination Report - " + month_label + "</h2>"
            "<table border='1' cellpadding='8' style='border-collapse:collapse'>"
            "<tr><td>Examinations conducted</td><td>" + str(len(exams)) + "</td></tr>"
            "<tr><td>Participants (students)</td><td>" + str(len(students)) + "</td></tr>"
            "<tr><td>Students evaluated</td><td>" + str(len(evaluated)) + "</td></tr>"
            "<tr><td>Completed bookings</td><td>" + str(len(completed)) + "</td></tr>"
            "<tr><td>Pending evaluations</td><td>" + str(len(pending)) + "</td></tr>"
            "<tr><td>Examiners involved</td><td>" + str(examiners_involved) + "</td></tr>"
            "</table><h3>Most active examiners</h3><ul>" + top_html + "</ul>"
        )
        os.makedirs(REPORT_DIR, exist_ok=True)
        filename = "report_" + first_prev.strftime("%Y-%m") + ".html"
        with open(os.path.join(REPORT_DIR, filename), "w", encoding="utf-8") as f:
            f.write(body)
        send_email(ADMIN_EMAIL, "Monthly Examination Report - " + month_label, body)
    return filename


@celery.task(name="tasks.export_history_csv")
def export_history_csv(user_id):
    from models import db, Booking, User
    os.makedirs(EXPORT_DIR, exist_ok=True)
    with _app().app_context():
        user = db.session.get(User, user_id)
        rows = Booking.query.filter_by(student_id=user_id).order_by(Booking.id).all()
        filename = "history_" + str(user_id) + "_" + datetime.now().strftime("%Y%m%d%H%M%S") + ".csv"
        with open(os.path.join(EXPORT_DIR, filename), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Student ID", "Examination Name", "Course", "Examination Date",
                        "Examiner", "Marks Obtained", "Booking Status"])
            for b in rows:
                marks = b.evaluation.total_marks if (b.evaluation and b.examination.results_published) else ""
                w.writerow([b.student_id, b.examination.name, b.examination.course.name,
                            str(b.slot.date), b.slot.examiner.user.full_name, marks, b.status])
        send_email(user.email, "Your examination history export is ready",
                   "<p>Hello " + escape(user.full_name) + ", your CSV export is ready. "
                   "Open the portal and download it from My Bookings.</p>")
    return filename