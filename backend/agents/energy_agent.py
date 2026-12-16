import logging
from uuid import uuid4

from agents.graph_builder import energy_graph

logger = logging.getLogger(__name__)


class EnergyAgent:

    def chat(
        self,
        message: str,
        conversation_id: str | None = None
    ) -> dict:

        conversation_id = conversation_id or str(uuid4())

        initial_state = {
            "message": message,
            "conversation_id": conversation_id,
            "error": None,
        }

        # Each conversation ID has its own persistent checkpoint history.
        config = {
            "configurable": {
                "thread_id": conversation_id
            }
        }

        try:
            result = energy_graph.invoke(
                initial_state,
                config=config
            )

            return {
                "conversation_id": conversation_id,
                "answer": result.get(
                    "answer",
                    "No answer generated."
                ),
                "intent": result.get("intent", "general"),
                "evidence": result.get("evidence", []),
                "data": result.get("analytics", {}),
                "provider": result.get("provider", "gemini"),
                "error": result.get("error"),
            }

        except Exception as exc:
            logger.exception(
                "LangGraph Energy Agent execution failed conversation_id=%s",
                conversation_id,
            )

            return {
                "conversation_id": conversation_id,
                "answer": "The Energy Agent encountered an internal error.",
                "intent": "error",
                "evidence": [],
                "data": {},
                "provider": "gemini-error",
                "error": str(exc),
            }