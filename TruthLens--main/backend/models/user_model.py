import time
from datetime import datetime
from pathlib import Path
import json
import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from pymongo.errors import PyMongoError

LOCAL_USERS_FILE = Path(__file__).resolve().parent.parent / "uploads" / "local_users.json"
_USER_MONGO_DOWN_UNTIL = 0.0


def _user_mongo_usable(db):
    if db is None:
        return False
    return time.monotonic() >= _USER_MONGO_DOWN_UNTIL


def _mark_user_mongo_down():
    global _USER_MONGO_DOWN_UNTIL
    _USER_MONGO_DOWN_UNTIL = time.monotonic() + 30.0

def _load_local_users():
    if LOCAL_USERS_FILE.exists():
        try:
            with open(LOCAL_USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_local_users(data):
    try:
        LOCAL_USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOCAL_USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

class UserModel:
    @staticmethod
    def create_user(db, name: str, email: str, password: str):
        normalized_email = email.lower().strip()
        
        if _user_mongo_usable(db):
            try:
                if db.users.find_one({"email": normalized_email}):
                    return None, "User with this email already exists"
                password_hash = generate_password_hash(password)
                now = datetime.utcnow()
                user_doc = {
                    "name": name.strip(),
                    "email": normalized_email,
                    "password_hash": password_hash,
                    "role": "investigator",
                    "created_at": now.isoformat(),
                    "updated_at": now.isoformat()
                }
                res = db.users.insert_one(user_doc)
                user_doc["_id"] = str(res.inserted_id)
                user_doc.pop("password_hash", None)
                return user_doc, None
            except (PyMongoError, Exception):
                _mark_user_mongo_down()

        # File-backed fallback
        local_users = _load_local_users()
        if normalized_email in local_users:
            return None, "User with this email already exists"
            
        uid = str(uuid.uuid4())
        u = {
            "_id": uid,
            "name": name.strip(),
            "email": normalized_email,
            "password_hash": generate_password_hash(password),
            "role": "investigator"
        }
        local_users[normalized_email] = u
        _save_local_users(local_users)
        return {"_id": uid, "name": u["name"], "email": u["email"], "role": u["role"]}, None

    @staticmethod
    def create_or_get_google_user(db, name: str, email: str, google_id: str = None):
        normalized_email = email.lower().strip()
        display_name = name.strip() if name else normalized_email.split("@")[0].capitalize()

        if _user_mongo_usable(db):
            try:
                user = db.users.find_one({"email": normalized_email})
                if user:
                    user["_id"] = str(user["_id"])
                    user.pop("password_hash", None)
                    return user, None

                now = datetime.utcnow()
                user_doc = {
                    "name": display_name,
                    "email": normalized_email,
                    "password_hash": None,
                    "role": "investigator",
                    "auth_provider": "google",
                    "google_id": google_id,
                    "created_at": now.isoformat(),
                    "updated_at": now.isoformat()
                }
                res = db.users.insert_one(user_doc)
                user_doc["_id"] = str(res.inserted_id)
                user_doc.pop("password_hash", None)
                return user_doc, None
            except (PyMongoError, Exception):
                _mark_user_mongo_down()

        # File-backed fallback
        local_users = _load_local_users()
        if normalized_email in local_users:
            u = local_users[normalized_email]
            return {"_id": u["_id"], "name": u["name"], "email": u["email"], "role": u.get("role", "investigator")}, None

        uid = str(uuid.uuid4())
        u = {
            "_id": uid,
            "name": display_name,
            "email": normalized_email,
            "password_hash": None,
            "role": "investigator",
            "auth_provider": "google",
            "google_id": google_id
        }
        local_users[normalized_email] = u
        _save_local_users(local_users)
        return {"_id": uid, "name": u["name"], "email": u["email"], "role": u["role"]}, None

    @staticmethod
    def verify_credentials(db, email: str, password: str):
        normalized_email = email.lower().strip()
        
        if _user_mongo_usable(db):
            try:
                user = db.users.find_one({"email": normalized_email})
                if user and check_password_hash(user["password_hash"], password):
                    return {
                        "_id": str(user["_id"]),
                        "name": user.get("name"),
                        "email": user.get("email"),
                        "role": user.get("role", "investigator")
                    }, None
                elif user:
                    return None, "Invalid email or password"
            except (PyMongoError, Exception):
                _mark_user_mongo_down()

        # File-backed check
        local_users = _load_local_users()
        u = local_users.get(normalized_email)
        if u and check_password_hash(u["password_hash"], password):
            return {"_id": u["_id"], "name": u["name"], "email": u["email"], "role": u["role"]}, None
            
        return None, "Invalid email or password"

    @staticmethod
    def get_by_id(db, user_id: str):
        if _user_mongo_usable(db):
            try:
                user = db.users.find_one({"_id": ObjectId(user_id)})
                if user:
                    user["_id"] = str(user["_id"])
                    user.pop("password_hash", None)
                    return user
            except (PyMongoError, Exception):
                _mark_user_mongo_down()
                
        local_users = _load_local_users()
        for u in local_users.values():
            if u["_id"] == user_id:
                return {"_id": u["_id"], "name": u["name"], "email": u["email"], "role": u["role"]}
        return None

