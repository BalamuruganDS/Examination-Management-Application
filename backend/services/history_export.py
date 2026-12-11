import csv

from sqlalchemy.orm import joinedload

from models import Booking, Examination, ExaminationSlot


def write_student_history_csv(student, file):
    bookings = (
        Booking.query
        .options(
            joinedload(Booking.slot).joinedload(ExaminationSlot.examination).joinedload(Examination.course),
            joinedload(Booking.slot).joinedload(ExaminationSlot.examiner),
            joinedload(Booking.evaluation)
        )
        .filter_by(student_id=student.id)
        .order_by(Booking.booking_date.desc())
        .all()
    )

    writer = csv.writer(file)
    writer.writerow([
        "Student ID", "Examination Name", "Course", "Examination Date",
        "Examiner", "Marks Obtained", "Booking Status"
    ])
    for booking in bookings:
        slot = booking.slot
        examination = slot.examination
        evaluation = booking.evaluation
        writer.writerow([
            student.student_profile.roll_number,
            examination.examination_name,
            examination.course.course_name,
            slot.date.strftime("%d-%m-%Y"),
            slot.examiner.name if slot.examiner else "",
            evaluation.total_marks if evaluation and evaluation.status == "Published" else "",
            booking.status
        ])
    return len(bookings)
