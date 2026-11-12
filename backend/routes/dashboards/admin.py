
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import (
    Course,
    User,
    Role,
    ExaminerProfile,
    ExaminationSlot,
    Evaluation
)
from routes.decorators import role_required

from werkzeug.security import generate_password_hash
admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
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
