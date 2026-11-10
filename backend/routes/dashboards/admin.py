
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Course
from routes.decorators import role_required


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
