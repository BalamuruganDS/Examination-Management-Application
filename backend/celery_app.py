from dotenv import load_dotenv
load_dotenv()
from celery import Celery
from app import app as flask_app
from celery.schedules import crontab

celery = Celery(
    "examination_management",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True
)


class FlaskTask(celery.Task):
    def __call__(self, *args, **kwargs):
        with flask_app.app_context():
            return self.run(*args, **kwargs)


celery.Task = FlaskTask

celery.conf.beat_schedule = {
    "daily-exam-reminders": {
        "task": "tasks.reminder_tasks.send_daily_exam_reminders",
        # "schedule": crontab(hour=8, minute=0),
        "schedule": crontab(minute="*"),
    },
    "monthly-exam-report": {
    "task": "tasks.report_tasks.generate_monthly_exam_report",
    "schedule": crontab(
        day_of_month=1,
        hour=8,
        minute=0
        ),
    },
}

import tasks.reminder_tasks
import tasks.reminder_tasks
import tasks.report_tasks
import tasks.export_tasks