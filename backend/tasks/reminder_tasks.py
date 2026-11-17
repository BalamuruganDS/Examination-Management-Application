
from datetime import date, timedelta

from celery_app import celery
from models import Booking
from services.email_service import send_email


EXAM_INSTRUCTIONS = """
1. Arrive 15 minutes before your scheduled examination.
2. Keep your student ID ready for verification.
3. Ensure you have a stable internet connection if the examination is online.
4. Follow the examiner's instructions.
5. Do not use unauthorized materials or external assistance.
6. Contact the examination administrator if you face technical difficulties.
"""


@celery.task
def send_daily_exam_reminders():
    tomorrow = date.today() + timedelta(days=1)

    bookings = Booking.query.join(Booking.slot).filter(
        Booking.status == "Booked",
    ).filter(
        Booking.slot.has(date=tomorrow)
    ).all()

    sent_count = 0
    failed_count = 0

    for booking in bookings:
        try:
            student = booking.student
            slot = booking.slot
            examination = slot.examination
            examiner = slot.examiner

            subject = f"Reminder: {examination.examination_name} Tomorrow"

            body = f"""
Hello {student.name},

This is a reminder about your upcoming examination.

Examination: {examination.examination_name}
Date: {slot.date.strftime('%d-%m-%Y')}
Start Time: {slot.start_time.strftime('%I:%M %p')}
End Time: {slot.end_time.strftime('%I:%M %p')}
Examiner: {examiner.name}

EXAMINATION INSTRUCTIONS:
{EXAM_INSTRUCTIONS}

Please be prepared before your scheduled time.

Best Regards,
Admin 
"""

            send_email(
                to_email=student.email,
                subject=subject,
                body=body
            )

            sent_count += 1

        except Exception as error:
            failed_count += 1
            print(
                f"Reminder failed for booking {booking.id}: {error}"
            )

    return {
        "date": str(tomorrow),
        "sent": sent_count,
        "failed": failed_count,
        "total": len(bookings)
    }


@celery.task
def send_booking_confirmation(booking_id):
    booking = Booking.query.get(booking_id)

    if not booking or booking.status != "Booked":
        return "Booking not found or no longer active"

    student = booking.student
    slot = booking.slot
    examination = slot.examination
    examiner = slot.examiner

    subject = f"Booking Confirmed: {examination.examination_name}"

    body = f"""
Hello {student.name},

Your examination slot has been booked successfully.

Examination: {examination.examination_name}
Date: {slot.date.strftime('%d-%m-%Y')}
Start Time: {slot.start_time.strftime('%I:%M %p')}
End Time: {slot.end_time.strftime('%I:%M %p')}
Examiner: {examiner.name}

Please arrive 15 minutes before your scheduled examination.

Best Regards,
Admin 
"""

    send_email(
        to_email=student.email,
        subject=subject,
        body=body
    )

    return f"Booking confirmation sent to {student.email}"
