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
    criteria = db.relationship(
        "EvaluationCriterion",
        back_populates="evaluation",
        cascade="all, delete-orphan"
    )   



class BookingHistory(db.Model):
    __tablename__ = "booking_history"

    id = db.Column(db.Integer, primary_key=True)

    booking_id = db.Column(
        db.Integer,
        db.ForeignKey("bookings.id"),
        nullable=False
    )

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    old_slot_id = db.Column(
        db.Integer,
        db.ForeignKey("examination_slots.id"),
        nullable=True
    )

    new_slot_id = db.Column(
        db.Integer,
        db.ForeignKey("examination_slots.id"),
        nullable=True
    )

    action = db.Column(db.String(30), nullable=False)

    changed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    changed_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )



class EvaluationCriterion(db.Model):
    __tablename__ = "evaluation_criteria"

    id = db.Column(db.Integer, primary_key=True)

    evaluation_id = db.Column(
        db.Integer,
        db.ForeignKey("evaluations.id"),
        nullable=False
    )

    rubric_id = db.Column(
        db.Integer,
        db.ForeignKey("examination_rubrics.id"),
        nullable=False
    )

    marks_awarded = db.Column(db.Float, nullable=False)

    evaluation = db.relationship(
        "Evaluation",
        back_populates="criteria"
    )

    rubric = db.relationship("ExaminationRubric")

    __table_args__ = (
        db.UniqueConstraint(
            "evaluation_id",
            "rubric_id",
            name="unique_evaluation_rubric"
        ),
    )