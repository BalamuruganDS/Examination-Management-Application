import os
from flask import Flask, jsonify,request
from flask_cors import CORS
from extensions import db
import models
from werkzeug.security import generate_password_hash
from routes.auth import auth_bp
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app():
    app = Flask(__name__)

    # Configure SQLite database path.
    database_path = os.path.join(BASE_DIR, "examination.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + database_path.replace("\\", "/")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    app.register_blueprint(auth_bp)


    # Initialize extensions.
    db.init_app(app)
    CORS(app)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "success",
            "message": "Examination Management Portal API is running"
        }), 200
    
    
    @app.route("/api/init-db", methods=["POST"])
    def initialize_database():
        """Create all registered database tables."""
        db.create_all()

        return jsonify({
            "status": "success",
            "message": "Database tables created successfully"
        }), 200

    @app.route("/api/seed-roles", methods=["POST"])
    def seed_roles():
        """Create the initial user roles."""
        role_names = ["Admin", "Examiner", "Student"]

        for role_name in role_names:
            existing_role = models.Role.query.filter_by(
                name=role_name
            ).first()

            if existing_role is None:
                db.session.add(models.Role(name=role_name))

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "User roles initialized successfully"
        }), 200



    @app.route("/api/setup-admin", methods=["POST"])
    def setup_admin():
        name = request.json.get("name", "").strip()
        email = request.json.get("email", "").strip().lower()
        password = request.json.get("password", "")

        if not name or not email or not password:
            return jsonify({
                "status": "error",
                "message": "Name, email, and password are required"
            }), 400

        if len(password) < 8:
            return jsonify({
                "status": "error",
                "message": "Password must contain at least 8 characters"
            }), 400

        admin_role = models.Role.query.filter_by(name="Admin").first()

        if admin_role is None:
            return jsonify({
                "status": "error",
                "message": "Roles not found. Initialize the roles first."
            }), 400

        existing_user = models.User.query.filter_by(email=email).first()

        if existing_user:
            return jsonify({
                "status": "error",
                "message": "A user with this email already exists"
            }), 409

        admin = models.User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role_id=admin_role.id
        )

        db.session.add(admin)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Administrator account created successfully"
        }), 201


    
    return app
app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
