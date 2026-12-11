
from pathlib import Path

from celery_app import celery
from models import User
from services.email_service import send_email
from services.history_export import write_student_history_csv


EXPORT_FOLDER = Path(__file__).resolve().parent.parent / "exports"


@celery.task(bind=True)
def export_student_history(self, student_id):
    student = User.query.get(student_id)

    if not student or not student.student_profile:
        return {
            "status": "failed",
            "message": "Student profile not found"
        }

    EXPORT_FOLDER.mkdir(parents=True, exist_ok=True)

    filename = f"{self.request.id}.csv"
    file_path = EXPORT_FOLDER / filename
    with file_path.open("w", newline="", encoding="utf-8-sig") as file:
        total_records = write_student_history_csv(student, file)

    send_email(
        to_email=student.email,
        subject="Your Examination History Export is Ready",
        body=(
            "Your examination history CSV export is ready.\n\n"
            "Log in to your Student Dashboard to download it."
        )
    )

    return {
        "status": "success",
        "student_id": student_id,
        "filename": filename,
        "total_records": total_records
    }
