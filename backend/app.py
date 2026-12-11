
import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy.engine import make_url

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

from extensions import db, jwt
import models
from routes.auth import auth_bp
from routes.announcements import announcements_bp
from routes.dashboards.admin import admin_bp
from routes.dashboards.examiner import examiner_bp
from routes.dashboards.student import student_bp



def create_app():
    app = Flask(__name__)


    database_path = os.path.join(BASE_DIR, "examination.db")

    database_url = make_url(
        os.environ.get("DATABASE_URL") or "sqlite:///" + database_path.replace("\\", "/")
    )
    if database_url.drivername in ("postgres", "postgresql"):
        database_url = database_url.set(drivername="postgresql+psycopg")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "emp-development-secret-key"
    )

    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False


    app.config["JWT_SECRET_KEY"] = os.environ.get(
        "JWT_SECRET_KEY", "emp-development-jwt-secret"
    )
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)

    db.init_app(app)
    jwt.init_app(app)

    with app.app_context():
        if db.engine.name == "postgresql":
            db.create_all()
        else:
            db.metadata.create_all(
                db.engine,
                tables=[
                    models.RevokedToken.__table__,
                    models.Announcement.__table__,
                    models.AnnouncementTemplate.__table__
                ]
            )

    CORS(
        app,
        origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        supports_credentials=True
    )


    app.register_blueprint(auth_bp)
    app.register_blueprint(announcements_bp)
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
