from datetime import datetime, date
from io import BytesIO, StringIO

from time import perf_counter

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import update, case, or_
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import joinedload
from extensions import db

from pathlib import Path
from uuid import uuid4

from flask import send_file
from celery.result import AsyncResult
import redis

from models import (
    User,
    StudentProfile,
    Examination,
    ExaminationSlot,
    Booking,
    BookingHistory,
    Evaluation
)
from routes.decorators import role_required
from services.cache_service import clear_cache_pattern
from services.history_export import write_student_history_csv


student_bp = Blueprint(
    "student",
    __name__,
    url_prefix="/api/student"
)


def get_student_id():
    return int(get_jwt_identity())

def get_export_redis():
    return redis.Redis.from_url(
        "redis://localhost:6379/1",
        decode_responses=True
    )


def finalize_expired_bookings(student_id=None):
    now = datetime.now()

    query = Booking.query.join(ExaminationSlot).filter(
        Booking.status == "Booked",
        or_(
            ExaminationSlot.date < now.date(),
            (
                (ExaminationSlot.date == now.date())
                & (ExaminationSlot.end_time <= now.time())
            )
        )
    )

    if student_id is not None:
        query = query.filter(Booking.student_id == student_id)

    expired_bookings = query.all()

    for booking in expired_bookings:
        booking.status = "Absent"

    if expired_bookings:
        db.session.commit()

def get_cancellation_source(booking, history):
    if not history:
        return None

    if history.action in ["Cancelled by Admin", "Slot Cancelled"]:
        return "Admin"

    if history.action == "Cancelled by Student":
        return "Student"
    return (
        "Student"
        if history.changed_by == booking.student_id
        else "Admin"
    )

def get_slot_data(slot):
    examination = slot.examination

    booked_count = max(
        0,
        slot.maximum_student_capacity - slot.available_seats
    )

    return {
        "id": slot.id,
        "examination_id": examination.id,
        "examination_name": examination.examination_name,
        "examination_type": examination.examination_type,
        "course_name": examination.course.course_name,
        "course_code": examination.course.course_code,

        "examiner_name": (
            slot.examiner.name if slot.examiner else None
        ),

        "date": slot.date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "end_time": slot.end_time.strftime("%H:%M"),

        "duration": examination.duration,
        "maximum_marks": examination.maximum_marks,
        "examination_status": examination.examination_status,
        "slot_booking_end": examination.slot_booking_end.isoformat(),

        "maximum_student_capacity": slot.maximum_student_capacity,
        "booked_seats": booked_count,
        "available_seats": max(0, slot.available_seats),

        "status": (
            "Full"
            if slot.available_seats <= 0
            else slot.status
        )
    }


def get_booking_data(booking, cancellation=None):
    slot = booking.slot
    examination = slot.examination
    evaluation = booking.evaluation

    is_published = (
        evaluation is not None
        and evaluation.status == "Published"
        
    )

    return {
        "id": booking.id,
        "student_name": booking.student.name,
        "student_email": booking.student.email,
        "examiner_name": (
            slot.examiner.name if slot.examiner else None
        ),

        "examination_id": examination.id,
        "examination_name": examination.examination_name,
        "course_name": examination.course.course_name,
        "slot_id": slot.id,
        "date": slot.date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "end_time": slot.end_time.strftime("%H:%M"),
        "booking_date": booking.booking_date.isoformat(),
        "slot_booking_end": slot.examination.slot_booking_end.isoformat(),
        "booking_status": booking.status,
        "cancellation_source": (
            get_cancellation_source(booking, cancellation) if booking.status == "Cancelled" else None
        ),

        "evaluation_status": (
    "Absent"
    if booking.status == "Absent"

    else evaluation.status if evaluation else "Pending"
),      

       "total_marks": (
    evaluation.total_marks
    if is_published and booking.status != "Absent"
    else None
),

        "maximum_marks": (
            examination.maximum_marks if is_published else None
        ),

        "remarks": (
            evaluation.remarks if is_published else None
        )
    }



@student_bp.route("/dashboard", methods=["GET"])
@role_required("Student")
def dashboard():
    student_id = get_student_id()
    now = datetime.now()
    today = date.today()
    finalize_expired_bookings(student_id)
    student = db.session.get(User, student_id)

    # Load bookings and related data efficiently.
    bookings = (
        Booking.query
        .options(
            joinedload(Booking.slot)
            .joinedload(ExaminationSlot.examination)
            .joinedload(Examination.course),

            joinedload(Booking.slot)
            .joinedload(ExaminationSlot.examination)
            .joinedload(Examination.schedule),

            joinedload(Booking.slot).joinedload(ExaminationSlot.examiner),
            joinedload(Booking.evaluation)
        )
        .filter_by(student_id=student_id)
        .order_by(Booking.booking_date.desc())
        .all()
    )

    history = (
        BookingHistory.query
        .filter_by(student_id=student_id)
        .order_by(BookingHistory.changed_at.desc())
        .all()
    )
    latest_cancellations = {}
    for entry in history:
        if entry.action in ("Cancelled by Admin", "Cancelled by Student", "Slot Cancelled", "Booking Cancelled"):
            latest_cancellations.setdefault(entry.booking_id, entry)

    booking_data = {
        booking.id: get_booking_data(booking, latest_cancellations.get(booking.id))
        for booking in bookings
    }

    # Find examinations already booked by this student.
    booked_exam_ids = {
        booking.slot.examination_id
        for booking in bookings
        if booking.status == "Booked"
    }

    # Fetch only slots that can currently be booked.
    slots = (
        ExaminationSlot.query
        .join(Examination)
        .options(
            joinedload(ExaminationSlot.examination)
            .joinedload(Examination.course),
            joinedload(ExaminationSlot.examination).joinedload(Examination.schedule),
            joinedload(ExaminationSlot.examiner)
        )
        .filter(
            Examination.examination_status.in_([
                "Slot Creation",
                "Booking Open"
            ]),
            Examination.slot_booking_start <= now,
            Examination.slot_booking_end >= now,
            ExaminationSlot.date >= today,
            ExaminationSlot.status.notin_([
                "Cancelled",
                "Completed",
                "Deleted"
            ]),
            ExaminationSlot.available_seats > 0
        )
        .order_by(
            ExaminationSlot.date.asc(),
            ExaminationSlot.start_time.asc()
        )
        .all()
    )

    available_slots = []
    available_exam_map = {}

    for slot in slots:

        slot_start = datetime.combine(
            slot.date,
            slot.start_time
        )

        if slot_start <= now:
            continue

        examination = slot.examination

        # Hide examinations already booked by this student.
        if examination.id in booked_exam_ids:
            continue

        available_slots.append(get_slot_data(slot))

        if examination.id not in available_exam_map:

            schedule = examination.schedule

            available_exam_map[examination.id] = {
                "id": examination.id,
                "examination_name": examination.examination_name,
                "examination_type": examination.examination_type,
                "course_name": examination.course.course_name,
                "course_code": examination.course.course_code,
                "examination_date": (
                    schedule.examination_date.isoformat()
                    if schedule else None
                ),
                "duration": examination.duration,
                "maximum_marks": examination.maximum_marks,
                "examination_status": examination.examination_status,
                "slot_booking_start": examination.slot_booking_start.isoformat(),
                "slot_booking_end": examination.slot_booking_end.isoformat(),
                "booking_open": True,
                "available_slot_count": 0
            }

        available_exam_map[
            examination.id
        ]["available_slot_count"] += 1

    # Upcoming examinations: active bookings whose slot has not ended.
    upcoming_examinations = []

    for booking in bookings:

        if booking.status != "Booked":
            continue

        slot = booking.slot

        slot_end = datetime.combine(
            slot.date,
            slot.end_time
        )

        if slot_end > now:
            upcoming_examinations.append(
                booking_data[booking.id]
            )

    # Active examination slots for Exam Place.
    exam_place = []

    for booking in bookings:
        if booking.status != "Booked":
            continue

        slot = booking.slot

        slot_start = datetime.combine(
            slot.date,
            slot.start_time
        )

        slot_end = datetime.combine(
            slot.date,
            slot.end_time
        )

        if slot_start <= now < slot_end:
            exam_place.append({**booking_data[booking.id], "meeting_link": slot.meeting_link})



    
    history_data = [
        {
            "id": item.id,
            "booking_id": item.booking_id,
            "action": item.action,
            "changed_at": item.changed_at.isoformat()
        }
        for item in history
    ]

    return jsonify({
        "status": "success",

        "profile": {
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "roll_number": (
                student.student_profile.roll_number
                if student.student_profile else ""
            ),
            "department": (
                student.student_profile.department
                if student.student_profile else ""
            )
        },

        "available_examinations": list(
            available_exam_map.values()
        ),

        "available_slots": available_slots,

        "upcoming_examinations": upcoming_examinations,

        "bookings": list(booking_data.values()),

        "exam_place": exam_place,

        "history": history_data

    }), 200



# POST - Book an examination slot
# from tasks.reminder_tasks import send_booking_confirmation
@student_bp.route("/bookings", methods=["POST"])
@role_required("Student")
def book_slot():
    start_time = perf_counter()
    student_id = int(get_jwt_identity())

    data = request.get_json(silent=True) or {}

    # Validate slot ID
    try:
        slot_id = int(data.get("slot_id"))
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "A valid slot ID is required"
        }), 400

    slot = db.session.get(ExaminationSlot, slot_id)

    if not slot:
        return jsonify({
            "status": "error",
            "message": "Examination slot not found"
        }), 404

    examination = slot.examination

    if examination.examination_status not in ["Slot Creation","Booking Open"]:
        return jsonify({
            "status": "error",
            "message": "This examination is not open for booking"
        }), 409
    
    now = datetime.now()

    if not (
        examination.slot_booking_start
        <= now
        <= examination.slot_booking_end
    ):
        return jsonify({
            "status": "error",
            "message": "Booking is not currently open for this examination"
        }), 409


    if slot.date < date.today():
        return jsonify({
            "status": "error",
            "message": "This examination slot has already passed"
        }), 409

    slot_start = datetime.combine(
        slot.date,
        slot.start_time
    )

    if slot_start <= now:
        return jsonify({
            "status": "error",
            "message": "Booking is closed because this slot has already started"
        }), 409



    if slot.status in ["Full","Cancelled","Completed","Deleted"]:
        return jsonify({
            "status": "error",
            "message": "This slot is not available"
        }), 409

    existing_booking = Booking.query.join(
        ExaminationSlot
    ).filter(
        Booking.student_id == student_id,
        ExaminationSlot.examination_id == examination.id,
        Booking.status == "Booked"
    ).first()

    if existing_booking:
        return jsonify({
            "status": "error",
            "message": "You have already booked this examination"
        }), 409

    try:

        result = db.session.execute(
            update(ExaminationSlot)
            .where(
                ExaminationSlot.id == slot_id,
                ExaminationSlot.available_seats > 0,
                ExaminationSlot.status == "Available"
            )
            .values(
                available_seats=ExaminationSlot.available_seats - 1,
                status=case(
                    (
                        ExaminationSlot.available_seats == 1,
                        "Full"
                    ),
                    else_="Available"
                )
            )
        )

        if result.rowcount != 1:
            db.session.rollback()

            return jsonify({
                "status": "error",
                "message": "This slot is full or no longer available"
            }), 409


        booking = Booking(
            student_id=student_id,
            slot_id=slot_id,
            status="Booked"
        )

        db.session.add(booking)
        db.session.flush()


        history = BookingHistory(
            booking_id=booking.id,
            student_id=student_id,
            old_slot_id=None,
            new_slot_id=slot_id,
            action="Booking Created",
            changed_by=student_id
        )

        db.session.add(history)

        db.session.commit()
        print(
            "Booking DB commit:",
            round(perf_counter() - start_time, 3),
            "seconds"
        )

        task_start = perf_counter()
        try:
            from tasks.reminder_tasks import send_booking_confirmation
            send_booking_confirmation.delay(booking.id)

            print(
                "Celery task dispatch:",
                round(perf_counter() - task_start, 3),
                "seconds"
            )

            print(
                "Total booking time:",
                round(perf_counter() - start_time, 3),
                "seconds"
            )
        except Exception as error:
            
            print(f"Could not queue booking confirmation: {error}")


        return jsonify({
            "status": "success",
            "message": "Examination slot booked successfully",
            "booking": {
                "id": booking.id,
                "examination_id": examination.id,
                "examination_name": examination.examination_name,
                "slot_id": slot.id,
                "date": slot.date.isoformat(),
                "start_time": slot.start_time.strftime("%H:%M"),
                "end_time": slot.end_time.strftime("%H:%M"),
                "status": booking.status
            }
        }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Booking could not be completed because of a database conflict"
        }), 409

    except OperationalError:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "The slot is being booked by another request. Please try again."
        }), 409

    except Exception:
        db.session.rollback()
        raise


# PUT - Cancel the logged-in student's booking
@student_bp.route("/bookings/<int:booking_id>/cancel", methods=["PUT"])
@role_required("Student")
def cancel_booking(booking_id):
    student_id = get_student_id()

    booking = db.session.get(Booking, booking_id)

    if not booking:
        return jsonify({
            "status": "error",
            "message": "Booking not found"
        }), 404

    # Students can only cancel their own bookings.
    if booking.student_id != student_id:
        return jsonify({
            "status": "error",
            "message": "You are not allowed to cancel this booking"
        }), 403

    if booking.status != "Booked":
        return jsonify({
            "status": "error",
            "message": "Only active bookings can be cancelled"
        }), 409

    if booking.evaluation:
        return jsonify({
            "status": "error",
            "message": "An evaluated booking cannot be cancelled"
        }), 409

    slot = booking.slot

    # Cancellation is allowed only before the examination starts.
    examination_start = datetime.combine(
        slot.date,
        slot.start_time
    )

    if datetime.now() >= examination_start:
        return jsonify({
            "status": "error",
            "message": "This booking can no longer be cancelled"
        }), 409

    try:
        booking.status = "Cancelled"

        db.session.add(BookingHistory(
            booking_id=booking.id,
            student_id=student_id,
            old_slot_id=slot.id,
            new_slot_id=None,
            action="Cancelled by Student",
            changed_by=student_id
        ))

        # Restore the available seat.
        booked_count = Booking.query.filter_by(
            slot_id=slot.id,
            status="Booked"
        ).count()

        slot.available_seats = max(
            0,
            slot.maximum_student_capacity - booked_count
        )

        if slot.status not in ["Cancelled", "Completed"]:
            slot.status = (
                "Full"
                if slot.available_seats == 0
                else "Available"
            )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Booking cancelled successfully"
        }), 200

    except Exception:
        db.session.rollback()
        raise

# POST - Mark attendance
@student_bp.route("/bookings/<int:booking_id>/attendance", methods=["POST"])
@role_required("Student")
def mark_attendance(booking_id):
    student_id = get_student_id()

    booking = Booking.query.filter_by(
        id=booking_id,
        student_id=student_id
    ).first()

    if not booking:
        return jsonify({
            "status": "error",
            "message": "Booking not found"
        }), 404

    if booking.status != "Booked":
        return jsonify({
            "status": "error",
            "message": "This booking is not eligible for attendance"
        }), 409

    slot = booking.slot

    if slot.status in ["Cancelled", "Deleted"]:
        return jsonify({
            "status": "error",
            "message": "This examination slot is not active"
        }), 409

    now = datetime.now()

    slot_start = datetime.combine(
        slot.date,
        slot.start_time
    )

    slot_end = datetime.combine(
        slot.date,
        slot.end_time
    )

    if now < slot_start:
        return jsonify({
            "status": "error",
            "message": "Attendance can only be marked during the examination slot"
        }), 409

    if now >= slot_end:
        booking.status = "Absent"
        db.session.commit()

        return jsonify({
            "status": "error",
            "message": "The examination slot has ended. Attendance is marked Absent."
        }), 409

    booking.status = "Attended"

    db.session.add(BookingHistory(
        booking_id=booking.id,
        student_id=student_id,
        old_slot_id=slot.id,
        new_slot_id=slot.id,
        action="Attendance Marked",
        changed_by=student_id
    ))

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Attendance marked successfully",
        "booking_status": booking.status
    }), 200



# PUT - Update student profile
@student_bp.route("/profile", methods=["PUT"])
@role_required("Student")
def update_profile():

    student_id = get_student_id()
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    department = str(data.get("department", "")).strip()

    if not name or not department:
        return jsonify({
            "status": "error",
            "message": "Name and department are required"
        }), 400

    if len(name) > 100 or len(department) > 100:
        return jsonify({
            "status": "error",
            "message": "Name or department is too long"
        }), 400

    student = db.session.get(User, student_id)

    if not student or not student.student_profile:
        return jsonify({
            "status": "error",
            "message": "Student profile not found"
        }), 404

    try:
        student.name = name
        student.student_profile.department = department

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Profile updated successfully"
        }), 200

    except Exception:
        db.session.rollback()
        raise



# Backend things 


@student_bp.route("/export-history", methods=["GET"])
@role_required("Student")
def download_current_history():
    student = db.session.get(User, get_student_id())
    if not student.student_profile:
        return jsonify(message="Student profile not found"), 404

    csv_file = StringIO(newline="")
    write_student_history_csv(student, csv_file)
    response = send_file(
        BytesIO(csv_file.getvalue().encode("utf-8-sig")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="examination_history.csv"
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@student_bp.route("/export-history", methods=["POST"])
@role_required("Student")
def request_history_export():
    from tasks.export_tasks import export_student_history

    student_id = get_student_id()
    task_id = str(uuid4())

    redis_client = get_export_redis()

    try:
        # Store which student owns this export task.
        redis_client.setex(
            f"student_export:{task_id}",
            86400,
            str(student_id)
        )

        export_student_history.apply_async(
            args=[student_id],
            task_id=task_id
        )

        return jsonify({
            "status": "success",
            "message": "Your export has been queued",
            "task_id": task_id
        }), 202

    except Exception as error:
        redis_client.delete(f"student_export:{task_id}")

        return jsonify({
            "status": "error",
            "message": "Could not start the export"
        }), 500


@student_bp.route(
    "/export-history/<task_id>",
    methods=["GET"]
)
@role_required("Student")
def check_history_export(task_id):
    student_id = get_student_id()

    redis_client = get_export_redis()
    owner = redis_client.get(f"student_export:{task_id}")

    if owner is None:
        return jsonify({
            "status": "error",
            "message": "Export not found or expired"
        }), 404

    if owner != str(student_id):
        return jsonify({
            "status": "error",
            "message": "You cannot access this export"
        }), 403

    from celery_app import celery

    task = AsyncResult(task_id, app=celery)

    if task.state == "SUCCESS":
        result = task.result

        return jsonify({
            "status": result.get("status", "success"),
            "task_status": "SUCCESS",
            "total_records": result.get("total_records", 0),
            "download_url": (
                f"/api/student/export-history/{task_id}/download"
                if result.get("status") == "success"
                else None
            )
        }), 200

    if task.state == "FAILURE":
        return jsonify({
            "status": "failed",
            "task_status": "FAILURE",
            "message": "Export generation failed"
        }), 200

    return jsonify({
        "status": "processing",
        "task_status": task.state
    }), 200



@student_bp.route(
    "/export-history/<task_id>/download",
    methods=["GET"]
)
@role_required("Student")
def download_history_export(task_id):
    student_id = get_student_id()

    redis_client = get_export_redis()
    owner = redis_client.get(f"student_export:{task_id}")

    if owner is None:
        return jsonify({
            "status": "error",
            "message": "Export not found or expired"
        }), 404

    if owner != str(student_id):
        return jsonify({
            "status": "error",
            "message": "You cannot download this export"
        }), 403

    from celery_app import celery

    task = AsyncResult(task_id, app=celery)

    if task.state != "SUCCESS":
        return jsonify({
            "status": "error",
            "message": "Export is not ready yet"
        }), 409

    result = task.result

    if not isinstance(result, dict) or result.get("status") != "success":
        return jsonify({
            "status": "error",
            "message": "Export generation failed"
        }), 409

    export_folder = (
        Path(__file__).resolve().parents[2] / "exports"
    )
    file_path = export_folder / f"{task_id}.csv"

    if not file_path.is_file():
        return jsonify({
            "status": "error",
            "message": "Export file no longer exists"
        }), 404

    return send_file(
        file_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name="examination_history.csv"
    )
