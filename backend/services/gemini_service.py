
import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


class GeminiService:

    def __init__(self):
        api_key = (
            os.getenv("GOOGLE_API_KEY")
            or os.getenv("GEMINI_API_KEY")
        )

        if not api_key:
            raise RuntimeError(
                "Gemini API key missing. Add GOOGLE_API_KEY to backend/.env"
            )

        self.model_name = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=120000
            )
        )

    def generate_energy_answer(
        self,
        question,
        intent,
        analytics,
        evidence,
        data,
        chat_history=None
    ):

        context = {
            "intent": intent,
            "analytics": analytics or {},
            "evidence": evidence or [],
            "retrieved_data": data or {}
        }

        context_json = json.dumps(
            context,
            default=str,
            indent=2
        )[:16000]

        # Prepare previous conversation.
        history_text = "No previous conversation."

        if chat_history:
            history_text = "\n".join(
                f"{item.get('role', 'unknown')}: "
                f"{item.get('content', '')}"
                for item in chat_history
            )

        system_prompt = """
You are FacilityOps Energy Intelligence Agent.

Your responsibilities:
1. Explain electricity demand and generation patterns.
2. Analyse energy readings retrieved from MongoDB.
3. Explain detected anomalies.
4. Identify high-demand periods.
5. Provide practical energy efficiency recommendations.
6. Answer questions clearly and professionally.

Important rules:
- Use only the supplied evidence for numerical claims.
- Never invent energy readings or measurements.
- The current dataset represents India-level grid electricity data,
  not individual building-level meter or IoT data.
- An anomaly flag indicates an unusual reading, not a confirmed fault.
- Explain the scope of calculations when relevant.
- Do not claim verified cost savings without supporting data.
- If information is missing, clearly state that.
- Format answers using clear headings and bullet points where useful.
"""

        user_prompt = f"""
PREVIOUS CONVERSATION:
{history_text}

CURRENT USER QUESTION:
{question}

CLASSIFIED INTENT:
{intent}

RETRIEVED ENERGY DATA:
{context_json}

Answer the current question using the retrieved evidence.
Use previous conversation context when the current question is a follow-up.
Do not invent facts or measurements.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[
                system_prompt,
                user_prompt
            ],
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=1200
            )
        )

        answer = (response.text or "").strip()

        if not answer:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return answer
