
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env")

api_key = os.getenv("GOOGLE_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not api_key:
    raise RuntimeError("GOOGLE_API_KEY is missing.")

client = genai.Client(api_key=api_key)

print("Testing model:", model)

try:
    response = client.models.generate_content(
        model=model,
        contents="Reply with exactly: FacilityOps AI is working."
    )
    print("SUCCESS!")
    print(response.text)

except Exception as e:
    print("FAILED:", repr(e))
