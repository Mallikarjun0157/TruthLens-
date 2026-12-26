import os
from datetime import datetime
from services.fact_checker import FactCheckerService
from services.image_detection_service import ImageDetectionService
from services.video_detection_service import VideoDetectionService
from services.audio_detection_service import AudioDetectionService
from services.provenance_service import ProvenanceService

def run_audit_investigation(audit: dict) -> dict:
    """Coordinates investigation based on audit input type (text, url, image, video, audio)."""
    input_type = audit.get("input_type", "text")
    media_path = audit.get("uploaded_media")

    # ── Image Forensics Workflow ──
    if input_type == "image":
        media_res = ImageDetectionService.analyze_image(media_path)
        prov_res = ProvenanceService.inspect_provenance(media_path)

        verdict = media_res.get("verdict", "UNVERIFIED")
        classification = media_res.get("classification", "Inconclusive")
        explanation = media_res.get("explanation", "Image forensic inspection completed.")
        confidence = media_res.get("confidence")
        filename = media_res.get("filename") or os.path.basename(media_path or "image.jpg")

        claims = [
            {
                "claim": f"Visual authenticity and real-world camera capture provenance of '{filename}'.",
                "verifiable": True,
                "keywords": [media_res.get("format", "image"), classification]
            }
        ]

        evidence = [
            {
                "source_name": f"Digital Forensics: {media_res['model']['name']}",
                "source_url": "#media-forensics",
                "published_at": "Forensic Inspection",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": f"Classification: '{classification}'. {explanation}",
                "relationship_to_claim": "supports" if verdict == "VERIFIED" else "contradicts",
                "source_type": "media_forensics"
            }
        ]

        # If AI generation was detected
        if prov_res.get("is_ai_generated") or classification == "Potentially AI-generated":
            evidence.append({
                "source_name": "C2PA / IPTC Algorithmic Media Manifest",
                "source_url": "https://c2pa.org",
                "published_at": "Synthetic Media Manifest",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": prov_res.get("notes") or "Standard IPTC digitalSourceType indicates trainedAlgorithmicMedia (synthetic AI generation).",
                "relationship_to_claim": "contradicts",
                "source_type": "content_credentials"
            })
        elif prov_res.get("c2pa_detected"):
            evidence.append({
                "source_name": "C2PA Content Credentials Manifest",
                "source_url": "https://c2pa.org",
                "published_at": "Cryptographic Manifest",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": "Cryptographic Content Credentials manifest verified. Provenance history is attached to media.",
                "relationship_to_claim": "supports",
                "source_type": "content_credentials"
            })

        cam = media_res.get("camera_provenance", {})
        if cam.get("has_hardware_sensor"):
            evidence.append({
                "source_name": "Hardware Sensor Provenance (EXIF)",
                "source_url": "#camera-metadata",
                "published_at": cam.get("date_taken") or "Hardware Sensor Record",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": f"Camera hardware capture verified: {cam.get('make', '')} {cam.get('model', '')}. Timestamp: {cam.get('date_taken', 'Recorded in EXIF')}.",
                "relationship_to_claim": "supports",
                "source_type": "camera_sensor"
            })

        fact_verification = {
            "verdict": verdict,
            "explanation": explanation,
            "confidence": confidence,
            "limitations": media_res.get("limitations", [])
        }

        media_url = f"/uploads/{filename}" if media_path else None

        return {
            "title": f"Image Audit: {filename}",
            "extracted_claims": claims,
            "source_evidence": evidence,
            "fact_verification": fact_verification,
            "media_analysis": media_res,
            "provenance": prov_res,
            "media_url": media_url
        }

    # ── Video Forensics Workflow ──
    if input_type == "video":
        media_res = VideoDetectionService.analyze_video(media_path)
        prov_res = ProvenanceService.inspect_provenance(media_path)

        verdict = media_res.get("verdict", "UNVERIFIED")
        classification = media_res.get("classification", "Not analyzed")
        explanation = media_res.get("explanation", "Video forensic inspection completed.")
        confidence = media_res.get("confidence")
        filename = media_res.get("filename") or os.path.basename(media_path or "video.mp4")

        claims = [
            {
                "claim": f"Visual, temporal, and provenance authenticity of video '{filename}'.",
                "verifiable": True,
                "keywords": ["MP4", classification] + (media_res.get("suspected_ai_models") or [])
            }
        ]

        evidence = [
            {
                "source_name": f"Video Forensics: {media_res['model']['name']}",
                "source_url": "#video-forensics",
                "published_at": "Forensic Inspection",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": f"Classification: '{classification}'. {explanation}",
                "relationship_to_claim": "supports" if verdict == "VERIFIED" else "contradicts",
                "source_type": "media_forensics"
            }
        ]

        if prov_res.get("is_ai_generated") or classification == "Potentially AI-generated":
            evidence.append({
                "source_name": "AI Video Model / Provenance Manifest",
                "source_url": "https://c2pa.org",
                "published_at": "Synthetic Media Manifest",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": prov_res.get("notes") or "AI-generated video indicators detected.",
                "relationship_to_claim": "contradicts",
                "source_type": "content_credentials"
            })
        elif prov_res.get("c2pa_detected"):
            evidence.append({
                "source_name": "C2PA Content Credentials Manifest",
                "source_url": "https://c2pa.org",
                "published_at": "Content Credentials",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": prov_res.get("notes") or "C2PA Content Credentials metadata attached.",
                "relationship_to_claim": "supports",
                "source_type": "content_credentials"
            })

        cont_prov = media_res.get("container_provenance") or {}
        if cont_prov.get("camera_brand") or cont_prov.get("creation_time"):
            evidence.append({
                "source_name": "MP4 Container Provenance",
                "source_url": "#video-metadata",
                "published_at": cont_prov.get("creation_time") or "Container Record",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": f"Source: {cont_prov.get('camera_brand') or 'Standard MP4'}, Brand: {cont_prov.get('major_brand') or 'mp4'}, Created: {cont_prov.get('creation_time') or 'Not recorded'}.",
                "relationship_to_claim": "supports" if cont_prov.get("camera_brand") else "contextual",
                "source_type": "container_metadata"
            })

        media_url = f"/uploads/{filename}" if media_path else None

        return {
            "title": f"Video Audit: {filename}",
            "extracted_claims": claims,
            "source_evidence": evidence,
            "fact_verification": {
                "verdict": verdict,
                "explanation": explanation,
                "confidence": confidence,
                "limitations": media_res.get("limitations", [])
            },
            "media_analysis": media_res,
            "provenance": prov_res,
            "media_url": media_url
        }

    # ── Audio Forensics Workflow ──
    if input_type == "audio":
        media_res = AudioDetectionService.analyze_audio(media_path)
        prov_res = ProvenanceService.inspect_provenance(media_path)
        filename = os.path.basename(media_path or "audio")
        media_url = f"/uploads/{filename}" if media_path else None
        return {
            "title": f"Audio Audit: {filename}",
            "extracted_claims": [{
                "claim": f"Audio authenticity of '{filename}'.",
                "verifiable": False,
                "keywords": ["audio"]
            }],
            "source_evidence": [],
            "fact_verification": {
                "verdict": "UNVERIFIED",
                "explanation": (media_res.get("indicators") or [{}])[0].get("description", "Audio forensics not yet available."),
                "confidence": None,
                "limitations": media_res.get("limitations", [])
            },
            "media_analysis": media_res,
            "provenance": prov_res,
            "media_url": media_url
        }

    # ── Document Forensics & Fact-Checking Workflow ──
    if input_type == "document":
        from services.document_detection_service import DocumentDetectionService
        doc_res = DocumentDetectionService.analyze_document(media_path)
        filename = doc_res.get("filename") or os.path.basename(media_path or "document.pdf")
        media_url = f"/uploads/{filename}" if media_path else None

        return {
            "title": f"Document Audit: {filename}",
            "extracted_claims": doc_res.get("extracted_claims", []),
            "source_evidence": doc_res.get("source_evidence", []),
            "fact_verification": {
                "verdict": doc_res.get("verdict", "UNVERIFIED"),
                "explanation": doc_res.get("explanation", "Document analysis completed."),
                "confidence": doc_res.get("confidence"),
                "limitations": doc_res.get("limitations") or ["Document content, safety, and claims audited."]
            },
            "media_analysis": doc_res,
            "provenance": {"document_metadata": doc_res.get("metadata", {})},
            "media_url": media_url
        }

    # ── Text & URL Verification Workflow ──
    content = audit.get("original_url") if input_type == "url" else (audit.get("original_text") or audit.get("title", ""))
    checker = FactCheckerService()
    results = checker.verify_content(content, input_type=input_type)

    return {
        "title": results.get("title") or audit.get("title"),
        "extracted_claims": results["extracted_claims"],
        "source_evidence": results["source_evidence"],
        "fact_verification": results["fact_verification"],
        "media_analysis": None,
        "provenance": None,
        "media_url": None
    }
