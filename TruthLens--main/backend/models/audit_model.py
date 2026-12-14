import time
from datetime import datetime
from pathlib import Path
import json
import uuid
from bson import ObjectId
from pymongo.errors import PyMongoError
from utils.helpers import serialize_mongo

LOCAL_AUDITS_FILE = Path(__file__).resolve().parent.parent / "uploads" / "local_audits.json"
_MONGO_DOWN_UNTIL = 0.0


def _mongo_usable(db):
    global _MONGO_DOWN_UNTIL
    if db is None:
        return False
    now = time.monotonic()
    if now < _MONGO_DOWN_UNTIL:
        return False
    return True


def _mark_mongo_down():
    global _MONGO_DOWN_UNTIL
    _MONGO_DOWN_UNTIL = time.monotonic() + 30.0

def _load_local_audits():
    if LOCAL_AUDITS_FILE.exists():
        try:
            with open(LOCAL_AUDITS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_local_audits(data):
    try:
        LOCAL_AUDITS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOCAL_AUDITS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

class AuditModel:
    @staticmethod
    def create_audit(db, user_id, input_type: str, content: str = None, media_path: str = None):
        now = datetime.utcnow()
        audit_doc = {
            "user_id": str(user_id) if user_id else None,
            "title": (content[:80] + "...") if content and len(content) > 80 else (content or f"Audit of {input_type}"),
            "input_type": input_type,
            "original_text": content if input_type == "text" else None,
            "original_url": content if input_type == "url" else None,
            "uploaded_media": media_path,
            "status": "pending",
            "extracted_claims": [],
            "source_evidence": [],
            "fact_verification": {
                "verdict": "PENDING",
                "explanation": "Queued for forensic investigation.",
                "confidence": None
            },
            "media_analysis": None,
            "provenance": None,
            "source_timeline": [],
            "final_report": None,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "completed_at": None
        }

        if _mongo_usable(db):
            try:
                res = db.audits.insert_one(audit_doc)
                audit_doc["_id"] = str(res.inserted_id)
                # Also save to local backup
                local_data = _load_local_audits()
                local_data[audit_doc["_id"]] = serialize_mongo(audit_doc)
                _save_local_audits(local_data)
                return serialize_mongo(audit_doc)
            except (PyMongoError, Exception):
                _mark_mongo_down()

        # File-backed local store
        doc_id = str(uuid.uuid4())
        audit_doc["_id"] = doc_id
        local_data = _load_local_audits()
        local_data[doc_id] = serialize_mongo(audit_doc)
        _save_local_audits(local_data)
        return serialize_mongo(audit_doc)

    @staticmethod
    def get_audit(db, audit_id: str):
        if _mongo_usable(db):
            try:
                doc = db.audits.find_one({"_id": ObjectId(audit_id)})
                if doc:
                    return serialize_mongo(doc)
            except (PyMongoError, Exception):
                _mark_mongo_down()
        local_data = _load_local_audits()
        return serialize_mongo(local_data.get(audit_id))

    @staticmethod
    def list_audits(db, user_id=None, limit=50):
        if _mongo_usable(db):
            try:
                query = {}
                if user_id:
                    query["user_id"] = str(user_id)
                docs = list(db.audits.find(query).sort("created_at", -1).limit(limit))
                return serialize_mongo(docs)
            except (PyMongoError, Exception):
                _mark_mongo_down()
        local_data = _load_local_audits()
        audits_list = list(local_data.values())
        if user_id is not None:
            audits_list = [a for a in audits_list if str(a.get("user_id")) == str(user_id)]
        audits_list.sort(key=lambda a: a.get("created_at", ""), reverse=True)
        return serialize_mongo(audits_list[:limit])

    @staticmethod
    def update_audit(db, audit_id: str, updates: dict):
        updates["updated_at"] = datetime.utcnow().isoformat()
        if _mongo_usable(db):
            try:
                res = db.audits.update_one({"_id": ObjectId(audit_id)}, {"$set": updates})
                if res.matched_count > 0:
                    local_data = _load_local_audits()
                    if audit_id in local_data:
                        local_data[audit_id].update(serialize_mongo(updates))
                        _save_local_audits(local_data)
                    return True
            except (PyMongoError, Exception):
                _mark_mongo_down()
        local_data = _load_local_audits()
        if audit_id in local_data:
            local_data[audit_id].update(serialize_mongo(updates))
            _save_local_audits(local_data)
            return True
        return False

    @staticmethod
    def delete_audit(db, audit_id: str, user_id=None):
        if _mongo_usable(db):
            try:
                query = {"_id": ObjectId(audit_id)}
                if user_id is not None:
                    query["user_id"] = str(user_id)
                res = db.audits.delete_one(query)
                if res.deleted_count > 0:
                    local_data = _load_local_audits()
                    local_data.pop(audit_id, None)
                    _save_local_audits(local_data)
                    return True
            except (PyMongoError, Exception):
                _mark_mongo_down()
        local_data = _load_local_audits()
        existing = local_data.get(audit_id)
        if not existing:
            return False
        if user_id is not None and str(existing.get("user_id")) != str(user_id):
            return False
        local_data.pop(audit_id, None)
        _save_local_audits(local_data)
        return True

