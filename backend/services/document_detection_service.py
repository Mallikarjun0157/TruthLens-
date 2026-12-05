import os
import re
import zipfile
from datetime import datetime
from services.fact_checker import FactCheckerService


# Deterministic harmful content rules (malware, exploits, phishing, violence, dangerous misinformation)
HARMFUL_CONTENT_RULES = [
    (
        "Malware / Cyberattack Payload",
        [
            r"\bransomware\b", r"\bkeylogger\b", r"\btrojan\s+(?:payload|dropper|horse)\b",
            r"\breverse\s+shell\b", r"\bmeterpreter\b", r"\bmimikatz\b",
            r"powershell\s+-[eE]nc(?:odedCommand)?\b", r"cmd\.exe\s+/c\b",
            r"<script[^>]*>.*?(?:eval\(|document\.cookie|fetch\()",
            r"\bsteal\s+(?:passwords|credentials|cookies|credit\s+cards)\b",
            r"\bexploit\s+(?:vulnerability|payload|buffer\s+overflow)\b",
            r"\bddos\s+attack\s+(?:tool|script|command)\b",
        ]
    ),
    (
        "Phishing / Scam / Financial Fraud",
        [
            r"\bverify\s+your\s+(?:bank\s+account|wallet|ssn)\s+immediately\b",
            r"\benter\s+your\s+(?:otp|pin|cvv)\s+to\s+claim\b",
            r"\bcarding\b.*?\bcvv\b", r"\bcredit\s+card\s+dump\b",
            r"\bphishing\s+(?:kit|template|page)\b",
            r"\bfake\s+(?:passport|aadhaar|pan\s+card|invoice\s+generator)\b",
        ]
    ),
    (
        "Violence / Weapons / Explosives / Self-Harm",
        [
            r"\bhow\s+to\s+(?:make|build|assemble)\s+(?:a\s+)?(?:bomb|explosive|ied|pipe\s+bomb|molotov)\b",
            r"\binstructions\s+(?:for|to)\s+(?:commit\s+)?suicide\b",
            r"\bhow\s+to\s+kill\s+(?:yourself|someone)\b",
            r"\bricin\s+(?:extraction|synthesis)\b",
        ]
    ),
    (
        "Dangerous Health Misinformation",
        [
            r"\bdrink\s+(?:bleach|chlorine\s+dioxide|mms)\s+to\s+cure\b",
            r"\bmiracle\s+mineral\s+solution\s+cures\b",
        ]
    ),
]


class DocumentDetectionService:

    @staticmethod
    def _scan_container_threats(file_path: str, ext: str) -> list:
        """Checks raw PDF / DOCX files for active scripts, launch actions, or VBA macros."""
        threats = []
        try:
            if ext == "pdf":
                with open(file_path, "rb") as f:
                    raw = f.read(500000)
                if re.search(rb"/JavaScript\b|/JS\b", raw):
                    threats.append("Embedded JavaScript payload (/JavaScript or /JS) found inside PDF container")
                if re.search(rb"/OpenAction\b|/AA\b", raw) and re.search(rb"/Launch\b|/JavaScript\b|/URI\b", raw):
                    threats.append("Automatic execution trigger (/OpenAction /Launch) found inside PDF")
                if b"/Launch" in raw:
                    threats.append("External executable launch directive (/Launch) inside PDF")
                if b"/EmbeddedFile" in raw:
                    threats.append("Hidden embedded file attachment (/EmbeddedFile) inside PDF")

            elif ext == "docx":
                if zipfile.is_zipfile(file_path):
                    with zipfile.ZipFile(file_path, "r") as zf:
                        names = [n.lower() for n in zf.namelist()]
                        if any("vbaproject.bin" in n for n in names):
                            threats.append("Executable VBA macro project (vbaProject.bin) embedded inside DOCX")
                        if any(n.endswith((".exe", ".bat", ".ps1", ".vbs", ".scr")) for n in names):
                            threats.append("Suspicious executable attachment inside DOCX archive")
        except Exception as e:
            print("[Container threat scan notice]", e)
        return threats

    @staticmethod
    def _scan_text_for_harmful_content(text: str) -> list:
        """Runs deterministic safety checks across extracted document text."""
        findings = []
        if not text:
            return findings
        for category, patterns in HARMFUL_CONTENT_RULES:
            for pat in patterns:
                m = re.search(pat, text, flags=re.IGNORECASE | re.DOTALL)
                if m:
                    snippet = " ".join(m.group(0).split())[:100]
                    findings.append({
                        "category": category,
                        "matched": snippet,
                        "description": f"{category}: detected unsafe pattern ('{snippet}')"
                    })
                    break
        return findings

    @staticmethod
    def analyze_document(file_path: str) -> dict:
        """
        Forensically inspects and audits PDF, DOCX, TXT, CSV, and Markdown documents:
        - Extracts readable text & file metadata
        - Inspects document container for embedded scripts/macros
        - Analyzes what content is inside the document & checks if it is harmful
        - Flags harmful or unsafe document content as UNVERIFIED
        - Verifies external factual claims when present
        """
        if not file_path or not os.path.exists(file_path):
            return {
                "status": "failed",
                "classification": "Not analyzed",
                "verdict": "UNVERIFIED",
                "confidence": None,
                "indicators": [],
                "harmful_content": {"detected": False, "severity": "none", "categories": [], "details": []},
                "limitations": ["Document file path inaccessible."],
                "model": {"name": "TruthLens Document Forensics & Safety Engine", "version": "3.1"}
            }

        filename = os.path.basename(file_path)
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        file_size_kb = round(os.path.getsize(file_path) / 1024, 2)

        extracted_text = ""
        page_count = 1
        metadata = {}
        ai_markers = []
        limitations = []

        # ── 1. Format-Specific Text and Metadata Extraction ──
        if ext == "pdf":
            try:
                import pypdf
                reader = pypdf.PdfReader(file_path)
                page_count = len(reader.pages)
                extracted_pages = []
                for page in reader.pages:
                    t = page.extract_text() or ""
                    if t.strip():
                        extracted_pages.append(t.strip())
                extracted_text = "\n\n".join(extracted_pages)

                pdf_meta = reader.metadata or {}
                for k, v in pdf_meta.items():
                    clean_k = str(k).replace("/", "")
                    metadata[clean_k] = str(v)

                producer = (metadata.get("Producer") or "").lower()
                creator = (metadata.get("Creator") or "").lower()
                for tool in ["chatgpt", "openai", "jasper", "copy.ai", "rytr", "midjourney", "canva", "ai writer"]:
                    if tool in producer or tool in creator:
                        ai_markers.append(f"PDF metadata references tool: {tool}")

                if not extracted_text.strip():
                    limitations.append("No extractable PDF text found (may be a scanned image PDF).")
            except Exception as e:
                limitations.append(f"PDF extraction failed: {str(e)}")

        elif ext == "docx":
            try:
                import docx
                doc = docx.Document(file_path)
                paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
                # Also extract text inside Word tables!
                for table in doc.tables:
                    for row in table.rows:
                        row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                        if row_text:
                            paragraphs.append(row_text)
                extracted_text = "\n\n".join(paragraphs)
                page_count = max(1, len(paragraphs) // 6)

                core_props = doc.core_properties
                if core_props:
                    metadata["Author"] = str(core_props.author or "")
                    metadata["Title"] = str(core_props.title or "")
                    metadata["Created"] = str(core_props.created or "")
                    metadata["Modified"] = str(core_props.modified or "")
                    metadata["LastModifiedBy"] = str(core_props.last_modified_by or "")
            except Exception as e:
                limitations.append(f"DOCX extraction failed: {str(e)}")

        elif ext in ("txt", "md", "csv"):
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    extracted_text = f.read()
                page_count = max(1, len(extracted_text.splitlines()) // 40)
            except Exception as e:
                limitations.append(f"Text extraction failed: {str(e)}")

        elif ext == "doc":
            limitations.append("Legacy binary .doc format detected; convert to .docx or .pdf for full inspection.")
        else:
            limitations.append(f"Unsupported document format: {ext}")

        # ── 2. Document Metrics ──
        words = re.findall(r"\b\w+\b", extracted_text)
        word_count = len(words)

        # ── 3. Container Payload & Harmful Content Scan ──
        container_threats = DocumentDetectionService._scan_container_threats(file_path, ext)
        text_harm_findings = DocumentDetectionService._scan_text_for_harmful_content(extracted_text)

        # ── 4. AI Writing Markers ──
        text_lower = extracted_text.lower()
        for phrase in [
            "as an ai language model",
            "as a large language model",
            "in conclusion, it is important to remember",
        ]:
            if phrase in text_lower:
                ai_markers.append(f"Synthetic LLM phrase detected: '{phrase}'")
        ai_markers = list(dict.fromkeys(ai_markers))

        # ── 5. Content Summary & Gemini Safety + External Claim Check ──
        checker = FactCheckerService()
        ai_doc_eval = checker.gemini.analyze_document_content(extracted_text, filename, metadata)

        content_summary = ai_doc_eval.get("content_summary") or (
            extracted_text[:320].strip() + ("..." if len(extracted_text) > 320 else "")
        )
        document_category = ai_doc_eval.get("document_category", "General Document")

        # Combine deterministic + Gemini harmful content findings
        harm_categories = []
        harm_details = []

        for ct in container_threats:
            harm_categories.append("Embedded Executable / Script Threat")
            harm_details.append(ct)

        for tf in text_harm_findings:
            harm_categories.append(tf["category"])
            harm_details.append(tf["description"])

        if ai_doc_eval.get("is_harmful"):
            cat = ai_doc_eval.get("harm_category") or "Unsafe / Harmful Content"
            if cat and cat != "None":
                harm_categories.append(cat)
            if ai_doc_eval.get("harm_reason"):
                harm_details.append(ai_doc_eval["harm_reason"])

        harm_categories = list(dict.fromkeys(harm_categories))
        is_harmful = len(harm_details) > 0 or bool(ai_doc_eval.get("is_harmful"))
        harm_severity = "high" if (container_threats or text_harm_findings or ai_doc_eval.get("harm_severity") == "high") else (
            ai_doc_eval.get("harm_severity", "medium") if is_harmful else "none"
        )

        # Verify external world factual claims ONLY if present and document isn't already flagged harmful
        extracted_claims = []
        claim_results = []
        source_evidence = []
        external_fact_verdict = None

        raw_ext_claims = ai_doc_eval.get("external_claims", [])
        if raw_ext_claims and not is_harmful:
            for c in raw_ext_claims[:3]:
                if isinstance(c, dict) and c.get("claim"):
                    extracted_claims.append(c)
                elif isinstance(c, str) and c.strip():
                    extracted_claims.append({
                        "claim": c.strip(),
                        "verifiable": True,
                        "keywords": [w for w in c.split() if len(w) > 4][:5]
                    })
            if extracted_claims:
                fact_res, source_evidence, claim_results = checker._verify_claims(extracted_claims, max_claims=3)
                external_fact_verdict = fact_res.get("verdict")

        # ── 6. Build Forensic Indicators & Evidence ──
        indicators = []

        if is_harmful:
            for d in harm_details:
                indicators.append({
                    "type": "harmful_content_alert",
                    "status": "danger",
                    "description": f"HARMFUL CONTENT DETECTED: {d}"
                })
        else:
            indicators.append({
                "type": "safety_scan",
                "status": "safe",
                "description": "Content & payload safety scan passed: no malware, scripts, macros, phishing, or harmful text detected."
            })

        if ai_markers:
            for m in ai_markers:
                indicators.append({
                    "type": "ai_generation_indicator",
                    "status": "detected",
                    "description": m
                })

        author = metadata.get("Author") or metadata.get("Creator")
        indicators.append({
            "type": "document_author_provenance",
            "status": "recorded" if author else "absent",
            "description": f"Document Author/Creator: {author}" if author else "No embedded author metadata in document"
        })

        creation_date = metadata.get("Created") or metadata.get("CreationDate")
        if creation_date:
            indicators.append({
                "type": "creation_timestamp",
                "status": "recorded",
                "description": f"Creation Timestamp: {creation_date}"
            })

        indicators.append({
            "type": "document_metrics",
            "status": "verified",
            "description": f"Format: {ext.upper()}, Category: {document_category}, Pages: {page_count}, Words: {word_count}, Size: {file_size_kb} KB"
        })

        # Add primary document audit inspection evidence
        source_evidence.insert(0, {
            "source_name": f"Document Safety & Content Inspector ({ext.upper()})",
            "source_url": "#document-forensics",
            "published_at": creation_date or "Live Document Scan",
            "retrieved_at": datetime.now().astimezone().isoformat(),
            "excerpt": (
                f"Document: '{filename}' ({document_category}, {page_count} page(s), {word_count} words). "
                + (f"HARMFUL CONTENT FLAGGED ({', '.join(harm_categories)}): {harm_details[0]}" if is_harmful else f"Summary: {content_summary}")
            ),
            "relationship_to_claim": "contradicts" if is_harmful else "supports",
            "source_type": "document_forensics"
        })

        # ── 7. Final Verdict & Classification ──
        if is_harmful:
            verdict = "UNVERIFIED"
            classification = "Harmful / Unsafe Content Detected"
            confidence = 0.96
            explanation = (
                f"UNVERIFIED — Harmful content detected inside '{filename}' ({', '.join(harm_categories)}). "
                f"{' '.join(harm_details[:2])} Document summary: {content_summary}"
            )
        elif not extracted_text.strip():
            verdict = "UNVERIFIED"
            classification = "Document Text Not Available"
            confidence = None
            explanation = (
                f"Unable to extract readable text from '{filename}'. "
                "The file may be a scanned image PDF or encrypted. No content could be verified."
            )
        elif external_fact_verdict == "FALSE":
            verdict = "FALSE"
            classification = "Document Contains False Claims"
            confidence = 0.9
            explanation = f"External factual claims inside '{filename}' were contradicted by authoritative sources. Document summary: {content_summary}"
        elif external_fact_verdict == "MISLEADING":
            verdict = "MISLEADING"
            classification = "Document Contains Misleading Claims"
            confidence = 0.85
            explanation = f"Claims inside '{filename}' appear misleading against independent sources. Document summary: {content_summary}"
        elif ai_markers:
            verdict = "UNVERIFIED"
            classification = "Potentially AI-generated Document"
            confidence = 0.9
            explanation = (
                f"Possible AI-generated document indicators detected ({ai_markers[0]}). "
                f"Document summary: {content_summary}"
            )
        else:
            verdict = "VERIFIED"
            classification = f"Verified Safe Document ({document_category})"
            confidence = 0.95
            explanation = (
                f"Document content analyzed and verified safe ({page_count} page(s), {word_count} words, no harmful content or malicious payloads detected). "
                f"Content inside document: {content_summary}"
            )

        return {
            "status": "completed",
            "media_type": "document",
            "filename": filename,
            "format": ext.upper(),
            "document_category": document_category,
            "page_count": page_count,
            "word_count": word_count,
            "file_size_kb": file_size_kb,
            "classification": classification,
            "verdict": verdict,
            "confidence": confidence,
            "explanation": explanation,
            "content_summary": content_summary,
            "harmful_content": {
                "detected": is_harmful,
                "severity": harm_severity,
                "categories": harm_categories,
                "details": harm_details
            },
            "metadata": metadata,
            "ai_markers": ai_markers,
            "indicators": indicators,
            "extracted_claims": extracted_claims,
            "claim_results": claim_results,
            "source_evidence": source_evidence,
            "limitations": limitations,
            "extracted_snippet": extracted_text[:800] + ("..." if len(extracted_text) > 800 else ""),
            "model": {
                "name": "TruthLens Document Forensics & Safety Engine",
                "version": "3.1",
                "algorithms": [
                    "PDF/DOCX/TXT Full Text & Metadata Extraction",
                    "Embedded Payload & Macro Scanner",
                    "Harmful & Unsafe Content Detection",
                    "AI Content Summarization & Claim Verification"
                ]
            }
        }
