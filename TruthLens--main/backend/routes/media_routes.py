from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from models.audit_model import AuditModel
from services.image_detection_service import ImageDetectionService
from services.video_detection_service import VideoDetectionService
from services.audio_detection_service import AudioDetectionService
from services.provenance_service import ProvenanceService

media_bp = Blueprint("media", __name__)

def get_db():
    from app import mongo
    return mongo.db

@media_bp.post("/<audit_id>/analyze-media")
@jwt_required()
def analyze_media(audit_id):
    db = get_db()
    if db is None:
        return jsonify(error="Audit storage is unavailable."), 503

    audit = AuditModel.get_audit(db, audit_id)
    if not audit or str(audit.get("user_id")) != str(get_jwt_identity()):
        return jsonify(error="Audit not found."), 404

    media_type = audit.get("input_type")
    media_path = audit.get("uploaded_media")

    if not media_path:
        return jsonify(error="No media file associated with this audit."), 400

    if media_type == "image":
        media_analysis = ImageDetectionService.analyze_image(media_path)
    elif media_type == "document":
        from services.document_detection_service import DocumentDetectionService
        media_analysis = DocumentDetectionService.analyze_document(media_path)
    elif media_type == "video":
        media_analysis = VideoDetectionService.analyze_video(media_path)
    elif media_type == "audio":
        media_analysis = AudioDetectionService.analyze_audio(media_path)
    else:
        return jsonify(error="Input type is not a supported media file."), 400

    provenance = ProvenanceService.inspect_provenance(media_path)

    updates = {
        "media_analysis": media_analysis,
        "provenance": provenance,
        "updated_at": datetime.utcnow()
    }
    AuditModel.update_audit(db, audit_id, updates)

    return jsonify(message="Media analysis completed.", analysis=media_analysis, provenance=provenance), 200
