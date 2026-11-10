
from app import app
from extensions import db
from werkzeug.security import generate_password_hash
import models


def initialize_database():

    with app.app_context():

        db.create_all()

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


if __name__ == "__main__":
    initialize_database()
