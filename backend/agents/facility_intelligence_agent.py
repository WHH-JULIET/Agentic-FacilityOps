from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from services.facility_intelligence_service import FacilityIntelligenceService


class FacilityIntelligenceState(TypedDict):
    facility_id: str
    result: dict
    error: str


def execute_intelligence(state: FacilityIntelligenceState):
    service = FacilityIntelligenceService()
    try:
        result = service.analyze(state.get("facility_id", "FAC-001"))
        return {"facility_id": state.get("facility_id", "FAC-001"), "result": result, "error": ""}
    except Exception as error:
        return {"facility_id": state.get("facility_id", "FAC-001"), "result": {}, "error": str(error)}
    finally:
        service.close()


def build_facility_intelligence_graph():
    graph = StateGraph(FacilityIntelligenceState)
    graph.add_node("analyze", execute_intelligence)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", END)
    return graph.compile()


facility_intelligence_graph = build_facility_intelligence_graph()
