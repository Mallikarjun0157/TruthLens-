import os
from pathlib import Path
from flask import Flask, jsonify, render_template, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_pymongo import PyMongo
from pymongo.errors import PyMongoError

from config import Config

ROOT_DIR = Path(__file__).resolve().parent.parent
mongo = PyMongo()
jwt = JWTManager()


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "frontend"),
        static_folder=str(ROOT_DIR / "frontend"),
        static_url_path="",
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Enable CORS for API routes
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    jwt.init_app(app)

    @jwt.unauthorized_loader
    def unauthorized_response(callback):
        return jsonify(error="Authentication required. Please register or sign in to verify content."), 401

    @jwt.invalid_token_loader
    @jwt.expired_token_loader
    def expired_or_invalid_token(jwt_header, jwt_payload=None):
        return jsonify(error="Session expired or invalid. Please sign in again."), 401
    
    # Initialize MongoDB (graceful handling if server is not reachable locally yet)
    try:
        mongo.init_app(app)
    except Exception as e:
        app.logger.warning(f"PyMongo init warning: {e}")

    # Register API Blueprints
    from routes.auth_routes import auth_bp
    from routes.audit_routes import audit_bp
    from routes.verification_routes import verification_bp
    from routes.media_routes import media_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(audit_bp, url_prefix="/api/audits")
    app.register_blueprint(verification_bp, url_prefix="/api/audits")
    app.register_blueprint(media_bp, url_prefix="/api/audits")

    # Frontend Page Routes
    @app.get("/")
    def landing_page():
        return render_template("index.html")

    @app.get("/uploads/<path:filename>")
    def uploaded_media_file(filename):
        return send_from_directory(Config.UPLOAD_FOLDER, filename)

    @app.get("/<page>.html")
    def frontend_page(page):
        allowed_pages = {
            "index", "login", "register", "forgot-password", "dashboard", "upload", "analysis", "report", "history"
        }
        if page not in allowed_pages:
            return jsonify(error="Page not found"), 404
        return render_template(f"{page}.html")

    # Health Check API
    @app.get("/api/health")
    def health():
        database_status = "unavailable"
        try:
            if mongo.cx:
                mongo.cx.admin.command("ping")
                database_status = "connected"
        except (PyMongoError, AttributeError, Exception):
            database_status = "unavailable"
            
        status = "ok" if database_status == "connected" else "degraded"
        return jsonify(
            status=status,
            database=database_status,
            service="TruthLens AI Backend",
            version="2.0"
        ), 200

    return app


app = create_app()

if __name__ == "__main__":
    debug_mode = app.config.get("DEBUG", True)
    app.run(host="127.0.0.1", port=5000, debug=debug_mode, use_reloader=False)
