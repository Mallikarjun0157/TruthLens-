
from services.gemini_service import GeminiService

# Initialize Gemini
gemini = GeminiService()

# Test 1: Claim extraction
sample_text = """
India's Chandrayaan-3 mission successfully landed near the Moon's south polar region on August 23, 2023.
The Earth revolves around the Sun.
The Moon is a star.
"""

print("\n--- TEST 1: CLAIM EXTRACTION ---")

claims = gemini.extract_claims(sample_text)

for index, item in enumerate(claims, start=1):
    print(f"\nClaim {index}:")
    print(item)

print("\nTotal claims extracted:", len(claims))


# Test 2: Evidence comparison
print("\n--- TEST 2: EVIDENCE COMPARISON ---")

claim = "The Moon is a star."

evidence = [
    {
        "source_name": "NASA Solar System Exploration",
        "source_url": "https://science.nasa.gov/moon/",
        "excerpt": "The Moon is Earth's natural satellite. It is not a star.",
        "relationship_to_claim": "contextual",
        "source_type": "official"
    }
]

result = gemini.compare_evidence(claim, evidence)

print("\nVerdict:", result["verdict"])
print("Explanation:", result["explanation"])
print("Confidence:", result["confidence"])
print("Limitations:", result["limitations"])
