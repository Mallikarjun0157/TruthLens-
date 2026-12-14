from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from services.gemini_service import GeminiService
from services.source_search import SourceSearchService
from services.url_extractor import URLExtractor


class FactCheckerService:

    def __init__(self):
        self.gemini = GeminiService()
        self.search = SourceSearchService()

    def _verify_single_claim(self, item):
        claim = item.get("claim", "").strip()
        query = " ".join(item.get("keywords", [])) or claim
        evidence = self.search.search_evidence(query)
        result = self.gemini.compare_evidence(claim, evidence)
        return {
            "claim": claim,
            "verdict": result.get("verdict", "UNVERIFIED"),
            "explanation": result.get("explanation", ""),
            "confidence": result.get("confidence"),
            "limitations": result.get("limitations", []),
            "source_evidence": evidence
        }

    def _verify_claims(self, claims, max_claims=4):
        claim_results = []
        all_evidence = []

        verifiable_items = [
            item for item in claims
            if isinstance(item, dict) and item.get("verifiable", True) and item.get("claim", "").strip()
        ][:max_claims]

        if verifiable_items:
            with ThreadPoolExecutor(max_workers=min(4, len(verifiable_items))) as executor:
                claim_results = list(executor.map(self._verify_single_claim, verifiable_items))
            for cr in claim_results:
                all_evidence.extend(cr.get("source_evidence", []))

        if not claim_results:
            return {
                "verdict": "UNVERIFIED",
                "explanation": "No verifiable factual claims were extracted.",
                "confidence": None,
                "limitations": ["No claims available for verification."]
            }, all_evidence, claim_results

        verdicts = [r["verdict"] for r in claim_results]
        supported = {"VERIFIED", "MOSTLY TRUE"}
        false_claims = "FALSE" in verdicts
        true_claims = any(v in supported for v in verdicts)

        if all(v == "VERIFIED" for v in verdicts):
            overall = "VERIFIED"
        elif all(v in supported for v in verdicts):
            overall = "MOSTLY TRUE"
        elif false_claims and true_claims:
            overall = "PARTIALLY TRUE"
        elif all(v == "FALSE" for v in verdicts):
            overall = "FALSE"
        elif all(v == "OUTDATED" for v in verdicts):
            overall = "OUTDATED"
        elif all(v == "NOT CHECKABLE" for v in verdicts):
            overall = "NOT CHECKABLE"
        elif "MISLEADING" in verdicts:
            overall = "MISLEADING"
        elif true_claims and not false_claims:
            overall = "PARTIALLY TRUE"
        else:
            overall = "UNVERIFIED"

        explanations = [
            f"{r['verdict']}: {r['claim']} ({r['explanation']})"
            for r in claim_results
        ]

        confidence_values = [
            r["confidence"]
            for r in claim_results
            if isinstance(r["confidence"], (int, float))
            and not isinstance(r["confidence"], bool)
        ]

        overall_confidence = (
            round(sum(confidence_values) / len(confidence_values), 2)
            if confidence_values else None
        )

        return {
            "verdict": overall,
            "explanation": f"Evaluated {len(claim_results)} factual claim(s). " + " | ".join(explanations),
            "confidence": overall_confidence,
            "limitations": [
                "Overall verdict is aggregated from individual claim verdicts against retrieved evidence."
            ],
            "claim_results": claim_results
        }, all_evidence, claim_results

    def verify_content(self, content: str, input_type: str = "text") -> dict:
        if input_type == "url" or URLExtractor.is_url(content):
            return self._verify_url(content.strip())

        return self._verify_text(content.strip())

    def _verify_url(self, url: str) -> dict:
        extracted = URLExtractor.extract_webpage(url)
        url_type = extracted.get("url_type")

        # 1. Blocked SSRF URL
        if url_type == "blocked":
            return {
                "title": "Blocked URL",
                "extracted_claims": [],
                "source_evidence": [],
                "fact_verification": {
                    "verdict": "UNVERIFIED",
                    "explanation": extracted.get("error", "URL prohibited by security rules."),
                    "confidence": None,
                    "limitations": ["Private IP addresses and localhost URLs are blocked."]
                }
            }

        # 2. YouTube Video URL
        if url_type == "youtube":
            if not extracted.get("verified_oembed"):
                return {
                    "title": extracted.get("title", url),
                    "extracted_claims": [],
                    "source_evidence": [],
                    "fact_verification": {
                        "verdict": "UNVERIFIED",
                        "explanation": f"YouTube video could not be verified: {extracted.get('error', 'Video unavailable or deleted.')}",
                        "confidence": None,
                        "limitations": ["YouTube oEmbed verification failed."]
                    }
                }

            title = extracted.get("title", "YouTube Video")
            author = extracted.get("author", "YouTube Creator")
            author_url = extracted.get("author_url") or url

            claims = [{
                "claim": f"'{title}' is a live, authentic video published by channel '{author}' on YouTube.",
                "verifiable": True,
                "keywords": [author, title]
            }]
            evidence = [{
                "source_name": f"YouTube Official oEmbed: {author}",
                "source_url": author_url,
                "published_at": "Verified YouTube Publication",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": f"Confirmed authentic YouTube release '{title}' uploaded by verified channel '{author}' ({author_url}).",
                "relationship_to_claim": "supports",
                "source_type": "official_publisher"
            }]

            # Check safety/harmful content in title
            safety = URLExtractor.check_url_safety(url, title)
            if safety.get("is_harmful"):
                return {
                    "title": title,
                    "extracted_claims": claims,
                    "source_evidence": evidence,
                    "fact_verification": {
                        "verdict": "UNVERIFIED",
                        "explanation": "Harmful or unsafe indicators detected in video metadata: " + "; ".join(safety.get("warnings", [])),
                        "confidence": None,
                        "limitations": ["Content flagged by safety check."]
                    }
                }

            return {
                "title": title,
                "extracted_claims": claims,
                "source_evidence": evidence,
                "fact_verification": {
                    "verdict": "VERIFIED",
                    "explanation": f"Official YouTube release verified. Video '{title}' is an active publication by '{author}' confirmed via YouTube's official oEmbed API.",
                    "confidence": 0.96,
                    "limitations": ["Verification confirms platform publication provenance; audio/video deepfake inspection requires uploading the video file."]
                },
                "provenance": {
                    "title": title,
                    "author": author,
                    "author_url": author_url,
                    "thumbnail_url": extracted.get("thumbnail_url")
                }
            }

        # 3. Private ChatGPT Session URL
        if url_type == "chatgpt_session":
            claims = [{
                "claim": "Private ChatGPT conversational thread hosted on OpenAI platform.",
                "verifiable": False,
                "keywords": ["ChatGPT", "OpenAI"]
            }]
            evidence = [{
                "source_name": "OpenAI ChatGPT Platform",
                "source_url": "https://chatgpt.com",
                "published_at": "Private User Session",
                "retrieved_at": datetime.utcnow().isoformat(),
                "excerpt": "ChatGPT /c/ links point to private authenticated sessions that cannot be read publicly.",
                "relationship_to_claim": "contextual",
                "source_type": "platform_provenance"
            }]
            return {
                "title": extracted.get("title", "ChatGPT Conversation Thread"),
                "extracted_claims": claims,
                "source_evidence": evidence,
                "fact_verification": {
                    "verdict": "NOT CHECKABLE",
                    "explanation": "This URL is a private ChatGPT conversation session requiring your personal login. Paste the exact factual text claim into the Text Claim tab to verify it.",
                    "confidence": None,
                    "limitations": ["Private session requires authentication."]
                }
            }

        # 4. Unreachable / Error URL
        if url_type == "webpage_error" or not extracted.get("reachable"):
            return {
                "title": extracted.get("title", url),
                "extracted_claims": [],
                "source_evidence": [{
                    "source_name": f"URL Reachability Check ({extracted.get('domain', 'Target')})",
                    "source_url": url,
                    "published_at": "Live Probe",
                    "retrieved_at": datetime.utcnow().isoformat(),
                    "excerpt": extracted.get("error", "Target URL did not respond with a valid HTTP 200 webpage."),
                    "relationship_to_claim": "contradicts",
                    "source_type": "url_probe"
                }],
                "fact_verification": {
                    "verdict": "UNVERIFIED",
                    "explanation": f"Unable to verify URL: {extracted.get('error', 'The page could not be reached or returned an error.')}",
                    "confidence": None,
                    "limitations": ["Target URL unreachable or returned HTTP error."]
                }
            }

        # 5. Live Reachable Webpage — check safety first!
        safety = extracted.get("safety") or {}
        if safety.get("is_harmful"):
            return {
                "title": extracted.get("title", url),
                "extracted_claims": [],
                "source_evidence": [{
                    "source_name": f"URL Safety Scanner ({extracted.get('domain', 'Target')})",
                    "source_url": url,
                    "published_at": "Live Security Scan",
                    "retrieved_at": datetime.utcnow().isoformat(),
                    "excerpt": "; ".join(safety.get("warnings", ["Harmful/phishing indicators detected."])),
                    "relationship_to_claim": "contradicts",
                    "source_type": "security_scan"
                }],
                "fact_verification": {
                    "verdict": "UNVERIFIED",
                    "explanation": "Harmful, phishing, or unsafe indicators detected at this URL: " + "; ".join(safety.get("warnings", [])),
                    "confidence": 0.9,
                    "limitations": ["Flagged by URL safety and harmful content scanner."]
                }
            }

        title = extracted.get("title", url)
        body_text = extracted.get("body_text", "")
        summary = extracted.get("summary", title)
        domain = extracted.get("domain", "")
        final_url = extracted.get("final_url", url)

        page_evidence = {
            "source_name": f"Live Webpage Inspection: {extracted.get('site_name') or domain}",
            "source_url": final_url,
            "published_at": f"HTTP {extracted.get('status_code', 200)} Live",
            "retrieved_at": datetime.utcnow().isoformat(),
            "excerpt": f"Title: '{title}'. Domain: {domain} (HTTPS: {'Yes' if final_url.startswith('https://') else 'No'}). " + (extracted.get("description") or body_text[:300] or "Active reachable webpage."),
            "relationship_to_claim": "supports",
            "source_type": "url_probe"
        }

        # If substantial article body text exists, extract & verify claims against external sources
        if len(body_text) >= 180:
            claims = self.gemini.extract_claims(summary[:3500])
            if claims:
                verdict_res, all_evidence, claim_results = self._verify_claims(claims, max_claims=3)
                all_evidence.insert(0, page_evidence)
                return {
                    "title": title,
                    "extracted_claims": claims,
                    "source_evidence": all_evidence,
                    "fact_verification": verdict_res,
                    "claim_results": claim_results
                }

        # Portal / SPA / Official Webpage (e.g., youtube.com, aistudio.google.com, github.com)
        domain_analysis = self.gemini.evaluate_url_provenance(final_url, title, summary)
        all_evidence = [page_evidence]
        wiki_evidence = self.search.search_wikipedia(domain.split(".")[0] if "." in domain else title)
        all_evidence.extend(wiki_evidence[:2])

        return {
            "title": title,
            "extracted_claims": [{
                "claim": f"{final_url} is a live, authentic HTTPS webpage on domain '{domain}'.",
                "verifiable": True,
                "keywords": [domain, title]
            }],
            "source_evidence": all_evidence,
            "fact_verification": domain_analysis
        }

    def _verify_text(self, text: str) -> dict:
        claims = self.gemini.extract_claims(text)
        verdict_res, all_evidence, claim_results = self._verify_claims(claims, max_claims=5)

        return {
            "title": (text[:80] + "...") if len(text) > 80 else text,
            "extracted_claims": claims,
            "source_evidence": all_evidence,
            "fact_verification": verdict_res,
            "claim_results": claim_results
        }
