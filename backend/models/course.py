from extensions import db


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20),unique=True,nullable=False)
    course_name = db.Column(db.String(150),nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(50),default="Active",nullable=False)
    examinations = db.relationship("Examination",back_populates="course")