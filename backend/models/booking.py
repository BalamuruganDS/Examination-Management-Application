from datetime import datetime

from extensions import db


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    slot_id = db.Column(
        db.Integer,
        db.ForeignKey("examination_slots.id"),
        nullable=False
    )

    booking_date = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    status = db.Column(
        db.String(50),
        default="Booked",
        nullable=False
    )

    student = db.relationship(
        "User",
        foreign_keys=[student_id],
        back_populates="bookings"
    )

    slot = db.relationship(
        "ExaminationSlot",
        back_populates="bookings"
    )

    evaluation = db.relationship(
        "Evaluation",
        back_populates="booking",
        uselist=False,
        cascade="all, delete-orphan"
    )


class Evaluation(db.Model):
    __tablename__ = "evaluations"

    id = db.Column(db.Integer, primary_key=True)

    booking_id = db.Column(
        db.Integer,
        db.ForeignKey("bookings.id"),
        unique=True,
        nullable=False
    )

    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    total_marks = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.Text)

    evaluation_date = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    status = db.Column(
        db.String(50),
        default="Evaluated",
        nullable=False
    )

    booking = db.relationship(
        "Booking",
        back_populates="evaluation"
    )

    examiner = db.relationship(
        "User",
        foreign_keys=[examiner_id]
    )