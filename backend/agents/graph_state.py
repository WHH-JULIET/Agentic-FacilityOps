from typing import Any, Optional, TypedDict


class EnergyAgentState(TypedDict, total=False):
    message: str
    conversation_id: str
    intent: str

    readings: list[dict[str, Any]]
    anomalies: list[dict[str, Any]]
    events: list[dict[str, Any]]

    data: dict[str, Any]
    analytics: dict[str, Any]
    evidence: list[dict[str, Any]]

    # Stores previous user and assistant messages for this conversation.
    chat_history: list[dict[str, Any]]

    answer: str
    provider: str
    error: Optional[str]