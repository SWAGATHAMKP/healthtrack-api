import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
jwt = JWTManager()


def create_app():
    app = Flask(__name__)

    # Config
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///healthtrack.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 86400  # 24 hours

    # Init extensions
    db.init_app(app)
    jwt.init_app(app)

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.vitals import vitals_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp,   url_prefix="/auth")
    app.register_blueprint(vitals_bp, url_prefix="/vitals")
    app.register_blueprint(admin_bp,  url_prefix="/admin")

    # Health check
    @app.route("/")
    def index():
        return {
            "message": "HealthTrack API is running",
            "version": "1.0.0",
            "endpoints": {
                "auth":   ["/auth/register", "/auth/login", "/auth/me"],
                "vitals": ["/vitals/log", "/vitals/history", "/vitals/latest", "/vitals/stats", "/vitals/alerts"],
                "admin":  ["/admin/users", "/admin/stats"]
            }
        }, 200

    # Create all tables
    with app.app_context():
        db.create_all()

    return app
