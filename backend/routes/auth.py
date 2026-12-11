from time import time
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    jwt_required,
    get_jwt_identity
)
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, jwt
import models


auth_bp = Blueprint("auth", __name__)


@jwt.token_in_blocklist_loader
def is_token_revoked(_jwt_header, jwt_payload):
    return db.session.get(models.RevokedToken, jwt_payload["jti"]) is not None


# LOGIN
@auth_bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "message": "Email and password are required"
        }), 400

    user = models.User.query.filter_by(email=email).first()

    if not user or not check_password_hash(
        user.password_hash, password
    ):
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    if not user.is_active:
        return jsonify({
            "message": "Account is inactive"
        }), 403

    access_token = create_access_token(
        identity=str(user.id)
    )

    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role.name
        }
    }), 200


# CHECK LOGIN STATUS
@auth_bp.route("/api/me", methods=["GET"])
@jwt_required()
def current_user():

    user_id = get_jwt_identity()
    user = db.session.get(models.User, int(user_id))

    if not user or not user.is_active:
        return jsonify({
            "message": "Invalid or inactive account"
        }), 401

    return jsonify({
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role.name
        }
    }), 200


# LOGOUT
@auth_bp.route("/api/logout", methods=["POST"])
@jwt_required(skip_revocation_check=True)
def logout():
    token = get_jwt()
    insert = postgres_insert if db.engine.name == "postgresql" else sqlite_insert
    db.session.query(models.RevokedToken).filter(
        models.RevokedToken.expires_at < int(time())
    ).delete()
    db.session.execute(
        insert(models.RevokedToken)
        .values(jti=token["jti"], expires_at=token["exp"])
        .on_conflict_do_nothing(index_elements=["jti"])
    )
    db.session.commit()

    return jsonify({
        "message": "Logged out successfully"
    }), 200


# STUDENT REGISTRATION
@auth_bp.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    roll_number = data.get("roll_number", "").strip()
    department = data.get("department", "").strip()
    password = data.get("password", "")

    if not all([
        name, email, roll_number, department, password
    ]):
        return jsonify({
            "message": "All fields are required"
        }), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters"
        }), 400

    if models.User.query.filter_by(email=email).first():
        return jsonify({
            "message": "Email is already registered"
        }), 409

    if models.StudentProfile.query.filter_by(
        roll_number=roll_number
    ).first():
        return jsonify({
            "message": "Roll number is already registered"
        }), 409

    student_role = models.Role.query.filter_by(
        name="Student"
    ).first()

    if not student_role:
        return jsonify({
            "message": "Student role not found"
        }), 500

    student = models.User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role_id=student_role.id
    )

    student_profile = models.StudentProfile(
        roll_number=roll_number,
        department=department,
        user=student
    )

    try:
        db.session.add(student)
        db.session.add(student_profile)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({
            "message": "Unable to register student"
        }), 500

    return jsonify({
        "message": "Student registered successfully"
    }), 201
