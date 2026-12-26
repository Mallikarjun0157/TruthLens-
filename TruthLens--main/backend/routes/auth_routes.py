import re
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import timedelta
from models.user_model import UserModel

auth_bp = Blueprint("auth", __name__)

def get_db():
    from app import mongo
    return mongo.db

@auth_bp.post("/register")
def register():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify(error="Name, email, and password are required."), 400

    if not re.fullmatch(r"[A-Za-z]+(?:\s+[A-Za-z]+)*", name):
        return jsonify(error="Full name must contain only letters and spaces (no digits or special characters)."), 400

    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters long."), 400

    db = get_db()
    if db is None:
        # Development mode without active DB
        return jsonify(message="Registration successful (dev mock mode).", user={"name": name, "email": email}), 201

    user, err = UserModel.create_user(db, name, email, password)
    if err:
        return jsonify(error=err), 400

    return jsonify(message="Registration successful.", user=user), 201


@auth_bp.post("/login")
def login():
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify(error="Email and password are required."), 400

    db = get_db()
    if db is None:
        # Development mode fallback if DB offline
        token = create_access_token(identity=email, expires_delta=timedelta(hours=1))
        return jsonify(access_token=token, user={"name": "Investigator", "email": email}), 200

    user, err = UserModel.verify_credentials(db, email, password)
    if err:
        return jsonify(error=err), 401

    token = create_access_token(identity=user["_id"], additional_claims={"email": user["email"]}, expires_delta=timedelta(hours=1))
    return jsonify(access_token=token, user=user), 200


@auth_bp.get("/me")
@jwt_required()
def get_me():
    user_id = get_jwt_identity()
    db = get_db()
    if db is None:
        return jsonify(user={"_id": user_id, "name": "Investigator"}), 200

    user = UserModel.get_by_id(db, user_id)
    if not user:
        return jsonify(error="User not found."), 404

    return jsonify(user=user), 200


@auth_bp.post("/logout")
def logout():
    return jsonify(message="Logged out successfully."), 200


@auth_bp.post("/forgot-password")
def forgot_password():
    import os
    import smtplib
    from email.message import EmailMessage

    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify(error="Email address is required."), 400

    db = get_db()
    raw_token = UserModel.create_password_reset_token(db, email)

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if raw_token and smtp_host and smtp_user and smtp_pass:
        try:
            msg = EmailMessage()
            msg["Subject"] = "TruthLens AI - Password Reset Token"
            msg["From"] = os.getenv("SMTP_FROM", smtp_user)
            msg["To"] = email
            msg.set_content(
                f"Use this token within 15 minutes to reset your TruthLens AI password:\n\n{raw_token}\n"
            )
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        except Exception as e:
            current_app.logger.warning(f"Failed to send reset email: {e}")

    resp = {
        "message": "If an account with that email exists, password reset instructions have been generated."
    }
    if raw_token and current_app.config.get("ENV", "development") != "production":
        resp["reset_token"] = raw_token

    return jsonify(resp), 200


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not email or not token or not new_password:
        return jsonify(error="Email, reset token, and new password are required."), 400

    if len(new_password) < 8:
        return jsonify(error="Password must be at least 8 characters long."), 400

    db = get_db()
    ok, err = UserModel.reset_password_with_token(db, email, token, new_password)
    if not ok:
        return jsonify(error=err or "Invalid or expired reset token."), 400

    return jsonify(message="Password has been reset successfully. You can now sign in."), 200
