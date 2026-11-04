
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from extensions import db
import models
from routes.auth import auth_bp


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app():
    app = Flask(__name__)

    # Database configuration
    database_path = os.path.join(BASE_DIR, "examination.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + database_path.replace("\\", "/")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Session configuration
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "emp-development-secret-key"
    )
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False  # Local development

    # Initialize extensions
    db.init_app(app)

    CORS(
        app,
        origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        supports_credentials=True
    )

    # Register routes
    app.register_blueprint(auth_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "success",
            "message": "Examination Management Portal API is running"
        }), 200

    @app.route("/api/init-db", methods=["POST"])
    def initialize_database():
        db.create_all()

        return jsonify({
            "status": "success",
            "message": "Database tables created successfully"
        }), 200

    @app.route("/api/seed-roles", methods=["POST"])
    def seed_roles():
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
        data = request.get_json(silent=True) or {}

        name = data.get("name", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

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
                "message": "Initialize roles first"
            }), 400

        existing_admin = models.User.query.filter_by(
            role_id=admin_role.id
        ).first()

        if existing_admin:
            return jsonify({
                "status": "error",
                "message": "An administrator already exists"
            }), 409

        if models.User.query.filter_by(email=email).first():
            return jsonify({
                "status": "error",
                "message": "This email already exists"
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
