
from services.source_search import SourceSearchService

search = SourceSearchService()

query = "climate change effects on global temperature"

results = search.search_evidence(query)

print("\nTotal real research results:", len(results))

for index, item in enumerate(results, start=1):
    print(f"\n--- Result {index} ---")
    print("Source:", item["source_name"])
    print("URL:", item["source_url"])
    print("Date:", item["published_at"])
    print("Evidence:", item["excerpt"][:300])
