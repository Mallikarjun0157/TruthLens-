from flask import Blueprint, jsonify
from datetime import datetime
from models.audit_model import AuditModel
from services.investigation_coordinator import run_audit_investigation

verification_bp = Blueprint("verification", __name__)

def get_db():
    from app import mongo
    return mongo.db

@verification_bp.post("/<audit_id>/verify")
def start_verification(audit_id):
    db = get_db()
    if db is None:
        return jsonify(message="Verification simulated in local mock mode."), 200

    audit = AuditModel.get_audit(db, audit_id)
    if not audit:
        return jsonify(error="Audit not found."), 404

    AuditModel.update_audit(db, audit_id, {"status": "processing"})

    results = run_audit_investigation(audit)

    updates = {
        "status": "completed",
        "title": results.get("title") or audit.get("title"),
        "extracted_claims": results["extracted_claims"],
        "source_evidence": results["source_evidence"],
        "fact_verification": results["fact_verification"],
        "media_analysis": results.get("media_analysis"),
        "provenance": results.get("provenance"),
        "media_url": results.get("media_url"),
        "completed_at": datetime.utcnow()
    }
    AuditModel.update_audit(db, audit_id, updates)

    return jsonify(message="Verification completed.", results=results), 200
