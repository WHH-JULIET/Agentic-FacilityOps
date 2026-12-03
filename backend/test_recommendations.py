
import json

from services.energy_recommendation_service import (
    EnergyRecommendationService
)

service = EnergyRecommendationService()

print("Generating energy recommendations...")

result = service.generate_recommendations()

print("\nTOTAL RECOMMENDATIONS:", result["total"])
print("READINGS ANALYZED:", result["readings_analyzed"])
print("ANOMALIES ANALYZED:", result["anomalies_analyzed"])

print("\nRECOMMENDATIONS:")

print(
    json.dumps(
        result,
        indent=4,
        default=str
    )
)
