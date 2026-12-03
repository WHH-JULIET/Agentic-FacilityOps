from services.gemini_service import GeminiService

print("Initializing FacilityOps Gemini Service...")

service = GeminiService()

print("Sending test question...")

answer = service.generate_energy_answer(
    question="Explain electricity demand monitoring.",
    intent="general",
    analytics={},
    evidence=[],
    data={}
)

print("\nFACILITYOPS GEMINI RESPONSE:")
print(answer)