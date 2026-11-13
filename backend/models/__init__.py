from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .models import (  # noqa: E402,F401
    User, ExaminerProfile, Course, Examination, ExaminationRubric,
    ExaminationSlot, Booking, Evaluation, EvaluationScore, exam_examiners,
)