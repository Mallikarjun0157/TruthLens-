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
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify(error="Name, email, and password are required."), 400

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
