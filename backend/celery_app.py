import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celery import Celery
from celery.schedules import crontab


REDIS_URL = os.environ.get("EMP_REDIS_URL", "redis://localhost:6379")


celery = Celery(
    "emp",
    broker=REDIS_URL + "/0",
    backend=REDIS_URL + "/1",
    include=["tasks"],
)
celery.conf.update(
    timezone="Asia/Kolkata",
    enable_utc=False,
    beat_schedule={
        "daily-exam-reminders": {
            "task": "tasks.send_daily_reminders",
            "schedule": crontab(hour=8, minute=0),
        },
        "monthly-admin-report": {
            "task": "tasks.send_monthly_report",
            "schedule": crontab(day_of_month=1, hour=7, minute=0),
        },
    },
)