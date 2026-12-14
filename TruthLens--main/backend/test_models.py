
from config import Config
from google import genai

client = genai.Client(api_key=Config.GEMINI_API_KEY)

try:
    print("Checking available Gemini models...\n")

    for model in client.models.list():
        if "flash" in model.name.lower():
            print(model.name)

except Exception as e:
    print("ERROR:", type(e).__name__, e)
