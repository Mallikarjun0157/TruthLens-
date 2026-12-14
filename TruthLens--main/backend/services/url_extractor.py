import re
import json
import html as html_lib
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, quote, urljoin
from utils.security import is_safe_url


SUSPICIOUS_URL_PATTERNS = [
    r"bit\.ly|tinyurl\.com|t\.co|rb\.gy",
    r"(login|verify|secure|account|update|wallet|bank).*\.(xyz|top|tk|ml|ga|cf|gq|click|zip)",
    r"paypal.*-(login|secure|verify)",
    r"free[-_]?(gift|crypto|iphone|robux|money|nitro)",
]

HARMFUL_PAGE_KEYWORDS = [
    "phishing", "credential harvesting", "steal password", "ransomware download",
    "trojan payload", "keylogger", "credit card dump", "cvv fullz", "malware dropper",
    "buy fake passport", "how to make a bomb", "how to build explosive"
]



def safe_get(url, *, headers=None, timeout=10, max_redirects=5):
    """Fetch a URL while validating every redirect target to reduce SSRF risk."""
    current = url
    for _ in range(max_redirects + 1):
        if not is_safe_url(current):
            raise requests.RequestException("Blocked unsafe URL or redirect target.")
        response = requests.get(
            current, headers=headers, timeout=timeout, allow_redirects=False
        )
        if response.status_code not in (301, 302, 303, 307, 308):
            return response
        location = response.headers.get("Location")
        response.close()
        if not location:
            raise requests.RequestException("Redirect response did not include a Location header.")
        current = urljoin(current, location)
    raise requests.RequestException("Too many redirects.")


class URLExtractor:
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    @staticmethod
    def is_url(text: str) -> bool:
        if not text or not isinstance(text, str):
            return False
        text = text.strip()
        return text.startswith("http://") or text.startswith("https://")

    @staticmethod
    def _extract_youtube_video_id(url: str):
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if "youtu.be" in host:
            vid = parsed.path.strip("/").split("/")[0]
            return vid if len(vid) == 11 else None
        if "youtube.com" in host:
            if parsed.path == "/watch":
                vid = parse_qs(parsed.query).get("v", [None])[0]
                return vid if vid and len(vid) == 11 else None
            m = re.match(r"^/(?:shorts|live|embed|v)/([0-9A-Za-z_-]{11})", parsed.path)
            if m:
                return m.group(1)
        return None

    @staticmethod
    def check_url_safety(url: str, text_content: str = "") -> dict:
        lower_url = url.lower()
        lower_text = (text_content or "").lower()
        warnings = []

        for pat in SUSPICIOUS_URL_PATTERNS:
            if re.search(pat, lower_url):
                warnings.append(f"Suspicious URL structure matched pattern: {pat}")

        for kw in HARMFUL_PAGE_KEYWORDS:
            if kw in lower_text:
                warnings.append(f"Potentially harmful page content indicator: '{kw}'")

        return {
            "is_harmful": len(warnings) > 0,
            "warnings": warnings,
            "is_https": lower_url.startswith("https://"),
        }

    @staticmethod
    def _fallback_youtube_watch_probe(video_id: str, original_url: str) -> dict:
        """
        Fallback probe when YouTube oEmbed returns 401/403 (e.g., uploader disabled third-party embedding).
        Directly checks the YouTube watch page for title, channel owner, and playabilityStatus.
        """
        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            resp = requests.get(watch_url, headers=URLExtractor.HEADERS, timeout=8)
            if resp.status_code != 200:
                return {
                    "is_url": True,
                    "url_type": "youtube",
                    "verified_oembed": False,
                    "reachable": False,
                    "status_code": resp.status_code,
                    "video_id": video_id,
                    "title": f"YouTube Video [{video_id}]",
                    "author": "Unknown",
                    "provider": "YouTube",
                    "error": f"YouTube watch page returned HTTP {resp.status_code}."
                }

            page = resp.text
            play_match = re.search(r'"playabilityStatus":\{"status":"(.*?)"', page)
            play_status = play_match.group(1) if play_match else ""

            if play_status == "ERROR" or "Video unavailable" in page[:80000]:
                return {
                    "is_url": True,
                    "url_type": "youtube",
                    "verified_oembed": False,
                    "reachable": False,
                    "video_id": video_id,
                    "title": f"Unavailable YouTube Video [{video_id}]",
                    "author": "Unknown",
                    "provider": "YouTube",
                    "error": "YouTube reports this video is unavailable or removed."
                }

            title_match = re.search(r"<title>(.*?)</title>", page, re.IGNORECASE | re.DOTALL)
            raw_title = html_lib.unescape(title_match.group(1)).strip() if title_match else ""
            if raw_title.endswith(" - YouTube"):
                raw_title = raw_title[:-10].strip()

            author_match = re.search(r'"ownerChannelName":"(.*?)"', page)
            author = html_lib.unescape(author_match.group(1)) if author_match else "YouTube Creator"

            profile_match = re.search(r'"ownerProfileUrl":"(.*?)"', page)
            author_url = profile_match.group(1) if profile_match else original_url
            if author_url.startswith("http://"):
                author_url = "https://" + author_url[7:]

            if raw_title and raw_title.lower() != "youtube" and play_status in ("OK", "LIVE_STREAM_OFFLINE", ""):
                return {
                    "is_url": True,
                    "url_type": "youtube",
                    "verified_oembed": True,
                    "reachable": True,
                    "video_id": video_id,
                    "title": raw_title,
                    "author": author,
                    "author_url": author_url,
                    "thumbnail_url": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
                    "provider": "YouTube",
                    "summary": f"Video title: '{raw_title}' published by channel '{author}' on YouTube.",
                    "primary_claim": f"The video '{raw_title}' is an authentic release published by {author}."
                }
        except Exception as e:
            print("[YouTube watch fallback error]", e)

        return {
            "is_url": True,
            "url_type": "youtube",
            "verified_oembed": False,
            "reachable": False,
            "video_id": video_id,
            "title": f"YouTube Video [{video_id or 'unknown'}]",
            "author": "Unknown",
            "provider": "YouTube",
            "error": "Could not verify YouTube video metadata."
        }

    @staticmethod
    def extract_youtube_info(url: str) -> dict:
        """Extracts official metadata from YouTube videos using oEmbed, with direct watch-page fallback."""
        video_id = URLExtractor._extract_youtube_video_id(url)
        canonical_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else url
        oembed_url = f"https://www.youtube.com/oembed?url={quote(canonical_url, safe='')}&format=json"

        try:
            resp = requests.get(oembed_url, headers=URLExtractor.HEADERS, timeout=6)
            if resp.status_code == 200:
                data = resp.json()
                title = data.get("title", "YouTube Video")
                author = data.get("author_name", "YouTube Creator")
                author_url = data.get("author_url", "")
                thumbnail = data.get("thumbnail_url", "")

                return {
                    "is_url": True,
                    "url_type": "youtube",
                    "verified_oembed": True,
                    "reachable": True,
                    "video_id": video_id,
                    "title": title,
                    "author": author,
                    "author_url": author_url,
                    "thumbnail_url": thumbnail,
                    "provider": "YouTube",
                    "summary": f"Video title: '{title}' published by channel '{author}' on YouTube.",
                    "primary_claim": f"The video '{title}' is an authentic release published by {author}."
                }
            # 401/403 means embed is disabled or restricted — probe the watch page directly
            if resp.status_code in (401, 403) and video_id:
                return URLExtractor._fallback_youtube_watch_probe(video_id, canonical_url)

            # For 404/400, still verify on watch page in case URL params tricked oEmbed
            if video_id:
                return URLExtractor._fallback_youtube_watch_probe(video_id, canonical_url)

            return {
                "is_url": True,
                "url_type": "youtube",
                "verified_oembed": False,
                "reachable": False,
                "status_code": resp.status_code,
                "video_id": video_id,
                "title": f"YouTube Video [{video_id or 'unavailable'}]",
                "author": "Unknown",
                "provider": "YouTube",
                "summary": f"YouTube video could not be verified (oEmbed status {resp.status_code}).",
                "error": f"YouTube video metadata unavailable (HTTP {resp.status_code})."
            }
        except Exception as e:
            if video_id:
                return URLExtractor._fallback_youtube_watch_probe(video_id, canonical_url)
            return {
                "is_url": True,
                "url_type": "youtube",
                "verified_oembed": False,
                "reachable": False,
                "video_id": video_id,
                "title": f"YouTube Video [{video_id or 'unknown'}]",
                "author": "Unknown",
                "provider": "YouTube",
                "summary": f"Could not verify YouTube video metadata: {e}",
                "error": str(e)
            }

    @staticmethod
    def _parse_html_fields(html: str, fallback_url: str, fallback_host: str):
        soup = BeautifulSoup(html, "html.parser")
        title = fallback_url
        if soup.title and soup.title.string:
            title = " ".join(soup.title.string.split())

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content") and (not title or title == fallback_url):
            title = og_title["content"].strip()

        og_site = soup.find("meta", property="og:site_name")
        site_name = og_site["content"].strip() if (og_site and og_site.get("content")) else fallback_host

        meta_desc = (
            soup.find("meta", attrs={"name": "description"})
            or soup.find("meta", property="og:description")
        )
        desc = " ".join(meta_desc["content"].split()) if (meta_desc and meta_desc.get("content")) else ""

        for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside"]):
            tag.decompose()

        main_container = soup.find("article") or soup.find("main") or soup.body or soup
        text_blocks = []
        for el in main_container.find_all(["h1", "h2", "h3", "p", "li"]):
            txt = " ".join(el.get_text(" ", strip=True).split())
            if len(txt) > 35:
                text_blocks.append(txt)
            if sum(len(b) for b in text_blocks) > 4000:
                break
        body_text = "\n".join(text_blocks)[:4000]
        return title, desc, site_name, body_text

    @staticmethod
    def extract_webpage(url: str) -> dict:
        """Extracts webpage title, metadata, and main readable body text (including SPA routes)."""
        if not is_safe_url(url):
            return {
                "is_url": True,
                "url_type": "blocked",
                "reachable": False,
                "error": "URL blocked by security rules (private IP or localhost prohibited)."
            }

        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()

        if ("youtube.com" in host or "youtu.be" in host) and URLExtractor._extract_youtube_video_id(url):
            return URLExtractor.extract_youtube_info(url)

        if "chatgpt.com" in host or "openai.com" in host:
            if "/c/" in parsed.path or "/share/" in parsed.path:
                return {
                    "is_url": True,
                    "url_type": "chatgpt_session",
                    "reachable": True,
                    "domain": host,
                    "title": "ChatGPT Conversation Thread",
                    "description": "Private generative AI session on OpenAI ChatGPT.",
                    "summary": "This URL represents an authenticated user conversation session on ChatGPT.",
                    "primary_claim": "Information generated within a private ChatGPT conversation thread.",
                    "is_private_session": True
                }

        try:
            resp = safe_get(
                url,
                headers=URLExtractor.HEADERS,
                timeout=10
            )
            status_code = resp.status_code
            final_url = resp.url
            final_parsed = urlparse(final_url)
            final_host = (final_parsed.hostname or host).lower()
            content_type = resp.headers.get("Content-Type", "").lower()

            # Check if deep SPA route (e.g., S3/CloudFront React/Rsbuild) returned 404/403 with app HTML
            if status_code >= 400:
                raw_lower = resp.text[:15000].lower()
                looks_like_spa_or_bot_gate = (
                    status_code in (403, 404)
                    and len(resp.text) > 1000
                    and any(tok in raw_lower for tok in ["<div id=\"root\"", "<div id=\"app\"", "react", "rsbuild", "vite", "__next", "cf-browser-verification"])
                )
                if looks_like_spa_or_bot_gate and parsed.path not in ("", "/"):
                    # Verify root domain responds cleanly with HTTP 200
                    root_url = f"{final_parsed.scheme}://{final_host}/"
                    try:
                        root_resp = safe_get(root_url, headers=URLExtractor.HEADERS, timeout=6)
                        if root_resp.status_code < 400:
                            r_title, r_desc, r_site, r_body = URLExtractor._parse_html_fields(
                                root_resp.text[:250000], final_url, final_host
                            )
                            combined = " ".join(p for p in [r_title, r_desc, r_body] if p).strip()
                            safety = URLExtractor.check_url_safety(final_url, combined)
                            return {
                                "is_url": True,
                                "url_type": "webpage",
                                "reachable": True,
                                "status_code": root_resp.status_code,
                                "domain": final_host,
                                "site_name": r_site,
                                "final_url": final_url,
                                "title": r_title,
                                "description": r_desc or f"Authenticated Single-Page Application route on {final_host}.",
                                "body_text": r_body[:150] if len(r_body) < 180 else "",
                                "summary": combined[:1500] or r_title,
                                "primary_claim": r_title,
                                "safety": safety,
                            }
                    except Exception:
                        pass

                return {
                    "is_url": True,
                    "url_type": "webpage_error",
                    "reachable": False,
                    "status_code": status_code,
                    "domain": final_host,
                    "final_url": final_url,
                    "title": f"HTTP {status_code} Error ({final_host})",
                    "description": f"Target server returned HTTP status {status_code}.",
                    "summary": "",
                    "error": f"URL returned HTTP {status_code}."
                }

            html_body = resp.text[:250000] if ("html" in content_type or "<html" in resp.text[:500].lower()) else ""
            if html_body:
                title, desc, site_name, body_text = URLExtractor._parse_html_fields(html_body, final_url, final_host)
            else:
                title = final_url
                desc = ""
                site_name = final_host
                body_text = resp.text[:3000].strip()

            combined_summary = " ".join(part for part in [title, desc, body_text] if part).strip()
            safety = URLExtractor.check_url_safety(final_url, combined_summary)

            return {
                "is_url": True,
                "url_type": "webpage",
                "reachable": True,
                "status_code": status_code,
                "domain": final_host,
                "site_name": site_name,
                "final_url": final_url,
                "title": title,
                "description": desc,
                "body_text": body_text,
                "summary": combined_summary[:4500] or title,
                "primary_claim": title,
                "safety": safety,
            }

        except requests.RequestException as e:
            safety = URLExtractor.check_url_safety(url, "")
            return {
                "is_url": True,
                "url_type": "webpage_error",
                "reachable": False,
                "domain": host,
                "title": url,
                "summary": "",
                "safety": safety,
                "error": f"Failed to connect to URL: {str(e)}"
            }
