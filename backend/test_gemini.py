from config import Config
from google import genai

client = genai.Client(api_key=Config.GEMINI_API_KEY)

try:
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Reply with exactly: TruthLens Gemini connection successful"
    )

    print("API STATUS: SUCCESS")
    print(response.text)

except Exception as e:
    print("API STATUS: FAILED")
    print(type(e).__name__, e)
