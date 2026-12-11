
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, selectinload
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import (
    Course,
    User,
    Role,
    ExaminerProfile,
    StudentProfile,
    Examination,
    ExaminationRubric,
    ExaminationExaminer,
    ExaminationSlot,
    Booking,
    Evaluation,
    EvaluationCriterion,
    BookingHistory,
    ExaminationSchedule,
)   

from routes.decorators import role_required
from datetime import datetime, date, time, timedelta
from sqlalchemy import func, distinct
from werkzeug.security import generate_password_hash
from io import BytesIO
from flask import send_file
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from services.cache_service import (
    get_cache,
    set_cache,
    clear_cache_pattern
)



admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)


def clear_examination_cache():
    clear_cache_pattern("admin:examinations:*")

def clear_schedule_cache():
    clear_cache_pattern("admin:schedules:*")


# GET - Admin dashboard statistics
@admin_bp.route("/dashboard/stats", methods=["GET"])
@role_required("Admin")
def get_dashboard_stats():

    total_courses = Course.query.count()

    total_students = (
        User.query
        .join(Role)
        .filter(Role.name == "Student")
        .count()
    )

    total_examiners = (
        User.query
        .join(Role)
        .filter(Role.name == "Examiner")
        .count()
    )

    total_examinations = Examination.query.count()

    total_bookings = Booking.query.count()

    completed_examinations = Examination.query.filter_by(
        examination_status="Completed"
    ).count()

    pending_evaluations = (
        Booking.query
        .outerjoin(
            Evaluation,
            Evaluation.booking_id == Booking.id
        )
        .filter(
            Booking.status == "Booked",
            Evaluation.id.is_(None)
        )
        .count()
    )

    published_results = Evaluation.query.filter_by(
        status="Published"
    ).count()

    return jsonify({
        "status": "success",
        "stats": {
            "total_courses": total_courses,
            "total_students": total_students,
            "total_examiners": total_examiners,
            "total_examinations": total_examinations,
            "total_bookings": total_bookings,
            "completed_examinations": completed_examinations,
            "pending_evaluations": pending_evaluations,
            "published_results": published_results
        }
    }), 200

# GET - Admin dashboard examination tables
@admin_bp.route("/dashboard/overview", methods=["GET"])
@role_required("Admin")
def get_dashboard_overview():

    now = datetime.now()
    today = date.today()

    upcoming_examinations = []
    booking_period_examinations = []
    pending_evaluations = []

    examinations = Examination.query.options(
        joinedload(Examination.schedule),
        joinedload(Examination.course),
        selectinload(Examination.slots)
        .selectinload(ExaminationSlot.bookings)
        .joinedload(Booking.evaluation)
    ).all()

    for exam in examinations:

       
        if not exam.schedule:
            continue

        exam_date = exam.schedule.examination_date

        
        active_slots = [
            slot for slot in exam.slots
            if slot.status not in ["Cancelled", "Deleted"]
        ]

        total_capacity = sum(
            slot.maximum_student_capacity
            for slot in active_slots
        )

        total_bookings = sum(
            1
            for slot in active_slots
            for booking in slot.bookings
            if booking.status != "Cancelled"
        )

        time_from = (
            min(slot.start_time for slot in active_slots).strftime("%H:%M")
            if active_slots else ""
        )

        time_to = (
            max(slot.end_time for slot in active_slots).strftime("%H:%M")
            if active_slots else ""
        )

        exam_info = {
            "id": exam.id,
            "examination_name": exam.examination_name,
            "course_name": exam.course.course_name,
            "date": exam_date.isoformat(),
            "time_from": time_from,
            "time_to": time_to,
            "bookings": total_bookings,
            "capacity": total_capacity
        }

   
        if (
            exam.examination_status != "Draft"
            and exam.slot_booking_start <= now
            and now <= exam.slot_booking_end
        ):
            booking_period_examinations.append(exam_info)

        if (
            exam.slot_booking_start <= now
            and now <= exam.slot_booking_end
        ):
            booking_period_examinations.append(exam_info)


        attended_bookings = [
            booking
            for slot in active_slots
            for booking in slot.bookings
            if booking.status == "Attended"
        ]

        evaluated_count = sum(
            1 for booking in attended_bookings
            if booking.evaluation is not None
        )

        pending_count = len(attended_bookings) - evaluated_count

        if pending_count > 0:
            pending_evaluations.append({
                "id": exam.id,
                "examination_name": exam.examination_name,
                "course_name": exam.course.course_name,
                "total_attended": len(attended_bookings),
                "evaluated": evaluated_count,
                "pending": pending_count
            })

    return jsonify({
        "status": "success",
        "upcoming_examinations": upcoming_examinations,
        "booking_period_examinations": booking_period_examinations,
        "pending_evaluations": pending_evaluations
    }), 200

def get_monthly_report_data(current_month=False):
    today = date.today()
    

    if current_month:
        start_date = today.replace(day=1)
        end_date = today + timedelta(days=1)
    else:
        first_day_this_month = today.replace(day=1)
        last_day_previous_month = first_day_this_month - timedelta(days=1)

        start_date = last_day_previous_month.replace(day=1)
        end_date = first_day_this_month

    start_datetime = datetime.combine(start_date, time.min)
    end_datetime = datetime.combine(end_date, time.min)


    examinations_conducted = (
        db.session.query(func.count(distinct(Examination.id)))
        .join(ExaminationSlot)
        .filter(
            ExaminationSlot.date >= start_date,
            ExaminationSlot.date < end_date,
            ExaminationSlot.status == "Completed"
        )
        .scalar() or 0
    )

    # Bookings during the reporting month
    bookings = (
        Booking.query
        .join(ExaminationSlot)
        .filter(
            ExaminationSlot.date >= start_date,
            ExaminationSlot.date < end_date
        )
        .all()
    )

    completed_bookings = sum(
        1 for booking in bookings
        if booking.status == "Attended"
    )

    # Evaluations completed during the reporting month
    evaluations = (
        Evaluation.query
        .join(Booking)
        .join(ExaminationSlot)
        .filter(
            ExaminationSlot.date >= start_date,
            ExaminationSlot.date < end_date,
            Evaluation.status.in_(["Evaluated", "Published"]),
            Evaluation.evaluation_date >= start_datetime,
            Evaluation.evaluation_date < end_datetime
        )
        .all()
    )

    students_evaluated = len({
        evaluation.booking.student_id
        for evaluation in evaluations
    })

    evaluated_booking_ids = {
        evaluation.booking_id
        for evaluation in evaluations
    }

    pending_evaluations = sum(
        1 for booking in bookings
        if booking.status == "Attended"
        and booking.id not in evaluated_booking_ids
    )

    # Examiner activity
    examiner_counts = {}

    for evaluation in evaluations:
        examiner = evaluation.examiner

        if examiner:
            examiner_counts[examiner.name] = (
                examiner_counts.get(examiner.name, 0) + 1
            )

    top_examiners = [
        {
            "name": name,
            "evaluations": count
        }
        for name, count in sorted(
            examiner_counts.items(),
            key=lambda item: item[1],
            reverse=True
        )[:5]
    ]

    return {
        "period": start_date.strftime("%B %Y"),
        "start_date": start_date.isoformat(),
        "end_date": (end_date - timedelta(days=1)).isoformat(),
        "examinations_conducted": examinations_conducted,
        "students_evaluated": students_evaluated,
        "completed_bookings": completed_bookings,
        "pending_evaluations": pending_evaluations,
        "top_examiners": top_examiners
    }

@admin_bp.route("/reports/current", methods=["GET"])
@role_required("Admin")
def get_current_report():
    report = get_monthly_report_data(current_month=True)

    return jsonify({
        "status": "success",
        "report": report
    }), 200


@admin_bp.route("/reports/current/download", methods=["GET"])
@role_required("Admin")
def download_current_report():
    report = get_monthly_report_data(current_month=True)

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    styles["Title"].alignment = 1
    styles["Title"].textColor = colors.HexColor("#702632")

    content = []

    content.append(
        Paragraph("Monthly Examination Report", styles["Title"])
    )

    content.append(Spacer(1, 6))

    period_style = styles["Normal"]
    period_style.alignment = 1

    content.append(
        Paragraph(
            f"<b>Reporting Period:</b> {report['period']}",
            period_style
        )
    )

    content.append(Spacer(1, 25))

    # Statistics table
    report_data = [
        ["Metric", "Count"],
        ["Examinations Conducted", report["examinations_conducted"]],
        ["Students Evaluated", report["students_evaluated"]],
        ["Completed Bookings", report["completed_bookings"]],
        ["Pending Evaluations", report["pending_evaluations"]]
    ]

    statistics_table = Table(
        report_data,
        colWidths=[350, 150],
        hAlign="CENTER"
    )

    table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#702632")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]

    statistics_table.setStyle(TableStyle(table_style))
    content.append(statistics_table)

    content.append(Spacer(1, 30))

    content.append(
        Paragraph("Most Active Examiners", styles["Heading2"])
    )

    # Examiner table
    examiner_data = [["Examiner", "Evaluations"]]

    for examiner in report["top_examiners"]:
        examiner_data.append([
            examiner["name"],
            examiner["evaluations"]
        ])

    if len(examiner_data) == 1:
        examiner_data.append(["No evaluations", 0])

    examiner_table = Table(
        examiner_data,
        colWidths=[350, 150],
        hAlign="CENTER"
    )

    examiner_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#702632")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    content.append(examiner_table)

    content.append(Spacer(1, 35))

    footer_style = styles["Normal"]
    footer_style.alignment = 1
    footer_style.fontSize = 8
    footer_style.textColor = colors.grey

    content.append(
        Paragraph(
            f"Generated on {datetime.now().strftime('%d-%m-%Y %I:%M %p')} | Examination Management Portal",
            footer_style
        )
    )

    document.build(content)
    buffer.seek(0)

    filename = (
        f"examination_report_{report['start_date'][:7]}.pdf"
    )

    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename
    )


# GET - View all courses
@admin_bp.route("/courses", methods=["GET"])
@role_required("Admin")
def get_courses():

    courses = Course.query.order_by(Course.id.desc()).all()

    course_list = []

    for course in courses:
        course_list.append({
            "id": course.id,
            "course_code": course.course_code,
            "course_name": course.course_name,
            "description": course.description,
            "status": course.status
        })

    return jsonify({
        "status": "success",
        "courses": course_list
    }), 200


# POST - Create a course
@admin_bp.route("/courses", methods=["POST"])
@role_required("Admin")
def create_course():

    data = request.get_json(silent=True) or {}

    course_code = data.get("course_code", "").strip()
    course_name = data.get("course_name", "").strip()
    description = data.get("description", "").strip()

    if not course_code or not course_name:
        return jsonify({
            "status": "error",
            "message": "Course code and course name are required"
        }), 400

    existing_course = Course.query.filter_by(
        course_code=course_code
    ).first()

    if existing_course:
        return jsonify({
            "status": "error",
            "message": "Course code already exists"
        }), 409

    course = Course(
        course_code=course_code,
        course_name=course_name,
        description=description,
        status="Active"
    )

    db.session.add(course)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to create course"
        }), 409

    return jsonify({
        "status": "success",
        "message": "Course created successfully",
        "course_id": course.id
    }), 201


# PUT - Update a course
@admin_bp.route("/courses/<int:course_id>", methods=["PUT"])
@role_required("Admin")
def update_course(course_id):

    course = db.session.get(Course, course_id)

    if not course:
        return jsonify({
            "status": "error",
            "message": "Course not found"
        }), 404

    data = request.get_json(silent=True) or {}

    course_code = data.get(
        "course_code", course.course_code
    ).strip()

    course_name = data.get(
        "course_name", course.course_name
    ).strip()

    description = data.get(
        "description", course.description or ""
    ).strip()

    status = data.get("status", course.status).strip()

    if not course_code or not course_name:
        return jsonify({
            "status": "error",
            "message": "Course code and course name are required"
        }), 400

    if status not in ["Active", "Inactive"]:
        return jsonify({
            "status": "error",
            "message": "Invalid course status"
        }), 400

    existing_course = Course.query.filter(
        Course.course_code == course_code,
        Course.id != course_id
    ).first()

    if existing_course:
        return jsonify({
            "status": "error",
            "message": "Course code already exists"
        }), 409

    course.course_code = course_code
    course.course_name = course_name
    course.description = description
    course.status = status

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to update course"
        }), 409

    return jsonify({
        "status": "success",
        "message": "Course updated successfully"
    }), 200


# DELETE - Delete a course
@admin_bp.route("/courses/<int:course_id>", methods=["DELETE"])
@role_required("Admin")
def delete_course(course_id):

    course = db.session.get(Course, course_id)

    if not course:
        return jsonify({
            "status": "error",
            "message": "Course not found"
        }), 404

    # Prevent deletion if examinations are linked
    if course.examinations:
        return jsonify({
            "status": "error",
            "message": "Cannot delete a course with examinations"
        }), 409

    db.session.delete(course)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Course deleted successfully"
    }), 200


def get_cancellation_source(booking):
    if booking.status != "Cancelled":
        return None

    history = (
        BookingHistory.query
        .filter_by(booking_id=booking.id)
        .filter(
            BookingHistory.action.in_([
                "Cancelled by Admin",
                "Cancelled by Student",
                "Slot Cancelled",
                "Booking Cancelled"
            ])
        )
        .order_by(BookingHistory.changed_at.desc())
        .first()
    )

    if not history:
        return None

    if history.action in ["Cancelled by Admin", "Slot Cancelled"]:
        return "Admin"

    if history.action == "Cancelled by Student":
        return "Student"

    if history.changed_by == booking.student_id:
        return "Student"

    if history.changed_by is not None:
        return "Admin"

    return None


# GET - List all registered students
@admin_bp.route("/students", methods=["GET"])
@role_required("Admin")
def get_students():

    students = (
        User.query
        .join(StudentProfile)
        .join(Role)
        .filter(Role.name == "Student")
        .order_by(User.name.asc())
        .all()
    )

    student_list = []

    for student in students:
        profile = student.student_profile

        student_list.append({
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "roll_number": profile.roll_number,
            "department": profile.department,
            "is_active": student.is_active,
            "created_at": (
                student.created_at.isoformat()
                if student.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "students": student_list
    }), 200


# GET - View one student's profile
@admin_bp.route("/students/<int:student_id>", methods=["GET"])
@role_required("Admin")
def get_student(student_id):

    student = (
        User.query
        .join(StudentProfile)
        .join(Role)
        .filter(
            User.id == student_id,
            Role.name == "Student"
        )
        .first()
    )

    if not student:
        return jsonify({
            "status": "error",
            "message": "Student not found"
        }), 404

    profile = student.student_profile

    return jsonify({
        "status": "success",
        "student": {
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "roll_number": profile.roll_number,
            "department": profile.department,
            "is_active": student.is_active,
            "created_at": (
                student.created_at.isoformat()
                if student.created_at else None
            )
        }
    }), 200

@admin_bp.route("/students/<int:student_id>/status", methods=["PUT"])
@role_required("Admin")
def update_student_status(student_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("is_active"), bool):
        return jsonify(message="is_active must be true or false"), 400

    student = (User.query.join(Role)
               .filter(User.id == student_id, Role.name == "Student").first())
    if student is None:
        return jsonify(message="Student not found"), 404

    student.is_active = data["is_active"]
    db.session.commit()
    return jsonify(is_active=student.is_active)


# Examiner Things starts here 

# List of peoples
@admin_bp.route("/examiners", methods=["GET"])
@role_required("Admin")
def get_examiners():

    examiners = (
        User.query
        .join(ExaminerProfile)
        .join(Role)
        .filter(Role.name == "Examiner")
        .order_by(User.id.desc())
        .all()
    )

    examiner_list = []

    for examiner in examiners:
        examiner_list.append({
            "id": examiner.id,
            "name": examiner.name,
            "email": examiner.email,
            "contact_details": examiner.examiner_profile.contact_details,
            "department": examiner.examiner_profile.department,
            "status": examiner.examiner_profile.status,
            "is_active": examiner.is_active
        })

    return jsonify({
        "status": "success",
        "examiners": examiner_list
    }), 200




# POST - Create an examiner
@admin_bp.route("/examiners", methods=["POST"])
@role_required("Admin")
def create_examiner():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    contact_details = data.get("contact_details", "").strip()
    department = data.get("department", "").strip()

    if not all([name, email, password, department]):
        return jsonify({
            "status": "error",
            "message": "Name, email, password and department are required"
        }), 400

    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Admin Password must contain least 8 characters"
        }), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "status": "error",
            "message": "You forgot This Email already given to someone"
        }), 409

    examiner_role = Role.query.filter_by(name="Examiner").first()

    if not examiner_role:
        return jsonify({
            "status": "error",
            "message": "Examiner role not found"
        }), 500

    examiner = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role_id=examiner_role.id,
        is_active=True
    )

    profile = ExaminerProfile(
        user=examiner,
        contact_details=contact_details,
        department=department,
        status="Active"
    )

    try:
        db.session.add(examiner)
        db.session.add(profile)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to create examiner. Email may already exist."
        }), 409

    return jsonify({
        "status": "success",
        "message": "Examiner created successfully",
        "examiner_id": examiner.id
    }), 201


# View once examiner
@admin_bp.route("/examiners/<int:examiner_id>", methods=["GET"])
@role_required("Admin")
def get_examiner(examiner_id):

    examiner = (
        User.query
        .join(ExaminerProfile)
        .join(Role)
        .filter(
            User.id == examiner_id,
            Role.name == "Examiner"
        )
        .first()
    )

    if not examiner:
        return jsonify({
            "status": "error",
            "message": "Examiner not found"
        }), 404

    return jsonify({
        "status": "success",
        "examiner": {
            "id": examiner.id,
            "name": examiner.name,
            "email": examiner.email,
            "contact_details": examiner.examiner_profile.contact_details,
            "department": examiner.examiner_profile.department,
            "status": examiner.examiner_profile.status,
            "is_active": examiner.is_active
        }
    }), 200


# PUT - Status toggle
@admin_bp.route("/examiners/<int:examiner_id>/status", methods=["PUT"])
@role_required("Admin")
def update_examiner_status(examiner_id):

    examiner = (
        User.query
        .join(ExaminerProfile)
        .join(Role)
        .filter(
            User.id == examiner_id,
            Role.name == "Examiner"
        )
        .first()
    )

    if not examiner:
        return jsonify({
            "status": "error",
            "message": "Examiner not found"
        }), 404

    data = request.get_json(silent=True) or {}
    is_active = data.get("is_active")

    if not isinstance(is_active, bool):
        return jsonify({
            "status": "error",
            "message": "is_active must be true or false"
        }), 400

    examiner.is_active = is_active
    examiner.examiner_profile.status = (
        "Active" if is_active else "Inactive"
    )

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Examiner status updated successfully",
        "is_active": examiner.is_active
    }), 200


# DELETE - Delete an examiner
@admin_bp.route("/examiners/<int:examiner_id>", methods=["DELETE"])
@role_required("Admin")
def delete_examiner(examiner_id):

    examiner = (
        User.query
        .join(ExaminerProfile)
        .join(Role)
        .filter(
            User.id == examiner_id,
            Role.name == "Examiner"
        )
        .first()
    )

    if not examiner:
        return jsonify({
            "status": "error",
            "message": "Examiner not found"
        }), 404

    # Check assigned examination slots
    has_slots = ExaminationSlot.query.filter_by(
        examiner_id=examiner_id
    ).first()

    # Check evaluation history
    has_evaluations = Evaluation.query.filter_by(
        examiner_id=examiner_id
    ).first()

    if has_slots or has_evaluations:
        return jsonify({
            "status": "error",
            "message": "Cannot delete examiner because examination records exist. Deactivate the account instead."
        }), 409

    try:
        db.session.delete(examiner)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Cannot delete examiner because related records exist."
        }), 409

    return jsonify({
        "status": "success",
        "message": "Examiner deleted successfully"
    }), 200


# Examination Management Starts here

from datetime import datetime


EXAMINATION_TYPES = [
    "Viva",
    "Practical",
    "Project Demo",
    "Assessment"
]

EXAMINATION_STATUSES = [
    "Draft",
    "Slot Creation",
    "Booking Open",
    "Closed",
    "Completed"
]

def validate_examination_extras(data, maximum_marks):
    examiner_ids = data.get("examiner_ids", [])
    rubrics = data.get("rubrics", [])

    if not isinstance(examiner_ids, list) or not examiner_ids:
        return None, None, "Assign at least one examiner"

    if not isinstance(rubrics, list) or not rubrics:
        return None, None, "Add at least one rubric criterion"

    try:
        examiner_ids = [int(value) for value in examiner_ids]
    except (ValueError, TypeError):
        return None, None, "Invalid examiner IDs"

    if len(examiner_ids) != len(set(examiner_ids)):
        return None, None, "Duplicate examiner assignments"

    examiners = (
        User.query
        .join(Role)
        .filter(
            User.id.in_(examiner_ids),
            Role.name == "Examiner",
            User.is_active.is_(True)
        )
        .all()
    )

    if len(examiners) != len(examiner_ids):
        return None, None, "One or more examiners are invalid or inactive"

    total_marks = 0
    total_weightage = 0

    for rubric in rubrics:
        if not isinstance(rubric, dict):
            return None, None, "Invalid rubric data"

        name = rubric.get("criterion_name", "").strip()

        try:
            marks = float(rubric["maximum_marks"])
            weightage = float(rubric["weightage"])
        except (KeyError, ValueError, TypeError):
            return None, None, "Invalid rubric marks or weightage"

        if not name or marks <= 0 or weightage <= 0:
            return None, None, "Rubric fields must contain positive values"

        total_marks += marks
        total_weightage += weightage

    if abs(total_marks - maximum_marks) > 0.001:
        return None, None, "Rubric marks must equal examination maximum marks"

    if abs(total_weightage - 100) > 0.001:
        return None, None, "Rubric weightages must total 100%"

    return examiner_ids, rubrics, None


def get_examination_phase(examination):
    now = datetime.now()

    if examination.examination_status == "Draft":
        return "Draft"

    if now < examination.slot_creation_start:
        return "Pre-Slot Creation"

    if now < examination.slot_creation_end:
        return "Slot Creation"

    if now < examination.slot_booking_start:
        return "Between Phases"

    if now < examination.slot_booking_end:
        return "Booking Period"

    return "Slot History"



def examination_to_dict(examination):
    return {
        "id": examination.id,
        "course_id": examination.course_id,
        "course_name": examination.course.course_name,
        "course_code": examination.course.course_code,
        "examination_name": examination.examination_name,
        "examination_type": examination.examination_type,
        "duration": examination.duration,
        "maximum_marks": examination.maximum_marks,
        "examination_date": (
                examination.schedule.examination_date.isoformat()
                if examination.schedule else None
            ),
        "slot_creation_start": examination.slot_creation_start.isoformat(),
        "slot_creation_end": examination.slot_creation_end.isoformat(),
        "slot_booking_start": examination.slot_booking_start.isoformat(),
        "slot_booking_end": examination.slot_booking_end.isoformat(),

        "examination_status": examination.examination_status,
        "phase": get_examination_phase(examination),
        "examiners": [
            {
                "id": assignment.examiner.id,
                "name": assignment.examiner.name,
                "email": assignment.examiner.email
            }
            for assignment in examination.examiner_assignments
        ],

        "rubrics": [
            {
                "id": rubric.id,
                "criterion_name": rubric.criterion_name,
                "maximum_marks": rubric.maximum_marks,
                "weightage": rubric.weightage,
                "description": rubric.description
            }
            for rubric in examination.rubrics
        ]
    }




def parse_datetime(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))



@admin_bp.route("/examinations", methods=["GET"])
@role_required("Admin")
def get_examinations():

    cache_key = "admin:examinations:list"

    # Redis cache
    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    examinations = Examination.query.options(
        joinedload(Examination.course),
        joinedload(Examination.schedule),
        selectinload(Examination.examiner_assignments).joinedload(ExaminationExaminer.examiner),
        selectinload(Examination.rubrics)
    ).order_by(
        Examination.id.desc()
    ).all()

    examination_list = [
        examination_to_dict(exam)
        for exam in examinations
    ]
    active_examinations = [
        exam for exam in examination_list
        if exam["phase"] in [
            "Pre-Slot Creation",
            "Slot Creation",
            "Booking Period"
        ]
    ]

    draft_examinations = [
        exam for exam in examination_list
        if exam["phase"] == "Draft"
    ]

    slot_history = [
        exam for exam in examination_list
        if exam["phase"] == "Slot History"
    ]

    response_data = {
        "status": "success",
        "examinations": draft_examinations + active_examinations,
        "draft_examinations": draft_examinations,
        "active_examinations": active_examinations,
        "slot_history": slot_history
    }

    # 5 minutes
    set_cache(cache_key, response_data, timeout=300)

    return jsonify(response_data), 200






# POST - Create an examination
@admin_bp.route("/examinations", methods=["POST"])
@role_required("Admin")
def create_examination():

    data = request.get_json(silent=True) or {}

    required_fields = [
        "course_id",
        "examination_name",
        "examination_type",
        "duration",
        "maximum_marks",
        "examination_date",
        "slot_creation_start",
        "slot_creation_end",
        "slot_booking_start",
        "slot_booking_end"
    ]

    # Check required fields
    for field in required_fields:
        if data.get(field) in (None, ""):
            return jsonify({
                "status": "error",
                "message": f"{field} is required"
            }), 400

    # Convert and validate input
    try:
        course_id = int(data["course_id"])
        duration = int(data["duration"])
        maximum_marks = float(data["maximum_marks"])

        booking_start = parse_datetime(data["slot_booking_start"])
        booking_end = parse_datetime(data["slot_booking_end"])

        examination_date = datetime.strptime(
            data["examination_date"],
            "%Y-%m-%d"
        ).date()

        creation_start = parse_datetime(data["slot_creation_start"])
        creation_end = parse_datetime(data["slot_creation_end"])

    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "status": "error",
            "message": "Invalid examination data or date format"
        }), 400

    examination_name = data["examination_name"].strip()
    examination_type = data["examination_type"].strip()

    if not examination_name:
        return jsonify({
            "status": "error",
            "message": "Examination name cannot be empty"
        }), 400

    if examination_type not in EXAMINATION_TYPES:
        return jsonify({
            "status": "error",
            "message": "Invalid examination type"
        }), 400

    if duration <= 0 or maximum_marks <= 0:
        return jsonify({
            "status": "error",
            "message": "Duration and maximum marks must be positive"
        }), 400

    # Validate examination date
    if examination_date < date.today():
        return jsonify({
            "status": "error",
            "message": "Examination date cannot be in the past"
        }), 400

    # Validate slot creation time
    if creation_start >= creation_end:
        return jsonify({
            "status": "error",
            "message": "Slot-creation end must be after start"
        }), 400

    # Slot creation must finish before examination day
    if creation_end.date() > examination_date:
        return jsonify({
            "status": "error",
            "message": "Slot creation must finish before examination date"
        }), 400

    # Validate booking time
    if booking_start <= creation_end:
        return jsonify({
            "status": "error",
            "message": "Booking must start after slot creation ends"
        }), 400

    if booking_start >= booking_end:
        return jsonify({
            "status": "error",
            "message": "Booking end must be after booking start"
        }), 400

    # Booking must finish before examination day
    if booking_end.date() > examination_date:
        return jsonify({
            "status": "error",
            "message": "Booking must end before examination date"
        }), 400

    # Validate course
    course = db.session.get(Course, course_id)

    if not course:
        return jsonify({
            "status": "error",
            "message": "Course not found"
        }), 404

    if course.status != "Active":
        return jsonify({
            "status": "error",
            "message": "Cannot create an examination for an inactive course"
        }), 400

    try:

        examination = Examination(
            course_id=course_id,
            examination_name=examination_name,
            examination_type=examination_type,
            duration=duration,
            maximum_marks=maximum_marks,
            slot_creation_start=creation_start,
            slot_creation_end=creation_end,
            slot_booking_start=booking_start,
            slot_booking_end=booking_end,
            examination_status="Draft"
        )

        db.session.add(examination)
        db.session.flush()

        # Save the fixed examination date
        schedule = ExaminationSchedule(
            examination_id=examination.id,
            examination_date=examination_date
        )

        db.session.add(schedule)

        db.session.commit()
        clear_examination_cache()

        return jsonify({
            "status": "success",
            "message": "Examination created successfully as Draft",
            "examination_id": examination.id
        }), 201

    except Exception:
        db.session.rollback()
        raise





@admin_bp.route("/examinations/<int:examination_id>", methods=["GET"])
@role_required("Admin")
def get_examination(examination_id):

    cache_key = f"admin:examinations:{examination_id}"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    examination = db.session.get(Examination, examination_id)

    if not examination:
        return jsonify({
            "status": "error",
            "message": "Examination not found"
        }), 404

    response_data = {
        "status": "success",
        "examination": examination_to_dict(examination)
    }

    set_cache(cache_key, response_data, timeout=300)

    return jsonify(response_data), 200


# PUT - Update an examination

@admin_bp.route("/examinations/<int:examination_id>", methods=["PUT"])
@role_required("Admin")
def update_examination(examination_id):

    examination = db.session.get(Examination, examination_id)

    if not examination:
        return jsonify({
            "status": "error",
            "message": "Examination not found"
        }), 404

    data = request.get_json(silent=True) or {}
    now = datetime.now()

    try:

        course_id = int(data.get(
            "course_id", examination.course_id
        ))

        examination_name = str(data.get(
            "examination_name", examination.examination_name
        )).strip()

        examination_type = str(data.get(
            "examination_type", examination.examination_type
        )).strip()

        duration = int(data.get(
            "duration", examination.duration
        ))

        maximum_marks = float(data.get(
            "maximum_marks", examination.maximum_marks
        ))

        creation_start = parse_datetime(data.get(
            "slot_creation_start",
            examination.slot_creation_start.isoformat()
        ))

        creation_end = parse_datetime(data.get(
            "slot_creation_end",
            examination.slot_creation_end.isoformat()
        ))

        booking_start = parse_datetime(data.get(
            "slot_booking_start",
            examination.slot_booking_start.isoformat()
        ))

        booking_end = parse_datetime(data.get(
            "slot_booking_end",
            examination.slot_booking_end.isoformat()
        ))

        date_value = data.get(
            "examination_date",
            examination.schedule.examination_date.isoformat()
            if examination.schedule else None
        )

        if not date_value:
            return jsonify({
                "status": "error",
                "message": "Examination date is required"
            }), 400

        examination_date = datetime.strptime(
            date_value, "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "status": "error",
            "message": "Invalid examination data or date format"
        }), 400



    old_creation_start = examination.slot_creation_start
    old_creation_end = examination.slot_creation_end
    old_booking_start = examination.slot_booking_start
    old_booking_end = examination.slot_booking_end

    old_date = (
        examination.schedule.examination_date
        if examination.schedule else None
    )

    old_status = examination.examination_status

    if old_status == "Draft":
        phase = "draft"

    elif now < old_creation_start:
        phase = "pre_creation"

    elif now < old_booking_start:
        phase = "slot_creation"

    elif now < old_booking_end:
        phase = "booking"

    else:
        phase = "after_booking"



    status = str(data.get(
        "examination_status",
        examination.examination_status
    )).strip()

    if status not in EXAMINATION_STATUSES:
        return jsonify({
            "status": "error",
            "message": "Invalid examination status"
        }), 400



    if not examination_name:
        return jsonify({
            "status": "error",
            "message": "Examination name cannot be empty"
        }), 400

    if examination_type not in EXAMINATION_TYPES:
        return jsonify({
            "status": "error",
            "message": "Invalid examination type"
        }), 400

    if duration <= 0 or maximum_marks <= 0:
        return jsonify({
            "status": "error",
            "message": "Duration and maximum marks must be positive"
        }), 400

    if examination_date < date.today():
        return jsonify({
            "status": "error",
            "message": "Examination date cannot be in the past"
        }), 400

    course = db.session.get(Course, course_id)

    if not course or course.status != "Active":
        return jsonify({
            "status": "error",
            "message": "Select a valid active course"
        }), 400



    if creation_start >= creation_end:
        return jsonify({
            "status": "error",
            "message": "Slot creation end must be after start"
        }), 400

    if booking_start <= creation_end:
        return jsonify({
            "status": "error",
            "message": "Booking must start after slot creation ends"
        }), 400

    if booking_start >= booking_end:
        return jsonify({
            "status": "error",
            "message": "Booking end must be after booking start"
        }), 400

    # Same-day booking end is allowed.
    # Booking end cannot be on a date after the examination date.

    if booking_end.date() > examination_date:
        return jsonify({
            "status": "error",
            "message": "Booking must end on or before the examination date"
        }), 400

    if creation_end.date() > examination_date:
        return jsonify({
            "status": "error",
            "message": "Slot creation must end on or before the examination date"
        }), 400


    if old_date != examination_date and examination.slots:
        return jsonify({
            "status": "error",
            "message": (
                "Cannot change examination date while slots exist. "
                "Handle existing slots first."
            )
        }), 409


    core_fields = [
        "course_id",
        "examination_name",
        "examination_type",
        "duration",
        "maximum_marks",
        "examination_date"
    ]

    core_values_changed = (
        course_id != examination.course_id
        or examination_name != examination.examination_name
        or examination_type != examination.examination_type
        or duration != examination.duration
        or maximum_marks != examination.maximum_marks
        or examination_date != old_date
    )

    creation_start_changed = creation_start != old_creation_start
    creation_end_changed = creation_end != old_creation_end
    booking_start_changed = booking_start != old_booking_start
    booking_end_changed = booking_end != old_booking_end

    if phase != "draft" and core_values_changed:
        return jsonify({
            "status": "error",
            "message": (
                "Course and examination details cannot be changed "
                "after the examination leaves Draft"
            )
        }), 403

    # Before slot creation starts

    if phase == "pre_creation":

        if creation_start <= now:
            return jsonify({
                "status": "error",
                "message": "Slot creation start must be in the future"
            }), 400

        if booking_start <= now:
            return jsonify({
                "status": "error",
                "message": "Booking start must be in the future"
            }), 400

    # During slot creation

    elif phase == "slot_creation":

        if creation_start_changed:
            return jsonify({
                "status": "error",
                "message": "Slot creation start cannot be changed after it begins"
            }), 403

        if creation_end_changed and creation_end <= old_creation_end:
            return jsonify({
                "status": "error",
                "message": "Slot creation end can only be extended"
            }), 400

        if booking_start <= now:
            return jsonify({
                "status": "error",
                "message": "Booking start must be in the future"
            }), 400

    # During booking

    elif phase == "booking":

        if (
            creation_start_changed
            or creation_end_changed
            or booking_start_changed
        ):
            return jsonify({
                "status": "error",
                "message": "Only booking end can be extended during booking"
            }), 403

        if booking_end_changed and booking_end <= old_booking_end:
            return jsonify({
                "status": "error",
                "message": "Booking end can only be extended"
            }), 400

    # After booking

    elif phase == "after_booking":

        if (
            creation_start_changed
            or creation_end_changed
            or booking_start_changed
            or booking_end_changed
            or "rubrics" in data
            or core_values_changed
            or "examination_status" in data
        ):
            return jsonify({
                "status": "error",
                "message": "Examination scheduling and rubric editing are closed"
            }), 403



    examiner_ids = None

    if "examiner_ids" in data:

    

        if now.date() > examination_date:
            return jsonify({
                "status": "error",
                "message": "Examiner assignments cannot change on or after the examination date"
            }), 403

        examiner_ids = data["examiner_ids"]

        if not isinstance(examiner_ids, list):
            return jsonify({
                "status": "error",
                "message": "Examiner IDs must be a list"
            }), 400

        try:
            examiner_ids = [
                int(value) for value in examiner_ids
            ]
        except (ValueError, TypeError):
            return jsonify({
                "status": "error",
                "message": "Invalid examiner IDs"
            }), 400

        if len(examiner_ids) != len(set(examiner_ids)):
            return jsonify({
                "status": "error",
                "message": "Duplicate examiner assignments"
            }), 400

        if examiner_ids:

            valid_examiners = (
                User.query
                .join(Role)
                .filter(
                    User.id.in_(examiner_ids),
                    Role.name == "Examiner",
                    User.is_active.is_(True)
                )
                .all()
            )

            if len(valid_examiners) != len(examiner_ids):
                return jsonify({
                    "status": "error",
                    "message": "One or more examiners are invalid or inactive"
                }), 400



    if "rubrics" in data:

        if phase in ("booking", "after_booking"):
            return jsonify({
                "status": "error",
                "message": "Rubrics cannot be changed after booking starts"
            }), 403

        rubrics = data["rubrics"]

        if not isinstance(rubrics, list) or not rubrics:
            return jsonify({
                "status": "error",
                "message": "At least one rubric criterion is required"
            }), 400

        total_marks = 0
        total_weightage = 0

        for rubric in rubrics:

            if not isinstance(rubric, dict):
                return jsonify({
                    "status": "error",
                    "message": "Invalid rubric data"
                }), 400

            try:
                name = rubric["criterion_name"].strip()
                marks = float(rubric["maximum_marks"])
                weightage = float(rubric["weightage"])

            except (KeyError, ValueError, TypeError, AttributeError):
                return jsonify({
                    "status": "error",
                    "message": "Invalid rubric marks or weightage"
                }), 400

            if not name or not (marks > 0) or not (weightage > 0):
                return jsonify({
                    "status": "error",
                    "message": "Rubric values must be positive"
                }), 400

            total_marks += marks
            total_weightage += weightage

        if abs(total_marks - maximum_marks) > 0.001:
            return jsonify({
                "status": "error",
                "message": "Rubric marks must equal maximum marks"
            }), 400

        if abs(total_weightage - 100) > 0.001:
            return jsonify({
                "status": "error",
                "message": "Rubric weightages must total 100%"
            }), 400



    elif maximum_marks != examination.maximum_marks:

        existing_marks = sum(
            float(rubric.maximum_marks)
            for rubric in examination.rubrics
        )

        if examination.rubrics and abs(existing_marks - maximum_marks) > 0.001:
            return jsonify({
                "status": "error",
                "message": "Existing rubric marks must equal the new maximum marks"
            }), 400


    status_is_changing = (
        "examination_status" in data
        and status != old_status
        and status != "Draft"
    )

    if status_is_changing and old_status == "Draft":

        if "examiner_ids" in data:
            active_examiner_ids = examiner_ids
        else:
            active_examiner_ids = [
                assignment.examiner_id
                for assignment in examination.examiner_assignments
                if (
                    assignment.examiner
                    and assignment.examiner.is_active
                )
            ]

        if not active_examiner_ids:
            return jsonify({
                "status": "error",
                "message": "Assign at least one active examiner before activation"
            }), 400

        if "rubrics" in data:
            rubric_list = data["rubrics"]
        else:
            rubric_list = [
                {
                    "maximum_marks": rubric.maximum_marks,
                    "weightage": rubric.weightage
                }
                for rubric in examination.rubrics
            ]

        if not rubric_list:
            return jsonify({
                "status": "error",
                "message": "Add at least one rubric before activation"
            }), 400

        current_marks = sum(
            float(item["maximum_marks"])
            for item in rubric_list
        )

        current_weightage = sum(
            float(item["weightage"])
            for item in rubric_list
        )

        if (
            abs(current_marks - maximum_marks) > 0.001
            or abs(current_weightage - 100) > 0.001
        ):
            return jsonify({
                "status": "error",
                "message": "A valid rubric is required before activation"
            }), 400



    try:

        examination.course_id = course_id
        examination.examination_name = examination_name
        examination.examination_type = examination_type
        examination.duration = duration
        examination.maximum_marks = maximum_marks

        examination.slot_creation_start = creation_start
        examination.slot_creation_end = creation_end

        examination.slot_booking_start = booking_start
        examination.slot_booking_end = booking_end

        examination.examination_status = status


        if examination.schedule:
            examination.schedule.examination_date = examination_date
        else:
            examination.schedule = ExaminationSchedule(
                examination_date=examination_date
            )


        if examiner_ids is not None:

            current_ids = {
                assignment.examiner_id
                for assignment in examination.examiner_assignments
            }

            if set(examiner_ids) != current_ids:

                examination.examiner_assignments.clear()
                db.session.flush()

                for examiner_id in examiner_ids:
                    examination.examiner_assignments.append(
                        ExaminationExaminer(
                            examiner_id=examiner_id
                        )
                    )


        if "rubrics" in data:

            examination.rubrics.clear()
            db.session.flush()

            for rubric in data["rubrics"]:

                examination.rubrics.append(
                    ExaminationRubric(
                        criterion_name=rubric["criterion_name"].strip(),
                        maximum_marks=float(rubric["maximum_marks"]),
                        weightage=float(rubric["weightage"]),
                        description=rubric.get("description", "") or ""
                    )
                )

        db.session.commit()

        clear_examination_cache()

        return jsonify({
            "status": "success",
            "message": "Examination updated successfully",
            "phase": phase
        }), 200

    except Exception:
        db.session.rollback()
        raise


# DELETE - Delete an examination
@admin_bp.route("/examinations/<int:examination_id>", methods=["DELETE"])
@role_required("Admin")
def delete_examination(examination_id):

    examination = db.session.get(Examination, examination_id)

    if not examination:
        return jsonify({
            "status": "error",
            "message": "Examination not found"
        }), 404

    # Prevent deletion if slots already exist
    if examination.slots:
        return jsonify({
            "status": "error",
            "message": "Cannot delete an examination with existing slots"
        }), 409

    db.session.delete(examination)
    db.session.commit()
    clear_examination_cache()
    return jsonify({
        "status": "success",
        "message": "Examination deleted successfully"
    }), 200


# PUT - Assign or remove examiners 
@admin_bp.route(
    "/examinations/<int:examination_id>/examiners",
    methods=["PUT"]
)
@role_required("Admin")
def assign_examiners(examination_id):

    examination = db.session.get(Examination, examination_id)

    if not examination:
        return jsonify({
            "status": "error",
            "message": "Examination not found"
        }), 404

    data = request.get_json(silent=True) or {}
    examiner_ids = data.get("examiner_ids")

    if not isinstance(examiner_ids, list):
        return jsonify({
            "status": "error",
            "message": "Examiner IDs must be a list"
        }), 400

    try:
        examiner_ids = [int(value) for value in examiner_ids]
    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid examiner ID"
        }), 400

    if len(examiner_ids) != len(set(examiner_ids)):
        return jsonify({
            "status": "error",
            "message": "Duplicate examiner IDs are not allowed"
        }), 400

    # Validate selected examiners
    if examiner_ids:

        valid_examiners = (
            User.query
            .join(Role)
            .filter(
                User.id.in_(examiner_ids),
                User.is_active.is_(True),
                Role.name == "Examiner"
            )
            .all()
        )

        if len(valid_examiners) != len(examiner_ids):
            return jsonify({
                "status": "error",
                "message": "One or more examiners are invalid or inactive"
            }), 400

    # Find current and removed examiners
    current_ids = {
        assignment.examiner_id
        for assignment in examination.examiner_assignments
    }

    removed_ids = current_ids - set(examiner_ids)

    # Check whether removed examiners still own slots
    if removed_ids:

        slots_to_reassign = ExaminationSlot.query.filter(
            ExaminationSlot.examination_id == examination_id,
            ExaminationSlot.examiner_id.in_(removed_ids),
            ExaminationSlot.status != "Cancelled"
        ).all()

        if slots_to_reassign:
            return jsonify({
                "status": "error",
                "message": (
                    "Reassign the existing slots before removing "
                    "these examiners."
                ),
                "slots_requiring_reassignment": [
                    {
                        "slot_id": slot.id,
                        "examiner_id": slot.examiner_id,
                        "date": slot.date.isoformat(),
                        "start_time": slot.start_time.strftime("%H:%M"),
                        "end_time": slot.end_time.strftime("%H:%M")
                    }
                    for slot in slots_to_reassign
                ]
            }), 409

    try:
        # Remove old assignments
        examination.examiner_assignments.clear()
        db.session.flush()

        # Add selected assignments
        for examiner_id in examiner_ids:

            assignment = ExaminationExaminer(
                examiner_id=examiner_id
            )

            examination.examiner_assignments.append(assignment)

        db.session.commit()
        clear_examination_cache()
        return jsonify({
            "status": "success",
            "message": "Examiner assignments updated successfully",
            "examination_id": examination.id,
            "assigned_examiner_ids": examiner_ids
        }), 200

    except Exception:
        db.session.rollback()
        raise


# PUT - Reassign a slot to another examiner
@admin_bp.route(
    "/slots/<int:slot_id>/reassign-examiner",
    methods=["PUT"]
)
@role_required("Admin")
def reassign_slot_examiner(slot_id):

    slot = db.session.get(ExaminationSlot, slot_id)

    if not slot:
        return jsonify({
            "status": "error",
            "message": "Slot not found"
        }), 404

    if slot.status in ["Cancelled", "Completed"]:
        return jsonify({
            "status": "error",
            "message": "Cancelled or completed slots cannot be reassigned"
        }), 409

    data = request.get_json(silent=True) or {}
    new_examiner_id = data.get("examiner_id")

    try:
        new_examiner_id = int(new_examiner_id)
    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "A valid examiner ID is required"
        }), 400

    if new_examiner_id == slot.examiner_id:
        return jsonify({
            "status": "error",
            "message": "This examiner already owns the slot"
        }), 400

    # The new examiner must be active
    new_examiner = (
        User.query
        .join(Role)
        .filter(
            User.id == new_examiner_id,
            User.is_active.is_(True),
            Role.name == "Examiner"
        )
        .first()
    )

    if not new_examiner:
        return jsonify({
            "status": "error",
            "message": "Selected examiner is invalid or inactive"
        }), 400

    # The new examiner must already be assigned to this examination
    assignment = ExaminationExaminer.query.filter_by(
        examination_id=slot.examination_id,
        examiner_id=new_examiner_id
    ).first()

    if not assignment:
        return jsonify({
            "status": "error",
            "message": "Assign this examiner to the examination first"
        }), 400

    # Prevent overlapping slots for the new examiner
    overlapping_slot = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == new_examiner_id,
        ExaminationSlot.date == slot.date,
        ExaminationSlot.id != slot.id,
        ExaminationSlot.status != "Cancelled",
        ExaminationSlot.start_time < slot.end_time,
        ExaminationSlot.end_time > slot.start_time
    ).first()

    if overlapping_slot:
        return jsonify({
            "status": "error",
            "message": "The selected examiner already has a slot during this time"
        }), 409

    try:
        old_examiner_id = slot.examiner_id

        slot.examiner_id = new_examiner_id

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Slot reassigned successfully",
            "slot_id": slot.id,
            "old_examiner_id": old_examiner_id,
            "new_examiner_id": new_examiner_id
        }), 200

    except Exception:
        db.session.rollback()
        raise
def is_slot_in_history(slot):
    examination = slot.examination

    # Cancelled or completed slots always belong in history
    if slot.status in ["Cancelled", "Completed"]:
        return True

    # If the examination date has passed, the slot belongs in history
    if examination.schedule:
        return examination.schedule.examination_date < date.today()
    return False

@admin_bp.route("/bookings", methods=["GET"])
@role_required("Admin")
def get_all_bookings():
    
    view = request.args.get("view", "active")

    query = Booking.query.join(
        ExaminationSlot
    ).join(
        Examination
    ).join(
        User,
        Booking.student_id == User.id
    )

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    examination_id = request.args.get("examination_id", "").strip()

    if search:
        query = query.filter(
            db.or_(
                User.name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                Examination.examination_name.ilike(f"%{search}%")
            )
        )

    if status:
        query = query.filter(Booking.status == status)

    if examination_id:
        query = query.filter(
            Examination.id == examination_id
        )

    all_bookings = query.order_by(
        Booking.booking_date.desc()
    ).all()

    booking_list = []

    for booking in all_bookings:

        slot = booking.slot
        in_history = is_slot_in_history(slot)

        if view == "active":
            if booking.status != "Booked" or in_history:
                continue

        elif view == "history":
            if booking.status == "Booked" and not in_history:
                continue

        student = booking.student

        booking_list.append({
            "id": booking.id,
            "student_id": student.id,
            "student_name": student.name,
            "student_email": student.email,
            "student_roll_number": (
                student.student_profile.roll_number
                if student.student_profile else None
            ),
            "examination_id": slot.examination_id,
            "examination_name": slot.examination.examination_name,
            "course_name": slot.examination.course.course_name,
            "slot_id": slot.id,
            "examiner_name": slot.examiner.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "booking_date": booking.booking_date.isoformat(),
            "booking_status": booking.status,
            "cancellation_source": get_cancellation_source(booking),
        })

    return jsonify({
        "status": "success",
        "bookings": booking_list
    }), 200



@admin_bp.route("/slots", methods=["GET"])
@role_required("Admin")
def get_all_slots():

    view = request.args.get("view", "active")
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    examination_id = request.args.get("examination_id", "").strip()

    # Validate examination ID before checking cache
    if examination_id:
        try:
            examination_id = int(examination_id)
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "Invalid examination ID"
            }), 400

    # Unique cache key for each filter combination
    cache_key = (
        f"admin:schedules:list:"
        f"{view}:{search}:{status}:{examination_id or 'all'}"
    )

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    query = (
        ExaminationSlot.query
        .join(Examination)
        .join(Course)
        .join(
            User,
            ExaminationSlot.examiner_id == User.id
        )
    )

    if search:
        query = query.filter(
            db.or_(
                Examination.examination_name.ilike(f"%{search}%"),
                User.name.ilike(f"%{search}%")
            )
        )

    if status:
        query = query.filter(
            ExaminationSlot.status == status
        )

    if examination_id:
        query = query.filter(
            ExaminationSlot.examination_id == examination_id
        )

    all_slots = query.order_by(
        ExaminationSlot.date.asc(),
        ExaminationSlot.start_time.asc()
    ).all()

    slot_list = []

    for slot in all_slots:

        in_history = is_slot_in_history(slot)

        if view == "active" and in_history:
            continue

        if view == "history" and not in_history:
            continue

        slot_list.append({
            "id": slot.id,
            "examination_id": slot.examination_id,
            "examination_name": slot.examination.examination_name,
            "course_name": slot.examination.course.course_name,
            "examiner_id": slot.examiner_id,
            "examiner_name": slot.examiner.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "maximum_student_capacity": slot.maximum_student_capacity,
            "available_seats": slot.available_seats,
            "status": slot.status,
            "meeting_link": slot.meeting_link
        })

    response_data = {
        "status": "success",
        "slots": slot_list
    }

    set_cache(cache_key, response_data, timeout=120)

    return jsonify(response_data), 200


def refresh_slot_capacity(slot):
    """Recalculate available seats and slot status."""

    booked_count = Booking.query.filter(
        Booking.slot_id == slot.id,
        Booking.status == "Booked"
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


# GET - View one slot

@admin_bp.route("/slots/<int:slot_id>", methods=["GET"])
@role_required("Admin")
def get_slot_details(slot_id):

    cache_key = f"admin:schedules:slot:{slot_id}"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    slot = db.session.get(ExaminationSlot, slot_id)

    if not slot:
        return jsonify({
            "status": "error",
            "message": "Slot not found"
        }), 404

    bookings = Booking.query.filter_by(
        slot_id=slot.id
    ).all()

    response_data = {
        "status": "success",
        "slot": {
            "id": slot.id,
            "examination_name": slot.examination.examination_name,
            "course_name": slot.examination.course.course_name,
            "examiner_name": slot.examiner.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "maximum_student_capacity": slot.maximum_student_capacity,
            "available_seats": slot.available_seats,
            "status": slot.status,
            "meeting_link": slot.meeting_link,
            "bookings": [
                {
                    "id": booking.id,
                    "student_name": booking.student.name,
                    "student_email": booking.student.email,
                    "status": booking.status
                }
                for booking in bookings
            ]
        }
    }

    set_cache(cache_key, response_data, timeout=120)

    return jsonify(response_data), 200


# PUT - Cancel a slot
@admin_bp.route("/slots/<int:slot_id>/cancel", methods=["PUT"])
@role_required("Admin")
def cancel_slot(slot_id):

    slot = db.session.get(ExaminationSlot, slot_id)

    if not slot:
        return jsonify({
            "status": "error",
            "message": "Slot not found"
        }), 404

    if slot.status == "Completed":
        return jsonify({
            "status": "error",
            "message": "Completed slots cannot be cancelled"
        }), 409

    if slot.status == "Cancelled":
        return jsonify({
            "status": "error",
            "message": "Slot is already cancelled"
        }), 409

    try:
        bookings = Booking.query.filter_by(
            slot_id=slot.id,
            status="Booked"
        ).all()

        for booking in bookings:
            db.session.add(BookingHistory(
                booking_id=booking.id,
                student_id=booking.student_id,
                old_slot_id=slot.id,
                new_slot_id=None,
                action="Cancelled by Admin",
                changed_by=int(get_jwt_identity())
            ))

            booking.status = "Cancelled"

        slot.status = "Cancelled"
        slot.available_seats = slot.maximum_student_capacity

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return jsonify({
        "status": "success",
        "message": "Slot and its active bookings cancelled"
    }), 200


# GET - View one booking
@admin_bp.route("/bookings/<int:booking_id>", methods=["GET"])
@role_required("Admin")
def get_booking_details(booking_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        return jsonify({
            "status": "error",
            "message": "Booking not found"
        }), 404

    slot = booking.slot

    history = BookingHistory.query.filter_by(
        booking_id=booking.id
    ).order_by(
        BookingHistory.changed_at.desc()
    ).all()

    return jsonify({
        "status": "success",
        "booking": {
            "id": booking.id,
            "student_id": booking.student_id,
            "student_name": booking.student.name,
            "student_email": booking.student.email,
            "examination_name": slot.examination.examination_name,
            "course_name": slot.examination.course.course_name,
            "slot_id": slot.id,
            "examiner_name": slot.examiner.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "status": booking.status,
            "cancellation_source": get_cancellation_source(booking),
            "history": [
                {
                    "action": item.action,
                    "old_slot_id": item.old_slot_id,
                    "new_slot_id": item.new_slot_id,
                    "changed_at": item.changed_at.isoformat()
                }
                for item in history
            ]
        }
    }), 200


# PUT - Cancel a booking
@admin_bp.route("/bookings/<int:booking_id>/cancel", methods=["PUT"])
@role_required("Admin")
def cancel_booking(booking_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        return jsonify({
            "status": "error",
            "message": "Booking not found"
        }), 404

    if booking.status != "Booked":
        return jsonify({
            "status": "error",
            "message": "Only active bookings can be cancelled"
        }), 409

    try:
        old_slot = booking.slot

        if booking.evaluation:
            return jsonify({
                "status": "error",
                "message": "An evaluated booking cannot be cancelled"
            }), 409

        db.session.add(BookingHistory(
            booking_id=booking.id,
            student_id=booking.student_id,
            old_slot_id=old_slot.id,
            new_slot_id=None,
            action="Cancelled by Admin",
            changed_by=int(get_jwt_identity())
        ))

        booking.status = "Cancelled"

        refresh_slot_capacity(old_slot)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return jsonify({
        "status": "success",
        "message": "Booking cancelled successfully"
    }), 200


# PUT - Reschedule a booking
@admin_bp.route("/bookings/<int:booking_id>/reschedule", methods=["PUT"])
@role_required("Admin")
def reschedule_booking(booking_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        return jsonify({
            "status": "error",
            "message": "Booking not found"
        }), 404

    if booking.status != "Booked":
        return jsonify({
            "status": "error",
            "message": "Only active bookings can be rescheduled"
        }), 409

    if booking.evaluation:
        return jsonify({
            "status": "error",
            "message": "An evaluated booking cannot be rescheduled"
        }), 409

    data = request.get_json(silent=True) or {}

    try:
        new_slot_id = int(data.get("slot_id"))
    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "A valid new slot ID is required"
        }), 400

    old_slot = booking.slot
    new_slot = db.session.get(ExaminationSlot, new_slot_id)

    if not new_slot:
        return jsonify({
            "status": "error",
            "message": "New slot not found"
        }), 404

    if old_slot.id == new_slot.id:
        return jsonify({
            "status": "error",
            "message": "Choose a different slot"
        }), 400

    if old_slot.examination_id != new_slot.examination_id:
        return jsonify({
            "status": "error",
            "message": "Booking can only move to another slot of the same examination"
        }), 400

    if new_slot.status in ["Cancelled", "Completed"]:
        return jsonify({
            "status": "error",
            "message": "Selected slot is not available"
        }), 409

    if new_slot.available_seats <= 0:
        return jsonify({
            "status": "error",
            "message": "Selected slot is full"
        }), 409

    duplicate = Booking.query.filter(
        Booking.student_id == booking.student_id,
        Booking.id != booking.id,
        Booking.status == "Booked",
        Booking.slot.has(
            ExaminationSlot.examination_id == new_slot.examination_id
        )
    ).first()

    if duplicate:
        return jsonify({
            "status": "error",
            "message": "Student already has a booking for this examination"
        }), 409

    try:
        db.session.add(BookingHistory(
            booking_id=booking.id,
            student_id=booking.student_id,
            old_slot_id=old_slot.id,
            new_slot_id=new_slot.id,
            action="Booking Rescheduled",
            changed_by=int(get_jwt_identity())
        ))

        booking.slot_id = new_slot.id

        refresh_slot_capacity(old_slot)
        refresh_slot_capacity(new_slot)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return jsonify({
        "status": "success",
        "message": "Booking rescheduled successfully"
    }), 200

# GET - View all examination evaluations
@admin_bp.route("/results", methods=["GET"])
@role_required("Admin")
def get_results():

    evaluations = Evaluation.query.order_by(
        Evaluation.evaluation_date.desc()
    ).all()

    results = []

    for evaluation in evaluations:

        booking = evaluation.booking
        student = booking.student
        slot = booking.slot
        examination = slot.examination

        profile = student.student_profile

        criteria = []

        for item in evaluation.criteria:
            criteria.append({
                "criterion_name": item.rubric.criterion_name,
                "marks_awarded": item.marks_awarded,
                "maximum_marks": item.rubric.maximum_marks,
                "weightage": item.rubric.weightage
            })

        results.append({
            "id": evaluation.id,
            "booking_id": booking.id,

            "student_name": student.name,
            "student_email": student.email,
            "roll_number": (
                profile.roll_number if profile else ""
            ),

            "examination_name": examination.examination_name,
            "course_name": examination.course.course_name,

            "examiner_name": evaluation.examiner.name,

            "date": slot.date.isoformat(),

            "total_marks": evaluation.total_marks,
            "maximum_marks": examination.maximum_marks,

            "remarks": evaluation.remarks or "",
            "status": evaluation.status,

            "evaluation_date": (
                evaluation.evaluation_date.isoformat()
            ),

            "criteria": criteria
        })

    return jsonify({
        "status": "success",
        "results": results
    }), 200


# PUT - Publish an examination result
@admin_bp.route(
    "/results/<int:evaluation_id>/publish",
    methods=["PUT"]
)
@role_required("Admin")
def publish_result(evaluation_id):

    evaluation = db.session.get(
        Evaluation,
        evaluation_id
    )

    if not evaluation:
        return jsonify({
            "status": "error",
            "message": "Evaluation not found"
        }), 404

    if evaluation.status == "Published":
        return jsonify({
            "status": "error",
            "message": "Result is already published"
        }), 409

    if evaluation.status != "Evaluated":
        return jsonify({
            "status": "error",
            "message": "Only evaluated results can be published"
        }), 409

    try:
        evaluation.status = "Published"

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Result published successfully"
        }), 200

    except Exception:
        db.session.rollback()
        raise
