from extensions import db


class Examination(db.Model):
    __tablename__ = "examinations"

    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    examination_name = db.Column(
        db.String(150),
        nullable=False
    )

    examination_type = db.Column(
        db.String(50),
        nullable=False
    )

    duration = db.Column(db.Integer, nullable=False)
    maximum_marks = db.Column(db.Float, nullable=False)

    slot_creation_start = db.Column(db.DateTime, nullable=False)
    slot_creation_end = db.Column(db.DateTime, nullable=False)

    slot_booking_start = db.Column(db.DateTime, nullable=False)
    slot_booking_end = db.Column(db.DateTime, nullable=False)

    examiner_assignments = db.relationship(
    "ExaminationExaminer",
    back_populates="examination",
    cascade="all, delete-orphan"
    )

    examination_status = db.Column(
        db.String(50),
        default="Draft",
        nullable=False
    )

    course = db.relationship(
        "Course",
        back_populates="examinations"
    )

    rubrics = db.relationship(
        "ExaminationRubric",
        back_populates="examination",
        cascade="all, delete-orphan"
    )

    slots = db.relationship(
        "ExaminationSlot",
        back_populates="examination"
    )
    schedule = db.relationship(
    "ExaminationSchedule",
    back_populates="examination",
    uselist=False,
    cascade="all, delete-orphan"
)


class ExaminationRubric(db.Model):
    __tablename__ = "examination_rubrics"

    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examinations.id"),
        nullable=False
    )

    criterion_name = db.Column(
        db.String(100),
        nullable=False
    )

    maximum_marks = db.Column(db.Float, nullable=False)
    weightage = db.Column(db.Float, nullable=False)
    
    description = db.Column(db.Text)

    examination = db.relationship(
        "Examination",
        back_populates="rubrics"
    )


class ExaminationSlot(db.Model):
    __tablename__ = "examination_slots"

    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examinations.id"),
        nullable=False
    )

    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)

    maximum_student_capacity = db.Column(
        db.Integer,
        nullable=False
    )

    available_seats = db.Column(
        db.Integer,
        nullable=False
    )

    status = db.Column(
        db.String(50),
        default="Available",
        nullable=False
    )

    meeting_link = db.Column(db.String(255))

    examination = db.relationship(
        "Examination",
        back_populates="slots"
    )

    examiner = db.relationship(
        "User",
        foreign_keys=[examiner_id]
    )

    bookings = db.relationship(
        "Booking",
        back_populates="slot"
    )


class ExaminationExaminer(db.Model):
    __tablename__ = "examination_examiners"

    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examinations.id"),
        nullable=False
    )

    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    examination = db.relationship(
        "Examination",
        back_populates="examiner_assignments"
    )

    examiner = db.relationship(
        "User",
        back_populates="examination_assignments"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "examination_id",
            "examiner_id",
            name="unique_examination_examiner"
        ),
    )


class ExaminationSchedule(db.Model):
    __tablename__ = "examination_schedules"

    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examinations.id"),
        unique=True,
        nullable=False
    )

    examination_date = db.Column(db.Date, nullable=False)

    examination = db.relationship(
        "Examination",
        back_populates="schedule"
    )