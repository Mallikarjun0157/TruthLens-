import re
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone


class SourceSearchService:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "TruthLens/2.0 (Fact-Verification Platform)"
        })

    @staticmethod
    def reconstruct_abstract(index):
        if not index:
            return ""
        words = {}
        for word, positions in index.items():
            for position in positions:
                words[position] = word
        return " ".join(words[i] for i in sorted(words))

    @staticmethod
    def clean_abstract(abstract):
        if not abstract:
            return ""
        abstract = re.sub(r"<[^>]+>", " ", abstract)
        return " ".join(abstract.split())

    @staticmethod
    def current_timestamp():
        return datetime.now(timezone.utc).isoformat()

    def search_wikipedia(self, query):
        """Searches Wikipedia articles & extracts factual summaries in a single batched call."""
        results = []
        try:
            search_resp = self.session.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "srlimit": 3,
                    "format": "json",
                    "utf8": 1
                },
                timeout=5
            )
            search_resp.raise_for_status()
            hits = search_resp.json().get("query", {}).get("search", [])
            titles = [h.get("title", "") for h in hits if h.get("title")]
            if not titles:
                return results

            extract_resp = self.session.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "prop": "extracts|info",
                    "exintro": True,
                    "explaintext": True,
                    "inprop": "url",
                    "titles": "|".join(titles[:3]),
                    "format": "json"
                },
                timeout=5
            )
            if extract_resp.status_code == 200:
                pages = extract_resp.json().get("query", {}).get("pages", {})
                for page in pages.values():
                    title = page.get("title", "")
                    extract = (page.get("extract") or "").strip()
                    fullurl = page.get("fullurl") or f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                    if len(extract) < 60:
                        continue
                    results.append({
                        "source_name": f"Wikipedia: {title}",
                        "source_url": fullurl,
                        "published_at": "Encyclopedic Reference",
                        "retrieved_at": self.current_timestamp(),
                        "excerpt": extract[:1800],
                        "relationship_to_claim": "contextual",
                        "source_type": "reference"
                    })
        except Exception as error:
            print("[Wikipedia search error]", error)

        return results

    def search_duckduckgo(self, query):
        """Queries DuckDuckGo Instant Answer API for encyclopedic & entity facts."""
        results = []
        try:
            resp = self.session.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
                timeout=6
            )
            if resp.status_code == 200:
                data = resp.json()
                abstract = (data.get("AbstractText") or "").strip()
                abstract_url = data.get("AbstractURL") or ""
                abstract_source = data.get("AbstractSource") or "Reference Index"
                heading = data.get("Heading") or query
                if len(abstract) >= 60:
                    results.append({
                        "source_name": f"{abstract_source}: {heading}",
                        "source_url": abstract_url,
                        "published_at": "Knowledge Base",
                        "retrieved_at": self.current_timestamp(),
                        "excerpt": abstract[:1800],
                        "relationship_to_claim": "contextual",
                        "source_type": "reference"
                    })
        except Exception as error:
            print("[DuckDuckGo search error]", error)
        return results

    def search_crossref(self, query):
        results = []
        try:
            response = self.session.get(
                "https://api.crossref.org/works",
                params={"query": query, "rows": 4},
                timeout=6
            )
            response.raise_for_status()
            items = response.json().get("message", {}).get("items", [])

            for item in items:
                titles = item.get("title", [])
                title = titles[0] if titles else "Untitled research"
                doi = item.get("DOI", "")
                abstract = self.clean_abstract(item.get("abstract", ""))
                if len(abstract) < 120:
                    continue

                date_parts = item.get("published", {}).get("date-parts", [[]])[0]
                results.append({
                    "source_name": "Crossref: " + title,
                    "source_url": f"https://doi.org/{doi}" if doi else "",
                    "published_at": "-".join(map(str, date_parts)) if date_parts else "Unknown",
                    "retrieved_at": self.current_timestamp(),
                    "excerpt": abstract[:1800],
                    "relationship_to_claim": "contextual",
                    "source_type": "academic",
                    "doi": doi
                })
        except requests.RequestException as error:
            print("[Crossref error]", error)
        except (ValueError, KeyError, TypeError) as error:
            print("[Crossref data error]", error)

        return results

    def search_openalex(self, query):
        results = []
        try:
            response = self.session.get(
                "https://api.openalex.org/works",
                params={"search": query, "per-page": 4},
                timeout=6
            )
            response.raise_for_status()
            items = response.json().get("results", [])

            for item in items:
                title = item.get("title") or "Untitled research"
                abstract = self.clean_abstract(
                    self.reconstruct_abstract(item.get("abstract_inverted_index"))
                )
                if len(abstract) < 120:
                    continue

                results.append({
                    "source_name": "OpenAlex: " + title,
                    "source_url": item.get("doi") or item.get("id") or "",
                    "published_at": item.get("publication_date") or "Unknown",
                    "retrieved_at": self.current_timestamp(),
                    "excerpt": abstract[:1800],
                    "relationship_to_claim": "contextual",
                    "source_type": "academic"
                })
        except requests.RequestException as error:
            print("[OpenAlex error]", error)
        except (ValueError, KeyError, TypeError) as error:
            print("[OpenAlex data error]", error)

        return results

    def search_evidence(self, query):
        if not isinstance(query, str) or not query.strip():
            return []

        query = query.strip()[:250]

        # Run all search providers in parallel for fast response
        with ThreadPoolExecutor(max_workers=4) as executor:
            f_wiki = executor.submit(self.search_wikipedia, query)
            f_ddg = executor.submit(self.search_duckduckgo, query)
            f_xref = executor.submit(self.search_crossref, query)
            f_oa = executor.submit(self.search_openalex, query)
            results = f_wiki.result() + f_ddg.result() + f_xref.result() + f_oa.result()

        unique = []
        seen = set()
        for item in results:
            key = item.get("doi") or item.get("source_url") or item.get("source_name")
            if not key or key in seen:
                continue
            seen.add(key)
            unique.append(item)

        return unique[:6]
