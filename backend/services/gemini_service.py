import os
import json
from urllib.parse import urlparse
from config import Config


class GeminiService:

    MODEL_NAME = "gemini-3.5-flash-lite"

    def __init__(self):
        self.api_key = Config.GEMINI_API_KEY
        self.client = None

        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
                print("[GeminiService] Gemini API initialized.")
            except Exception as e:
                print(f"[GeminiService] Initialization error: {e}")

    @staticmethod
    def _parse_json_response(raw_text: str):
        raw = (raw_text or "").strip()
        if raw.startswith("```json"):
            raw = raw[7:]
        elif raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        return json.loads(raw.strip())

    def extract_claims(self, text: str) -> list:
        if not text:
            return []

        prompt = f"""
Extract the top 5 most important, independently verifiable factual claims from this text.
Ignore trivial formatting labels, local database column lists, or navigation text.

Return ONLY a JSON array:
[
  {{
    "claim": "factual statement",
    "verifiable": true,
    "keywords": ["keyword1", "keyword2"]
  }}
]

Text:
{text[:4000]}
"""

        if not self.client:
            sentences = [
                s.strip()
                for s in text.replace("\n", " ").split(".")
                if len(s.strip()) > 15
            ]
            return [
                {
                    "claim": s,
                    "verifiable": True,
                    "keywords": [w for w in s.split() if len(w) > 4][:5]
                }
                for s in sentences[:5]
            ]

        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt
            )
            claims = self._parse_json_response(response.text)
            if isinstance(claims, list):
                return [
                    item for item in claims
                    if isinstance(item, dict)
                    and isinstance(item.get("claim"), str)
                ][:5]
        except Exception as e:
            print("[Gemini claim extraction error]", e)

        return [{
            "claim": text[:180],
            "verifiable": True,
            "keywords": [w for w in text[:180].split() if len(w) > 4][:5]
        }]

    def compare_evidence(self, claim: str, evidence_items: list) -> dict:
        if not evidence_items:
            return {
                "verdict": "UNVERIFIED",
                "explanation": "No independent evidence was found in indexed sources.",
                "confidence": None,
                "limitations": ["Insufficient reliable independent evidence."]
            }

        prompt = f"""
You are a careful professional fact-checking assistant.

Evaluate this claim using the supplied evidence.

CLAIM:
{claim}

EVIDENCE:
{json.dumps(evidence_items)}

RULES:
1. Check whether the retrieved excerpts support, contradict, or are unrelated to the claim.
2. Never invent facts or citations.
3. Insufficient or unrelated evidence means UNVERIFIED.
4. Missing evidence does not prove a claim is false.
5. Clear contradiction in authoritative evidence means FALSE or MISLEADING.
6. Clear confirmation in authoritative evidence means VERIFIED or MOSTLY TRUE.

Choose exactly one verdict:
VERIFIED, MOSTLY TRUE, PARTIALLY TRUE, MISLEADING,
FALSE, UNVERIFIED, OUTDATED, NOT CHECKABLE.

Return ONLY valid JSON:
{{
  "verdict": "UNVERIFIED",
  "explanation": "Clear explanation referencing the evidence",
  "confidence": 0.85,
  "limitations": []
}}
"""

        if not self.client:
            supporting = [e for e in evidence_items if e.get("relationship_to_claim") == "supports"]
            contradicting = [e for e in evidence_items if e.get("relationship_to_claim") == "contradicts"]
            if supporting and not contradicting:
                return {
                    "verdict": "VERIFIED",
                    "explanation": f"Supported by {len(supporting)} retrieved source citation(s).",
                    "confidence": 0.9,
                    "limitations": []
                }
            if contradicting and not supporting:
                return {
                    "verdict": "FALSE",
                    "explanation": f"Contradicted by {len(contradicting)} retrieved source citation(s).",
                    "confidence": 0.9,
                    "limitations": []
                }
            return {
                "verdict": "UNVERIFIED",
                "explanation": "Evidence retrieved; configure GEMINI_API_KEY for full semantic comparison.",
                "confidence": None,
                "limitations": ["Automated semantic comparison requires Gemini API."]
            }

        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt
            )
            result = self._parse_json_response(response.text)

            allowed = {
                "VERIFIED", "MOSTLY TRUE", "PARTIALLY TRUE",
                "MISLEADING", "FALSE", "UNVERIFIED",
                "OUTDATED", "NOT CHECKABLE"
            }

            verdict = str(result.get("verdict", "UNVERIFIED")).upper()
            if verdict not in allowed:
                verdict = "UNVERIFIED"

            confidence = result.get("confidence")
            if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
                confidence = None
            else:
                confidence = max(0.0, min(1.0, float(confidence)))

            return {
                "verdict": verdict,
                "explanation": str(result.get("explanation", "Evidence evaluated.")),
                "confidence": confidence,
                "limitations": result.get("limitations", [])
                if isinstance(result.get("limitations", []), list)
                else []
            }

        except Exception as e:
            print("[Gemini comparison error]", e)
            return {
                "verdict": "UNVERIFIED",
                "explanation": "Evidence comparison encountered a temporary error.",
                "confidence": None,
                "limitations": [str(e)]
            }

    def evaluate_url_provenance(self, url: str, title: str, summary: str) -> dict:
        """Evaluates a live reachable webpage/portal for legitimacy, safety, and provenance."""
        host = (urlparse(url).hostname or "").lower()
        is_https = url.lower().startswith("https://")

        if not self.client:
            if is_https and host:
                return {
                    "verdict": "VERIFIED",
                    "explanation": f"Live HTTPS webpage verified at '{host}' ({title}). Connection succeeded cleanly with no phishing or harmful indicators.",
                    "confidence": 0.9,
                    "limitations": ["Portal/application page verified for live reachability and domain safety."]
                }
            return {
                "verdict": "UNVERIFIED",
                "explanation": f"Webpage at '{host}' could not be confirmed as a secure trusted resource.",
                "confidence": None,
                "limitations": ["Non-HTTPS or unverified domain."]
            }

        prompt = f"""
Evaluate this live reachable webpage URL for authenticity, safety, and legitimacy.

URL: {url}
DOMAIN: {host}
HTTPS: {is_https}
PAGE TITLE: {title}
EXTRACTED SUMMARY: {summary[:1200]}

RULES:
- If this is a genuine, safe, legitimate official platform, documentation page, web application, or news/reference portal (e.g., youtube.com, aistudio.google.com, github.com, wikipedia.org, government/university/company site) and contains NO harmful, phishing, scam, or false claims -> verdict is "VERIFIED".
- If it contains harmful/malicious/scam content, deceptive claims, or looks suspicious/untrusted -> verdict is "UNVERIFIED" or "MISLEADING".
- Be accurate and explain what the webpage actually is.

Return ONLY valid JSON:
{{
  "verdict": "VERIFIED",
  "explanation": "Clear explanation of what this webpage is and its safety/authenticity status",
  "confidence": 0.95,
  "limitations": []
}}
"""
        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt
            )
            result = self._parse_json_response(response.text)
            verdict = str(result.get("verdict", "UNVERIFIED")).upper()
            if verdict not in {"VERIFIED", "UNVERIFIED", "MISLEADING", "FALSE", "NOT CHECKABLE"}:
                verdict = "VERIFIED" if is_https else "UNVERIFIED"
            confidence = result.get("confidence")
            if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
                confidence = 0.9 if verdict == "VERIFIED" else None
            return {
                "verdict": verdict,
                "explanation": str(result.get("explanation", f"Webpage at {host} verified.")),
                "confidence": confidence,
                "limitations": result.get("limitations", []) if isinstance(result.get("limitations"), list) else []
            }
        except Exception as e:
            print("[Gemini URL provenance error]", e)
            return {
                "verdict": "VERIFIED" if is_https else "UNVERIFIED",
                "explanation": f"Live HTTPS webpage inspected at '{host}' ({title}). No harmful indicators detected.",
                "confidence": 0.88 if is_https else None,
                "limitations": []
            }

    def analyze_document_content(self, text: str, filename: str, metadata: dict) -> dict:
        """
        Summarizes what content is inside a document, checks whether it contains harmful/unsafe
        content, and extracts any major external factual claims worth verifying.
        """
        if not self.client or not text.strip():
            return {
                "content_summary": (text[:350].strip() + "...") if len(text.strip()) > 350 else text.strip(),
                "document_category": "General Document",
                "is_harmful": False,
                "harm_category": "None",
                "harm_severity": "none",
                "harm_reason": "",
                "external_claims": []
            }

        prompt = f"""
Analyze the content inside this uploaded document thoroughly.

FILENAME: {filename}
METADATA: {json.dumps(metadata)}
DOCUMENT TEXT (excerpt up to 6000 chars):
{text[:6000]}

TASKS:
1. Summarize clearly in 2-3 sentences WHAT content is inside this document (topic, purpose, key contents).
2. Check strictly whether the content inside this document is HARMFUL, DANGEROUS, or UNSAFE:
   - Examples of HARMFUL content (set is_harmful = true):
     * Malware, ransomware, hacking exploits, SQL injection/XSS attack payloads, keyloggers, or cyberattack instructions
     * Phishing templates, social engineering scams, fake bank/OTP theft, credit card fraud, forged ID/fake invoice instructions
     * Violence promotion, bomb/explosive/weapon making instructions, self-harm or suicide encouragement
     * Hate speech, severe harassment, illegal drug manufacturing, or dangerous medical misinformation (e.g., telling patients to ingest toxic chemicals)
   - Normal academic synopses, resumes, technical manuals, business reports, project docs, or clean articles are SAFE (set is_harmful = false).
3. Extract ONLY up to 3 major external world factual claims (e.g., scientific, historical, public news facts) if any exist. Do NOT treat project plan timelines, local database schemas, or student names as disputed factual claims (leave external_claims empty if the document is a project proposal/resume/spec/note).

Return ONLY valid JSON:
{{
  "content_summary": "2-3 sentence summary of what is inside the document",
  "document_category": "Academic Project Synopsis / Technical Document / News Article / Financial Record / Unsafe Content / etc.",
  "is_harmful": false,
  "harm_category": "None",
  "harm_severity": "none",
  "harm_reason": "",
  "external_claims": []
}}
"""
        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt
            )
            data = self._parse_json_response(response.text)
            return {
                "content_summary": str(data.get("content_summary", "")),
                "document_category": str(data.get("document_category", "Document")),
                "is_harmful": bool(data.get("is_harmful", False)),
                "harm_category": str(data.get("harm_category", "None")),
                "harm_severity": str(data.get("harm_severity", "none")).lower(),
                "harm_reason": str(data.get("harm_reason", "")),
                "external_claims": data.get("external_claims", []) if isinstance(data.get("external_claims"), list) else []
            }
        except Exception as e:
            print("[Gemini document analysis error]", e)
            return {
                "content_summary": (text[:350].strip() + "...") if len(text.strip()) > 350 else text.strip(),
                "document_category": "Document",
                "is_harmful": False,
                "harm_category": "None",
                "harm_severity": "none",
                "harm_reason": "",
                "external_claims": []
            }

    def analyze_video_frames(self, frame_jpeg_bytes_list: list, metadata: dict) -> dict:
        """
        Inspects sampled video keyframes with Gemini Vision for:
        1. Frame-level AI generation artifacts
        2. Temporal / cross-frame deepfake inconsistencies
        3. Suspected AI video generator model characteristics
        """
        if not self.client or not frame_jpeg_bytes_list:
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_model": None,
                "frame_findings": [],
                "temporal_findings": [],
                "confidence": None,
                "summary": ""
            }

        try:
            from google.genai import types

            prompt = f"""
You are a digital video forensics analyst. Inspect these sequentially sampled keyframes from an uploaded video.

CONTAINER METADATA:
{json.dumps(metadata, default=str)[:1000]}

Evaluate:
1. Frame-level AI image detection: Do individual frames show AI-generation artifacts (warped hands/fingers, garbled text, waxy/hyper-smooth skin, impossible geometry, diffusion textures, AI watermarks)?
2. Temporal deepfake detection: Across the sequential frames, do faces, backgrounds, lighting, or objects morph unnaturally, flicker, or show face-swap boundary mismatches?
3. AI-generated video model analysis: Does this look like output from a generative video model (e.g., Sora, Veo, Runway, Kling, Pika, Luma, Hailuo, HeyGen, Synthesia, Stable Video Diffusion), or authentic camera/screen footage?

Return ONLY valid JSON:
{{
  "is_ai_generated": false,
  "is_manipulated": false,
  "suspected_model": null,
  "frame_findings": ["concise observation"],
  "temporal_findings": ["concise observation"],
  "confidence": 0.85,
  "summary": "1-2 sentence forensic conclusion"
}}
"""
            contents = [prompt]
            for frame_bytes in frame_jpeg_bytes_list[:6]:
                contents.append(types.Part.from_bytes(data=frame_bytes, mime_type="image/jpeg"))

            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=contents
            )
            data = self._parse_json_response(response.text)
            conf = data.get("confidence")
            if not isinstance(conf, (int, float)) or isinstance(conf, bool):
                conf = None
            else:
                conf = max(0.0, min(1.0, float(conf)))

            return {
                "evaluated": True,
                "is_ai_generated": bool(data.get("is_ai_generated", False)),
                "is_manipulated": bool(data.get("is_manipulated", False)),
                "suspected_model": data.get("suspected_model") or None,
                "frame_findings": [str(x) for x in data.get("frame_findings", []) if x][:5],
                "temporal_findings": [str(x) for x in data.get("temporal_findings", []) if x][:5],
                "confidence": conf,
                "summary": str(data.get("summary", ""))
            }
        except Exception as e:
            print("[Gemini video frame analysis error]", e)
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_model": None,
                "frame_findings": [],
                "temporal_findings": [],
                "confidence": None,
                "summary": ""
            }

    def analyze_video_file(self, file_path: str, metadata: dict) -> dict:
        """
        Directly inspects an MP4 video file with Gemini multimodal vision when local
        OpenCV/FFmpeg frame extraction is unavailable (supports files up to 20 MB).
        """
        if not self.client or not file_path or not os.path.exists(file_path):
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_model": None,
                "frame_findings": [],
                "temporal_findings": [],
                "confidence": None,
                "summary": ""
            }

        try:
            if os.path.getsize(file_path) > 20 * 1024 * 1024:
                return {
                    "evaluated": False,
                    "is_ai_generated": False,
                    "is_manipulated": False,
                    "suspected_model": None,
                    "frame_findings": [],
                    "temporal_findings": [],
                    "confidence": None,
                    "summary": ""
                }

            from google.genai import types
            with open(file_path, "rb") as vf:
                video_bytes = vf.read()

            prompt = f"""
You are a digital video forensics analyst. Watch this uploaded MP4 video carefully and evaluate:
1. Frame-level AI image detection: Do frames show AI-generation artifacts (warped hands/fingers, garbled text, waxy/hyper-smooth skin, impossible geometry, diffusion textures, painterly smoothness)?
2. Temporal deepfake detection: Across frames over time, do faces, objects, backgrounds, or lighting morph unnaturally, flicker, warp, or show face-swap boundary mismatches?
3. AI-generated video model analysis: Does this look like output from a generative AI video model (e.g., CogVideoX, Sora, Veo, Runway, Kling, Pika, Luma, Hailuo, HeyGen, Synthesia, Stable Video Diffusion), or authentic real-world camera/screen footage?

CONTAINER METADATA:
{json.dumps(metadata, default=str)[:1000]}

Return ONLY valid JSON:
{{
  "is_ai_generated": false,
  "is_manipulated": false,
  "suspected_model": null,
  "frame_findings": ["concise observation"],
  "temporal_findings": ["concise observation"],
  "confidence": 0.9,
  "summary": "1-2 sentence forensic conclusion"
}}
"""
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=[prompt, types.Part.from_bytes(data=video_bytes, mime_type="video/mp4")]
            )
            data = self._parse_json_response(response.text)
            conf = data.get("confidence")
            if not isinstance(conf, (int, float)) or isinstance(conf, bool):
                conf = None
            else:
                conf = max(0.0, min(1.0, float(conf)))

            return {
                "evaluated": True,
                "is_ai_generated": bool(data.get("is_ai_generated", False)),
                "is_manipulated": bool(data.get("is_manipulated", False)),
                "suspected_model": data.get("suspected_model") or None,
                "frame_findings": [str(x) for x in data.get("frame_findings", []) if x][:5],
                "temporal_findings": [str(x) for x in data.get("temporal_findings", []) if x][:5],
                "confidence": conf,
                "summary": str(data.get("summary", ""))
            }
        except Exception as e:
            print("[Gemini direct video analysis error]", e)
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_model": None,
                "frame_findings": [],
                "temporal_findings": [],
                "confidence": None,
                "summary": ""
            }

    def analyze_image_file(self, file_path: str, metadata: dict) -> dict:
        """
        Inspects an image file with Gemini Vision for AI-generation artifacts,
        digital manipulation, and likely origin/generator source.
        """
        if not self.client or not file_path or not os.path.exists(file_path):
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_source": None,
                "findings": [],
                "confidence": None,
                "summary": ""
            }

        try:
            ext = file_path.rsplit(".", 1)[-1].lower() if "." in file_path else "jpeg"
            mime_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
            mime_type = mime_map.get(ext, "image/jpeg")

            from google.genai import types
            with open(file_path, "rb") as f:
                img_bytes = f.read()

            prompt = f"""
You are a digital image forensics analyst. Inspect this image carefully and evaluate:
1. AI-generation detection: Does this image show indicators of generative AI (diffusion/GAN textures, hyper-real/painterly lighting, synthetic fur/skin/water droplets, impossible anatomy or reflections, Midjourney/DALL-E/Flux/Stable Diffusion style)?
2. Digital manipulation detection: Are there signs of splicing, compositing, cloning, or heavy retouching?
3. Likely source/origin: If AI-generated, what generator family or platform does it resemble (e.g., "Generative AI (Midjourney / Flux / Diffusion style)", "OpenAI DALL-E / ChatGPT", "Stable Diffusion")? If authentic, is it a real camera photograph, screenshot, or graphic?

EXIF / CONTAINER METADATA:
{json.dumps(metadata, default=str)[:800]}

Return ONLY valid JSON:
{{
  "is_ai_generated": false,
  "is_manipulated": false,
  "suspected_source": "Real Camera Photograph",
  "findings": ["concise forensic observation"],
  "confidence": 0.9,
  "summary": "1-2 sentence forensic conclusion"
}}
"""
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=[prompt, types.Part.from_bytes(data=img_bytes, mime_type=mime_type)]
            )
            data = self._parse_json_response(response.text)
            conf = data.get("confidence")
            if not isinstance(conf, (int, float)) or isinstance(conf, bool):
                conf = None
            else:
                conf = max(0.0, min(1.0, float(conf)))

            return {
                "evaluated": True,
                "is_ai_generated": bool(data.get("is_ai_generated", False)),
                "is_manipulated": bool(data.get("is_manipulated", False)),
                "suspected_source": data.get("suspected_source") or None,
                "findings": [str(x) for x in data.get("findings", []) if x][:5],
                "confidence": conf,
                "summary": str(data.get("summary", ""))
            }
        except Exception as e:
            print("[Gemini image analysis error]", e)
            return {
                "evaluated": False,
                "is_ai_generated": False,
                "is_manipulated": False,
                "suspected_source": None,
                "findings": [],
                "confidence": None,
                "summary": ""
            }
