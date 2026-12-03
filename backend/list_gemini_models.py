import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

if not api_key:
    print("API key not found.")
    raise SystemExit(1)

client = genai.Client(api_key=api_key)

try:
    print("\nModels available to your API key:\n")

    for model in client.models.list():
        actions = getattr(model, "supported_actions", [])
        if "generateContent" in actions:
            print(model.name)

except Exception as e:
    print("MODEL LIST ERROR:", repr(e))