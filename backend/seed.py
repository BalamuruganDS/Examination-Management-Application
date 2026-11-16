
from app import app
from extensions import db
from werkzeug.security import generate_password_hash
from sqlalchemy import inspect, text
import models


def initialize_database():

    with app.app_context():

        db.create_all()

        for examination in models.Examination.query.all():
            if examination.schedule:
                continue

            slot_dates = {
                slot.date for slot in examination.slots
            }

            if len(slot_dates) == 1:
                schedule = models.ExaminationSchedule(
                    examination_id=examination.id,
                    examination_date=next(iter(slot_dates))
                )
                db.session.add(schedule)

        db.session.commit()


        # roles
        for role_name in ["Admin", "Examiner", "Student"]:

            role = models.Role.query.filter_by(
                name=role_name
            ).first()

            if not role:
                db.session.add(models.Role(name=role_name))

        db.session.commit()

        
        admin_role = models.Role.query.filter_by(
            name="Admin"
        ).first()

        admin = models.User.query.filter_by(
            role_id=admin_role.id
        ).first()

        if admin:
            print("Admin already exists.")
            return

        admin_email = "24f2004871@ds.study.iitm.ac.in"

        existing_user = models.User.query.filter_by(
            email=admin_email
        ).first()

        if existing_user:
            print("Admin email is already used.")
            return

        # Create default Admin
        admin = models.User(
            name="System Admin",
            email=admin_email,
            password_hash=generate_password_hash("Admin@123"),
            role_id=admin_role.id
        )

        db.session.add(admin)
        db.session.commit()

        print("Default Admin created successfully.")


def migrate_examination_date():
    inspector = inspect(db.engine)

    columns = [
        column["name"]
        for column in inspector.get_columns("examinations")
    ]

    if "examination_date" not in columns:
        db.session.execute(text(
            "ALTER TABLE examinations ADD COLUMN examination_date DATE"
        ))
        db.session.commit()






if __name__ == "__main__":
    initialize_database()
