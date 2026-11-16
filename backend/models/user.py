from datetime import datetime

from extensions import db


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    role_id = db.Column(db.Integer,db.ForeignKey("roles.id"),nullable=False) 

    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    role = db.relationship("Role", backref="users")

    examiner_profile = db.relationship("ExaminerProfile",back_populates="user",uselist=False,cascade="all, delete-orphan")

    bookings = db.relationship("Booking",foreign_keys="Booking.student_id",back_populates="student")

    examination_assignments = db.relationship(
    "ExaminationExaminer",
    back_populates="examiner",
    cascade="all, delete-orphan"
    )


class ExaminerProfile(db.Model):
    __tablename__ = "examiner_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer,db.ForeignKey("users.id"),unique=True,nullable=False)
    
    contact_details = db.Column(db.String(255))
    department = db.Column(db.String(100))
    status = db.Column(db.String(50), default="Active", nullable=False)

    user = db.relationship("User",back_populates="examiner_profile")


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    roll_number = db.Column(db.String(50), unique=True, nullable=False)
    department = db.Column(db.String(100), nullable=False)

    user = db.relationship(
        "User",
        backref=db.backref(
            "student_profile",
            uselist=False,
            cascade="all, delete-orphan"
        )
    )
