
import csv
from pathlib import Path

from celery_app import celery
from models import User, Booking
from services.email_service import send_email


EXPORT_FOLDER = Path(__file__).resolve().parent.parent / "exports"


@celery.task(bind=True)
def export_student_history(self, student_id):
    student = User.query.get(student_id)

    if not student or not student.student_profile:
        return {
            "status": "failed",
            "message": "Student profile not found"
        }

    bookings = (
        Booking.query
        .filter_by(student_id=student_id)
        .join(Booking.slot)
        .order_by(Booking.booking_date.desc())
        .all()
    )

    EXPORT_FOLDER.mkdir(parents=True, exist_ok=True)

    filename = f"{self.request.id}.csv"
    file_path = EXPORT_FOLDER / filename

    columns = [
        "Student ID",
        "Examination Name",
        "Course",
        "Examination Date",
        "Examiner",
        "Marks Obtained",
        "Booking Status"
    ]

    with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for booking in bookings:
            slot = booking.slot
            examination = slot.examination
            evaluation = booking.evaluation

            writer.writerow({
                "Student ID": student.student_profile.roll_number,
                "Examination Name": examination.examination_name,
                "Course": examination.course.course_name,
                "Examination Date": slot.date.strftime("%d-%m-%Y"),
                "Examiner": slot.examiner.name,
                "Marks Obtained": (
                    evaluation.total_marks
                    if evaluation and evaluation.status == "Published"
                    else ""
                ),
                "Booking Status": booking.status
            })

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
        "total_records": len(bookings)
    }
