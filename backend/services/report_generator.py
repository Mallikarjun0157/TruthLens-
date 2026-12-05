from datetime import datetime

class ReportGeneratorService:
    @staticmethod
    def compile_report(audit_doc: dict) -> dict:
        """Compiles finalized audit report structure (Section 9.7)."""
        return {
            "audit_id": str(audit_doc.get("_id")),
            "title": audit_doc.get("title"),
            "input_type": audit_doc.get("input_type"),
            "summary": audit_doc.get("fact_verification", {}),
            "claims": audit_doc.get("extracted_claims", []),
            "evidence": audit_doc.get("source_evidence", []),
            "media_analysis": audit_doc.get("media_analysis"),
            "provenance": audit_doc.get("provenance"),
            "generated_at": datetime.utcnow().isoformat()
        }
