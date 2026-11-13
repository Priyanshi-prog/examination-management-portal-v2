from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db

# Which examiners are assigned to which examination (many-to-many)
exam_examiners = db.Table(
    "exam_examiners",
    db.Column("examination_id", db.Integer, db.ForeignKey("examination.id"), primary_key=True),
    db.Column("examiner_id", db.Integer, db.ForeignKey("examiner_profile.id"), primary_key=True),
)


class User(db.Model):
    """Unified user table for Admin / Examiner / Student."""
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin / examiner / student
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    examiner_profile = db.relationship("ExaminerProfile", backref="user", uselist=False)
    bookings = db.relationship("Booking", backref="student", lazy=True)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)


class ExaminerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    department = db.Column(db.String(100))
    contact_details = db.Column(db.String(150))
    status = db.Column(db.String(20), default="Pending")  # Pending / Approved / Deactivated

    slots = db.relationship("ExaminationSlot", backref="examiner", lazy=True)
    examinations = db.relationship(
        "Examination", secondary=exam_examiners, back_populates="examiners"
    )


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default="Active")  # Active / Inactive

    examinations = db.relationship("Examination", backref="course", lazy=True)


class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    exam_type = db.Column(db.String(30), nullable=False)  # Viva/Practical/Project Demo/Assessment
    duration_minutes = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    instructions = db.Column(db.Text)
    slot_creation_start = db.Column(db.Date)
    slot_creation_end = db.Column(db.Date)
    booking_start = db.Column(db.Date)
    booking_end = db.Column(db.Date)
    # Draft / Slot Creation / Booking Open / Closed / Completed
    status = db.Column(db.String(20), default="Draft")
    results_published = db.Column(db.Boolean, default=False)

    rubrics = db.relationship("ExaminationRubric", backref="examination",
                              cascade="all, delete-orphan", lazy=True)
    slots = db.relationship("ExaminationSlot", backref="examination", lazy=True)
    examiners = db.relationship(
        "ExaminerProfile", secondary=exam_examiners, back_populates="examinations"
    )


class ExaminationRubric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    criterion_name = db.Column(db.String(100), nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    weightage = db.Column(db.Float, default=0)
    description = db.Column(db.Text)


class ExaminationSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    max_capacity = db.Column(db.Integer, nullable=False, default=1)
    available_seats = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), default="Available")  # Available/Full/Cancelled/Completed
    meeting_link = db.Column(db.String(255))

    bookings = db.relationship("Booking", backref="slot", lazy=True)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("examination_slot.id"), nullable=False)
    # Stored directly so "one booking per student per exam" is easy to check
    examination_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Booked")  # Booked / Cancelled / Completed

    evaluation = db.relationship("Evaluation", backref="booking", uselist=False)
    examination = db.relationship("Examination", lazy=True)


class Evaluation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    total_marks = db.Column(db.Float, default=0)
    remarks = db.Column(db.Text)
    evaluation_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Submitted")

    scores = db.relationship("EvaluationScore", backref="evaluation",
                             cascade="all, delete-orphan", lazy=True)


class EvaluationScore(db.Model):
    """Marks given per rubric criterion."""
    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey("examination_rubric.id"), nullable=False)
    marks = db.Column(db.Float, nullable=False)