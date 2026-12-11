from datetime import datetime, date, time
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import joinedload, selectinload
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from extensions import db
from models import (
    User,
    Examination,
    ExaminerProfile,
    ExaminationSchedule,
    ExaminationExaminer,
    ExaminationRubric,
    ExaminationSlot,
    Booking,
    Evaluation,
    EvaluationCriterion,
)
from routes.decorators import role_required
from services.cache_service import (
    get_cache,
    set_cache,
    clear_cache_pattern
)

examiner_bp = Blueprint(
    "examiner",
    __name__,
    url_prefix="/api/examiner"
)


def examiner_id():
    return int(get_jwt_identity())


def clear_examiner_cache(user_id):
    clear_cache_pattern(f"examiner:{user_id}:*")



def finalize_expired_bookings(examination_id=None):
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

    if examination_id is not None:
        query = query.filter(
            ExaminationSlot.examination_id == examination_id
        )

    expired_bookings = query.all()


    if not expired_bookings:
        return


    affected_examiner_ids = {
        booking.slot.examiner_id
        for booking in expired_bookings
    }

    for booking in expired_bookings:
        booking.status = "Absent"

    db.session.commit()


    for user_id in affected_examiner_ids:
        clear_examiner_cache(user_id)


@examiner_bp.route("/profile", methods=["GET"])
@role_required("Examiner")
def get_profile():
    user = User.query.get(examiner_id())

    if not user:
        return jsonify({"message": "Examiner not found"}), 404

    profile = user.examiner_profile

    return jsonify({
        "status": "success",
        "profile": {
            "name": user.name,
            "email": user.email,
            "contact_details": profile.contact_details if profile else "",
            "department": profile.department if profile else ""
        }
    }), 200


@examiner_bp.route("/profile", methods=["PUT"])
@role_required("Examiner")
def update_profile():
    user = User.query.get(examiner_id())

    if not user:
        return jsonify({"message": "Examiner not found"}), 404

    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    phone = (data.get("contact_details") or "").strip()
    department = (data.get("department") or "").strip()

    if not name or not phone or not department:
        return jsonify({
            "message": "Name, phone number and department are required"
        }), 400

    if len(name) > 100 or len(phone) > 255 or len(department) > 100:
        return jsonify({
            "message": "One or more fields exceed the allowed length"
        }), 400

    profile = user.examiner_profile

    if not profile:
        profile = ExaminerProfile(user_id=user.id)
        db.session.add(profile)

    user.name = name
    profile.contact_details = phone
    profile.department = department

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Profile updated successfully",
        "profile": {
            "name": user.name,
            "email": user.email,
            "contact_details": profile.contact_details,
            "department": profile.department
        }
    }), 200


def assigned_examination(examination_id, user_id):
    return Examination.query.join(
        ExaminationExaminer
    ).filter(
        Examination.id == examination_id,
        ExaminationExaminer.examiner_id == user_id
    ).first()


def slot_booking_count(slot_id):
    return Booking.query.filter(
        Booking.slot_id == slot_id,
        Booking.status.in_(["Booked", "Attended", "Absent"])
    ).count()

# def finalize_expired_bookings(examination_id=None):
#     now = datetime.now()

#     query = Booking.query.join(ExaminationSlot).filter(
#         Booking.status == "Booked",
#         or_(
#             ExaminationSlot.date < now.date(),
#             (
#                 (ExaminationSlot.date == now.date())
#                 & (ExaminationSlot.end_time <= now.time())
#             )
#         )
#     )

#     if examination_id is not None:
#         query = query.filter(
#             ExaminationSlot.examination_id == examination_id
#         )

#     expired_bookings = query.all()

#     for booking in expired_bookings:
#         booking.status = "Absent"
#     if expired_bookings:

#         affected_examiner_ids = {
#             booking.slot.examiner_id
#             for booking in expired_bookings
#         }

#         db.session.commit()

#     for user_id in affected_examiner_ids:
#         clear_examiner_cache(user_id)

def update_slot_status(slot):
    booked = slot_booking_count(slot.id)

    slot.available_seats = max(
        0,
        slot.maximum_student_capacity - booked
    )

    if slot.status not in ["Cancelled", "Completed", "Deleted"]:
        slot.status = (
            "Full"
            if slot.available_seats == 0
            else "Available"
        )



def slot_to_dict(slot):
    booked = slot_booking_count(slot.id)

    has_booking_history = Booking.query.filter_by(
        slot_id=slot.id
    ).first() is not None

    now = datetime.now()
    slot_end = datetime.combine(slot.date, slot.end_time)

    can_modify = (
        slot.status not in ["Completed", "Deleted", "Cancelled"]
        and now < slot.examination.slot_booking_start
        and now < slot_end
        and not has_booking_history
    )

    return {
        "id": slot.id,
        "examination_id": slot.examination_id,
        "examination_name": slot.examination.examination_name,
        "course_name": slot.examination.course.course_name,
        "date": slot.date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "end_time": slot.end_time.strftime("%H:%M"),
        "maximum_student_capacity": slot.maximum_student_capacity,
        "booked_seats": booked,
        "available_seats": max(0, slot.maximum_student_capacity - booked),
        "status": slot.status,
        "meeting_link": slot.meeting_link,
        "can_modify": can_modify
    }



def booking_to_dict(booking):
    slot = booking.slot
    student = booking.student
    profile = student.student_profile

    return {
        "id": booking.id,
        "student_id": student.id,
        "student_name": student.name,
        "student_email": student.email,
        "roll_number": profile.roll_number if profile else "",
        "department": profile.department if profile else "",
        "examination_id": slot.examination_id,
        "examination_name": slot.examination.examination_name,
        "course_name": slot.examination.course.course_name,
        "slot_id": slot.id,
        "date": slot.date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "end_time": slot.end_time.strftime("%H:%M"),
        "booking_date": booking.booking_date.isoformat(),
        "booking_status": booking.status,
        "evaluation_status": (
            booking.evaluation.status if booking.evaluation else "Pending"
        )
    }


def slot_creation_is_open(examination):
    now = datetime.now()
    return examination.slot_creation_start <= now <= examination.slot_creation_end


def booking_has_started(examination):
    return datetime.now() >= examination.slot_booking_start


def examiner_has_overlap(user_id, slot_date, start_time, end_time, exclude_id=None):
    query = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == user_id,
        ExaminationSlot.date == slot_date,
        ExaminationSlot.status != "Cancelled",
        ExaminationSlot.start_time < end_time,
        ExaminationSlot.end_time > start_time
    )

    if exclude_id is not None:
        query = query.filter(ExaminationSlot.id != exclude_id)

    return query.first() is not None



def parse_slot_values(data, current_slot=None, examination=None):
    try:
        start_time = time.fromisoformat(
            data.get(
                "start_time",
                current_slot.start_time.strftime("%H:%M") if current_slot else ""
            )
        )

        end_time = time.fromisoformat(
            data.get(
                "end_time",
                current_slot.end_time.strftime("%H:%M") if current_slot else ""
            )
        )

        capacity = int(
            data.get(
                "maximum_student_capacity",
                current_slot.maximum_student_capacity if current_slot else 0
            )
        )

    except (ValueError, TypeError):
        return None, "Enter valid times and a whole-number capacity"

    if start_time >= end_time:
        return None, "End time must be after start time"

    # Validate slot duration against examination duration
    if examination:
        slot_duration = int(
            (
                datetime.combine(date.today(), end_time)
                - datetime.combine(date.today(), start_time)
            ).total_seconds() / 60
        )

        if slot_duration != examination.duration:
            return None, (
                f"Slot duration must be exactly "
                f"{examination.duration} minutes"
            )

    if capacity < 1:
        return None, "Capacity must be at least 1"

    return {
        "start_time": start_time,
        "end_time": end_time,
        "capacity": capacity,
        "meeting_link": (data.get(
            "meeting_link",
            current_slot.meeting_link if current_slot else ""
        ) or "").strip() or None
    }, None


@examiner_bp.route("/dashboard", methods=["GET"])
@role_required("Examiner")
def dashboard():
    user_id = examiner_id()
    now = datetime.now()

    finalize_expired_bookings()

    assigned_ids = select(ExaminationExaminer.examination_id).where(
        ExaminationExaminer.examiner_id == user_id
    )

    slots = ExaminationSlot.query.options(
        joinedload(ExaminationSlot.examination).joinedload(Examination.course)
    ).filter_by(
        examiner_id=user_id
    ).order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).all()

    slot_ids = [slot.id for slot in slots]

    total_bookings = 0
    pending_evaluations = 0

    if slot_ids:
        bookings = Booking.query.options(joinedload(Booking.evaluation)).filter(
            Booking.slot_id.in_(slot_ids),
            Booking.status.in_(["Booked", "Attended", "Absent"])
        ).all()

        total_bookings = len(bookings)

        pending_evaluations = sum(
            1 for booking in bookings
            if booking.status == "Attended"
            and booking.evaluation is None
        )

    assigned_count = Examination.query.filter(
        Examination.id.in_(assigned_ids)
    ).count()

    completed_count = Examination.query.filter(
        Examination.id.in_(assigned_ids),
        Examination.examination_status == "Completed"
    ).count()

    upcoming_slots = []

    for slot in slots:
        slot_end = datetime.combine(slot.date, slot.end_time)

        if (
            slot.status not in ["Cancelled", "Completed", "Deleted"]
            and slot_end > now
        ):
            upcoming_slots.append(slot_to_dict(slot))
            if len(upcoming_slots) == 5:
                break

    return jsonify({
        "status": "success",
        "summary": {
            "assigned_examinations": assigned_count,
            "total_slots": len(slots),
            "booked_students": total_bookings,
            "pending_evaluations": pending_evaluations,
            "completed_examinations": completed_count
        },
        "upcoming_slots": upcoming_slots
    }), 200




@examiner_bp.route("/examinations", methods=["GET"])
@role_required("Examiner")
def get_assigned_examinations():
    user_id = examiner_id()
    now = datetime.now()

    assignments = ExaminationExaminer.query.options(
        joinedload(ExaminationExaminer.examination).joinedload(Examination.course),
        joinedload(ExaminationExaminer.examination).joinedload(Examination.schedule),
        joinedload(ExaminationExaminer.examination).selectinload(Examination.rubrics)
    ).filter_by(
        examiner_id=user_id
    ).all()

    counts = {
        exam_id: (slots, bookings)
        for exam_id, slots, bookings in db.session.query(
            ExaminationSlot.examination_id,
            func.count(func.distinct(ExaminationSlot.id)),
            func.count(Booking.id)
        ).outerjoin(Booking, and_(
            Booking.slot_id == ExaminationSlot.id,
            Booking.status.in_(["Booked", "Attended", "Absent"])
        )).filter(ExaminationSlot.examiner_id == user_id)
        .group_by(ExaminationSlot.examination_id).all()
    }

    active_examinations = []
    examination_history = []

    for assignment in assignments:
        examination = assignment.examination

        start = examination.slot_creation_start
        end = examination.slot_creation_end

        # Do not show examinations before slot creation begins.
        if now < start:
            continue

        schedule = examination.schedule

        slot_count, booked_count = counts.get(examination.id, (0, 0))

        exam_data = {
            "id": examination.id,
            "course_name": examination.course.course_name,
            "course_code": examination.course.course_code,
            "examination_name": examination.examination_name,
            "examination_type": examination.examination_type,
            "duration": examination.duration,
            "maximum_marks": examination.maximum_marks,
            "examination_date": (
                schedule.examination_date.isoformat()
                if schedule else None
            ),
            "slot_creation_start": start.isoformat(),
            "slot_creation_end": end.isoformat(),
            "slot_booking_start": examination.slot_booking_start.isoformat(),
            "slot_booking_end": examination.slot_booking_end.isoformat(),
            "examination_status": examination.examination_status,
            "slot_count": slot_count,
            "booked_students": booked_count,
            "rubrics": [
                {
                    "id": rubric.id,
                    "criterion_name": rubric.criterion_name,
                    "maximum_marks": rubric.maximum_marks,
                    "weightage": rubric.weightage,
                    "description": rubric.description or ""
                }
                for rubric in examination.rubrics
            ]
        }

        # Active only when BOTH conditions are satisfied.
        if (
            examination.examination_status == "Slot Creation"
            and now <= end
        ):
            active_examinations.append(exam_data)

        # Move to history after the slot-creation period ends.
        elif now > end:
            examination_history.append(exam_data)

    return jsonify({
        "status": "success",
        "examinations": active_examinations,
        "examination_history": examination_history
    }), 200



@examiner_bp.route("/slots", methods=["GET"])
@role_required("Examiner")
def get_my_slots():
    slots = ExaminationSlot.query.filter_by(
        examiner_id=examiner_id()
    ).order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).all()

    now = datetime.now()
    changed = False

    # Automatically mark slots as completed after their end time.
    for slot in slots:
        slot_end = datetime.combine(
            slot.date,
            slot.end_time
        )

        if (
            slot.status not in ["Deleted", "Cancelled", "Completed"]
            and now >= slot_end
        ):
            slot.status = "Completed"
            changed = True

    if changed:
        db.session.commit()

    active_slots = [
        slot for slot in slots
        if slot.status not in ["Completed", "Deleted", "Cancelled"]
    ]

    history_slots = [
        slot for slot in slots
        if slot.status in ["Completed", "Deleted", "Cancelled"]
    ]

    return jsonify({
        "status": "success",
        "slots": [
            slot_to_dict(slot)
            for slot in active_slots
        ],
        "slot_history": [
            slot_to_dict(slot)
            for slot in history_slots
        ]
    }), 200


@examiner_bp.route("/slots", methods=["POST"])
@role_required("Examiner")
def create_slot():
    data = request.get_json(silent=True) or {}
    user_id = examiner_id()

    try:
        examination_id = int(data.get("examination_id"))
    except (TypeError, ValueError):
        return jsonify({"message": "Select an examination"}), 400

    examination = assigned_examination(examination_id, user_id)

    if not examination:
        return jsonify({"message": "You are not assigned to this examination"}), 403
    
    if examination.examination_status != "Slot Creation":
        return jsonify({
        "message": "This examination is not open for slot creation"
    }), 409
    if not slot_creation_is_open(examination):
        return jsonify({"message": "Slot creation is not open"}), 409

    schedule = examination.schedule
    if not schedule or not schedule.examination_date:
        return jsonify({
            "message": "Admin must set the examination date before slots can be created"
        }), 409

    values, error = parse_slot_values(data,examination=examination)
    if error:
        return jsonify({"message": error}), 400

    if schedule.examination_date < date.today():
        return jsonify({"message": "The examination date has already passed"}), 400

    # Slot must start in the future
    slot_start = datetime.combine(
        schedule.examination_date,
        values["start_time"]
    )

    if slot_start <= datetime.now():
        return jsonify({
            "message": "Slot must start in the future"
        }), 400

    # Slot must start after the booking period ends
    if slot_start <= examination.slot_booking_end:
        return jsonify({
            "message": "Slot must start after the booking period ends"
        }), 400

    if examiner_has_overlap(
        user_id,
        schedule.examination_date,
        values["start_time"],
        values["end_time"]
    ):
        return jsonify({"message": "Already You have a slot on that period"}), 409

    slot = ExaminationSlot(
        examination_id=examination.id,
        examiner_id=user_id,
        date=schedule.examination_date,
        start_time=values["start_time"],
        end_time=values["end_time"],
        maximum_student_capacity=values["capacity"],
        available_seats=values["capacity"],
        status="Available",
        meeting_link=values["meeting_link"]
    )

    db.session.add(slot)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Slot created successfully",
        "slot": slot_to_dict(slot)
    }), 201


@examiner_bp.route("/slots/<int:slot_id>", methods=["PUT"])
@role_required("Examiner")
def update_slot(slot_id):
    user_id = examiner_id()
    slot = ExaminationSlot.query.filter_by(
        id=slot_id,
        examiner_id=user_id
    ).first()

    if not slot:
        return jsonify({"message": "Slot not found"}), 404

    examination = assigned_examination(slot.examination_id, user_id)

    if not examination:
        return jsonify({"message": "You are not assigned to this examination"}), 403

    if slot.status in ["Cancelled", "Completed"]:
        return jsonify({"message": "This slot cannot be edited"}), 409

    if booking_has_started(examination):
        return jsonify({"message": "Slots cannot be edited after student booking begins"}), 409

    if slot_booking_count(slot.id) > 0:
        return jsonify({"message": "A slot with bookings cannot be edited"}), 409

    values, error = parse_slot_values(
    request.get_json(silent=True) or {},
    slot,
    examination)
    if error:
        return jsonify({"message": error}), 400

    schedule = examination.schedule
    if not schedule or not schedule.examination_date:
        return jsonify({"message": "Admin has not set the examination date"}), 409
    
    # Slot must start in the future
    slot_start = datetime.combine(
        schedule.examination_date,
        values["start_time"]
    )

    if slot_start <= datetime.now():
        return jsonify({
            "message": "Slot must start in the future"
        }), 400

    # Slot must start after the booking period ends
    if slot_start <= examination.slot_booking_end:
        return jsonify({
            "message": "Slot must start after the booking period ends"
        }), 400


    if examiner_has_overlap(
        user_id,
        schedule.examination_date,
        values["start_time"],
        values["end_time"],
        exclude_id=slot.id
    ):
        return jsonify({"message": "This time overlaps with another slot assigned to you"}), 409

    slot.date = schedule.examination_date
    slot.start_time = values["start_time"]
    slot.end_time = values["end_time"]
    slot.maximum_student_capacity = values["capacity"]
    slot.meeting_link = values["meeting_link"]
    update_slot_status(slot)

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Slot updated successfully",
        "slot": slot_to_dict(slot)
    }), 200


@examiner_bp.route("/slots/<int:slot_id>", methods=["DELETE"])
@role_required("Examiner")
def delete_slot(slot_id):
    user_id = examiner_id()
    slot = ExaminationSlot.query.filter_by(
        id=slot_id,
        examiner_id=user_id
    ).first()

    if not slot:
        return jsonify({"message": "Slot not found"}), 404

    examination = assigned_examination(slot.examination_id, user_id)
    if slot.status in ["Cancelled", "Completed", "Deleted"]:
        return jsonify({
        "message": "This slot cannot be deleted"
    }), 409

    if not examination:
        return jsonify({"message": "You are not assigned to this examination"}), 403

    if booking_has_started(examination):
        return jsonify({"message": "Slots cannot be removed after student booking begins"}), 409

    if Booking.query.filter_by(slot_id=slot.id).first():
        return jsonify({"message": "This slot has booking history and cannot be deleted"}), 409

    db.session.delete(slot)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Slot deleted successfully"
    }), 200




@examiner_bp.route("/slots/<int:slot_id>/cancel", methods=["POST"])
@role_required("Examiner")
def cancel_slot(slot_id):
    user_id = examiner_id()

    slot = ExaminationSlot.query.filter_by(
        id=slot_id,
        examiner_id=user_id
    ).first()

    if not slot:
        return jsonify({"message": "Slot not found"}), 404

    examination = assigned_examination(slot.examination_id, user_id)

    if not examination:
        return jsonify({
            "message": "You are not assigned to this examination"
        }), 403

    if slot.status in ["Cancelled", "Completed", "Deleted"]:
        return jsonify({
            "message": "This slot cannot be cancelled"
        }), 409

    if booking_has_started(examination):
        return jsonify({
            "message": "Slots cannot be cancelled after student booking begins"
        }), 409

    if Booking.query.filter_by(slot_id=slot.id).first():
        return jsonify({
            "message": "A slot with booking history cannot be cancelled"
        }), 409

    slot.status = "Cancelled"
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Slot cancelled successfully"
    }), 200


@examiner_bp.route("/bookings", methods=["GET"])
@role_required("Examiner")
def get_my_bookings():

    user_id = examiner_id()

    # Update expired bookings before checking cache
    finalize_expired_bookings()

    cache_key = f"examiner:{user_id}:bookings"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    bookings = Booking.query.join(
        ExaminationSlot
    ).filter(
        ExaminationSlot.examiner_id == user_id
    ).order_by(
        ExaminationSlot.date.desc(),
        ExaminationSlot.start_time.asc()
    ).all()

    response_data = {
        "status": "success",
        "bookings": [
            booking_to_dict(booking)
            for booking in bookings
        ]
    }

    set_cache(cache_key, response_data, timeout=120)

    return jsonify(response_data), 200



@examiner_bp.route("/evaluations/pending", methods=["GET"])
@role_required("Examiner")
def get_pending_evaluations():

    user_id = examiner_id()

    # Update expired bookings before checking cache
    finalize_expired_bookings()

    cache_key = f"examiner:{user_id}:evaluations:pending"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    bookings = Booking.query.join(
        ExaminationSlot
    ).filter(
        ExaminationSlot.examiner_id == user_id,
        Booking.status == "Attended"
    ).order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).all()

    pending = [
        booking_to_dict(booking)
        for booking in bookings
        if booking.evaluation is None
    ]

    response_data = {
        "status": "success",
        "pending_evaluations": pending
    }

    set_cache(cache_key, response_data, timeout=120)

    return jsonify(response_data), 200



@examiner_bp.route("/evaluations", methods=["POST"])
@role_required("Examiner")
def submit_evaluation():
    data = request.get_json(silent=True) or {}
    user_id = examiner_id()

    try:
        booking_id = int(data.get("booking_id"))
    except (TypeError, ValueError):
        return jsonify({"message": "A valid booking is required"}), 400

    booking = Booking.query.join(
        ExaminationSlot
    ).filter(
        Booking.id == booking_id,
        ExaminationSlot.examiner_id == user_id
    ).first()

    if not booking:
        return jsonify({"message": "Booking not found for your slots"}), 404

    if booking.status != "Attended":
        return jsonify({"message": "Only active bookings can be evaluated"}), 409

    if booking.evaluation:
        return jsonify({"message": "This student has already been evaluated"}), 409

    slot = booking.slot
    criteria_data = data.get("criteria")
    if not isinstance(criteria_data, list) or not criteria_data:
        return jsonify({"message": "Enter marks for each rubric criterion"}), 400

    rubrics = {
        rubric.id: rubric
        for rubric in slot.examination.rubrics
    }

    submitted_ids = set()
    criterion_marks = []
    weighted_total = 0

    for item in criteria_data:
        if not isinstance(item, dict):
            return jsonify({"message": "Invalid criterion data"}), 400

        try:
            rubric_id = int(item.get("rubric_id"))
            marks = float(item.get("marks_awarded"))
        except (TypeError, ValueError):
            return jsonify({"message": "Enter valid marks for every criterion"}), 400

        rubric = rubrics.get(rubric_id)

        if not rubric or rubric_id in submitted_ids:
            return jsonify({"message": "Invalid or duplicate rubric criterion"}), 400

        if marks < 0 or marks > rubric.maximum_marks:
            return jsonify({
                "message": f"Marks for {rubric.criterion_name} must be between 0 and {rubric.maximum_marks}"
            }), 400

        submitted_ids.add(rubric_id)
        criterion_marks.append((rubric_id, marks))
        weighted_total += (
            (marks / rubric.maximum_marks)
            * (rubric.weightage / 100)
            * slot.examination.maximum_marks
        )

    if submitted_ids != set(rubrics.keys()):
        return jsonify({"message": "Marks are required for every rubric criterion"}), 400

    remarks = (data.get("remarks") or "").strip()

    evaluation = Evaluation(
        booking_id=booking.id,
        examiner_id=user_id,
        total_marks=round(weighted_total, 2),
        remarks=remarks,
        status="Evaluated"
    )

    db.session.add(evaluation)
    db.session.flush()

    for rubric_id, marks in criterion_marks:
        db.session.add(EvaluationCriterion(
            evaluation_id=evaluation.id,
            rubric_id=rubric_id,
            marks_awarded=marks
        ))

    db.session.commit()
    clear_examiner_cache(user_id)
    return jsonify({
        "status": "success",
        "message": "Evaluation submitted successfully",
        "evaluation": {
            "id": evaluation.id,
            "booking_id": booking.id,
            "total_marks": evaluation.total_marks,
            "maximum_marks": slot.examination.maximum_marks,
            "remarks": evaluation.remarks
        }
    }), 201


@examiner_bp.route("/evaluations/history", methods=["GET"])
@role_required("Examiner")
def evaluation_history():

    user_id = examiner_id()

    cache_key = f"examiner:{user_id}:evaluations:history"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    evaluations = Evaluation.query.filter_by(
        examiner_id=user_id
    ).order_by(
        Evaluation.evaluation_date.desc()
    ).all()

    result = []

    for evaluation in evaluations:
        booking = evaluation.booking
        slot = booking.slot

        result.append({
            "id": evaluation.id,
            "booking_id": booking.id,
            "student_name": booking.student.name,
            "roll_number": (
                booking.student.student_profile.roll_number
                if booking.student.student_profile else ""
            ),
            "examination_name": slot.examination.examination_name,
            "course_name": slot.examination.course.course_name,
            "date": slot.date.isoformat(),
            "total_marks": evaluation.total_marks,
            "maximum_marks": slot.examination.maximum_marks,
            "remarks": evaluation.remarks or "",
            "evaluation_date": evaluation.evaluation_date.isoformat(),
            "criteria": [
                {
                    "criterion_name": item.rubric.criterion_name,
                    "marks_awarded": item.marks_awarded,
                    "maximum_marks": item.rubric.maximum_marks
                }
                for item in evaluation.criteria
            ]
        })

    response_data = {
        "status": "success",
        "history": result
    }

    set_cache(cache_key, response_data, timeout=300)

    return jsonify(response_data), 200



@examiner_bp.route("/examinations/<int:examination_id>/complete", methods=["POST"])
@role_required("Examiner")
def complete_examination(examination_id):
    user_id = examiner_id()

    examination = assigned_examination(examination_id, user_id)

    if not examination:
        return jsonify({
            "message": "Examination not found in your assignments"
        }), 404

    finalize_expired_bookings(examination_id)

    slots = ExaminationSlot.query.filter_by(
        examination_id=examination_id
    ).all()

    if not slots:
        return jsonify({
            "message": "Create examination slots before completing the examination"
        }), 409

    now = datetime.now()

    # Check whether any non-cancelled slot is still ongoing or upcoming.
    active_slots = [
        slot for slot in slots
        if slot.status != "Cancelled"
    ]

    for slot in active_slots:
        slot_end = datetime.combine(
            slot.date,
            slot.end_time
        )

        if now < slot_end:
            return jsonify({
                "message": "Cannot complete the examination. All examination slots must end first."
            }), 409

    bookings = Booking.query.join(
        ExaminationSlot
    ).filter(
        ExaminationSlot.examination_id == examination_id,
        Booking.status == "Attended"
    ).all()

    pending = [
        booking for booking in bookings
        if booking.evaluation is None
    ]

    if pending:
        return jsonify({
            "message": f"{len(pending)} student evaluation(s) are still pending"
        }), 409

    examination.examination_status = "Completed"

    for slot in active_slots:
        slot.status = "Completed"

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Examination marked as completed"
    }), 200


