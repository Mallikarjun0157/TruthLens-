from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import os

from models.audit_model import AuditModel
from utils.file_validator import validate_and_save_upload
from utils.security import is_safe_url, sanitize_text

audit_bp = Blueprint("audits", __name__)

def get_db():
    from app import mongo
    return mongo.db


def get_owned_audit(db, audit_id, user_id):
    audit = AuditModel.get_audit(db, audit_id)
    if not audit or str(audit.get("user_id")) != str(user_id):
        return None
    return audit

@audit_bp.post("")
@jwt_required()
def create_audit():
    user_id = get_jwt_identity()
    input_type = request.form.get("input_type") or (request.json or {}).get("input_type", "text")
    
    content = None
    media_path = None

    if input_type == "text":
        content = sanitize_text((request.json or {}).get("content", ""))
        if not content:
            return jsonify(error="Content text is required for text audits."), 400
            
    elif input_type == "url":
        content = (request.json or {}).get("content", "").strip()
        if not is_safe_url(content):
            return jsonify(error="Invalid or prohibited URL. Localhost and private IP addresses are blocked."), 400
            
    elif input_type in ("image", "video", "audio", "document"):
        if "media_file" not in request.files:
            return jsonify(error="No media file uploaded."), 400
        file = request.files["media_file"]
        upload_dir = current_app.config["UPLOAD_FOLDER"]
        ok, res = validate_and_save_upload(file, input_type, upload_dir)
        if not ok:
            return jsonify(error=res), 400
        media_path = res
        content = file.filename
    else:
        return jsonify(error=f"Unsupported input type '{input_type}'."), 400

    db = get_db()
    if db is None:
        return jsonify(error="Audit storage is unavailable. Please try again when MongoDB is connected."), 503

    audit = AuditModel.create_audit(db, user_id, input_type, content, media_path)
    return jsonify(audit_id=audit["_id"], status="pending"), 201


@audit_bp.post("/quick-analyze")
@jwt_required()
def quick_analyze():
    """Instant file analysis: immediately verifies whether an uploaded file is VERIFIED or UNVERIFIED."""
    user_id = get_jwt_identity()
    if "media_file" not in request.files:
        return jsonify(error="No file uploaded."), 400

    file = request.files["media_file"]
    if not file or not file.filename:
        return jsonify(error="Empty file provided."), 400

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    input_type = "image"
    if ext in ("mp4",):
        input_type = "video"
    elif ext in ("mp3", "wav"):
        input_type = "audio"
    elif ext in ("pdf", "docx", "doc", "txt", "csv", "md"):
        input_type = "document"

    ok, res = validate_and_save_upload(file, input_type, upload_dir)
    if not ok:
        return jsonify(error=res), 400

    media_path = res

    # Create audit record so it's tracked in database/history
    db = get_db()
    audit = AuditModel.create_audit(db, user_id, input_type, file.filename, media_path)

    # Execute full forensic investigation immediately
    from services.investigation_coordinator import run_audit_investigation
    investigation = run_audit_investigation(audit)

    updates = {
        "status": "completed",
        "title": investigation.get("title") or audit.get("title"),
        "extracted_claims": investigation["extracted_claims"],
        "source_evidence": investigation["source_evidence"],
        "fact_verification": investigation["fact_verification"],
        "media_analysis": investigation.get("media_analysis"),
        "provenance": investigation.get("provenance"),
        "media_url": investigation.get("media_url"),
        "completed_at": datetime.utcnow()
    }
    AuditModel.update_audit(db, audit["_id"], updates)

    return jsonify(
        audit_id=audit["_id"],
        filename=file.filename,
        input_type=input_type,
        verdict=investigation["fact_verification"]["verdict"],
        classification=(investigation.get("media_analysis") or {}).get("classification", "Completed"),
        confidence=investigation["fact_verification"].get("confidence"),
        explanation=investigation["fact_verification"].get("explanation"),
        media_url=investigation.get("media_url"),
        media_analysis=investigation.get("media_analysis"),
        provenance=investigation.get("provenance")
    ), 200


@audit_bp.get("")
@jwt_required()
def list_audits():
    user_id = get_jwt_identity()
    db = get_db()
    audits = AuditModel.list_audits(db, user_id=user_id)
    return jsonify(audits=audits), 200


@audit_bp.get("/<audit_id>")
@jwt_required()
def get_audit(audit_id):
    db = get_db()
    audit = get_owned_audit(db, audit_id, get_jwt_identity())
    if not audit:
        return jsonify(error="Audit not found."), 404

    # If audit is still pending when queried, auto-run verification
    if audit.get("status") in ("pending", "processing"):
        from services.investigation_coordinator import run_audit_investigation
        from datetime import datetime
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
        audit = AuditModel.get_audit(db, audit_id)

    return jsonify(audit=audit), 200


@audit_bp.delete("/<audit_id>")
@jwt_required()
def delete_audit(audit_id):
    db = get_db()
    user_id = get_jwt_identity()
    audit = get_owned_audit(db, audit_id, user_id)
    if not audit:
        return jsonify(error="Audit not found."), 404

    ok = AuditModel.delete_audit(db, audit_id, user_id=user_id)
    if not ok:
        return jsonify(error="Audit not found or could not be deleted."), 404

    return jsonify(message="Audit deleted successfully."), 200


@audit_bp.get("/<audit_id>/status")
@jwt_required()
def get_status(audit_id):
    db = get_db()
    if db is None:
        return jsonify(error="Audit storage is unavailable."), 503

    audit = get_owned_audit(db, audit_id, get_jwt_identity())
    if not audit:
        return jsonify(error="Audit not found."), 404

    status_val = audit.get("status", "pending")
    stage_map = {"pending": "extract", "processing": "compare", "completed": "report"}
    return jsonify(status=status_val, stage=stage_map.get(status_val, "compare")), 200


@audit_bp.get("/<audit_id>/report")
@jwt_required()
def get_report(audit_id):
    db = get_db()
    audit = get_owned_audit(db, audit_id, get_jwt_identity())
    if not audit:
        return jsonify(error="Audit not found."), 404

    if audit.get("status") in ("pending", "processing"):
        from services.investigation_coordinator import run_audit_investigation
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
        audit = AuditModel.get_audit(db, audit_id)

    from services.report_generator import ReportGeneratorService
    report = ReportGeneratorService.compile_report(audit)
    return jsonify(report=report), 200


@audit_bp.get("/<audit_id>/sources")
@jwt_required()
def get_sources(audit_id):
    db = get_db()
    if db is None:
        return jsonify(error="Audit storage is unavailable."), 503

    audit = get_owned_audit(db, audit_id, get_jwt_identity())
    if not audit:
        return jsonify(error="Audit not found."), 404

    return jsonify(sources=audit.get("source_evidence", [])), 200


@audit_bp.get("/<audit_id>/timeline")
@jwt_required()
def get_timeline(audit_id):
    db = get_db()
    if db is None:
        return jsonify(error="Audit storage is unavailable."), 503

    audit = get_owned_audit(db, audit_id, get_jwt_identity())
    if not audit:
        return jsonify(error="Audit not found."), 404

    return jsonify(timeline=audit.get("source_timeline", [])), 200
