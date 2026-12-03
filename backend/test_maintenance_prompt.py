
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
load_dotenv(Path(__file__).resolve().parent / ".env")

api_key = os.getenv("GOOGLE_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemma-4-31b-it")

client = genai.Client(api_key=api_key)

prompt = """
You are FacilityOps Maintenance Agent.

Maintenance data:
Asset AST-001:
Temperature: 85 C
Vibration: 8.5 mm/s
Health status: Critical

Question:
Which assets need maintenance attention?

Give a short practical answer.
"""

print("Testing:", model)

try:
    response = client.models.generate_content(
        model=model,
        contents=prompt
    )
    print("\nSUCCESS:")
    print(response.text)

except Exception as e:
    print("\nFAILED:")
    print(repr(e))
