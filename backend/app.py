
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from datetime import timedelta
from extensions import db, jwt
import models
from routes.auth import auth_bp
from routes.dashboards.admin import admin_bp
from routes.dashboards.examiner import examiner_bp
from routes.dashboards.student import student_bp
BASE_DIR = os.path.dirname(os.path.abspath(__file__))



def create_app():
    app = Flask(__name__)

    # Database configuration
    database_path = os.path.join(BASE_DIR, "examination.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + database_path.replace("\\", "/")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Session configuration (temporary)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "emp-development-secret-key"
    )

    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False

    # JWT configuration
    app.config["JWT_SECRET_KEY"] = os.environ.get(
        "JWT_SECRET_KEY", "emp-development-jwt-secret"
    )
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)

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
    app.register_blueprint(admin_bp)
    app.register_blueprint(examiner_bp)
    app.register_blueprint(student_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "success",
            "message": "Examination Management Portal API is running"
        }), 200

    return app



app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
