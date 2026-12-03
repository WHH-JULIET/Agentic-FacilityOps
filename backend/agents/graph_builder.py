import os

from dotenv import load_dotenv
from pymongo import MongoClient
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.mongodb import MongoDBSaver

from agents.graph_state import EnergyAgentState
from agents.graph_nodes import (
    classify_intent_node,
    retrieve_data_node,
    analyze_energy_node,
    generate_response_node,
)

load_dotenv()

MONGO_URL = os.getenv(
    "MONGO_URL",
    "mongodb://localhost:27017/"
)

# Dedicated MongoDB client and database for LangGraph memory.
checkpoint_client = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=5000
)

checkpointer = MongoDBSaver(
    checkpoint_client,
    db_name="facilityops_memory"
)


def build_energy_graph():
    workflow = StateGraph(EnergyAgentState)

    workflow.add_node("classify_intent", classify_intent_node)
    workflow.add_node("retrieve_data", retrieve_data_node)
    workflow.add_node("analyze_energy", analyze_energy_node)
    workflow.add_node("generate_response", generate_response_node)

    workflow.add_edge(START, "classify_intent")
    workflow.add_edge("classify_intent", "retrieve_data")
    workflow.add_edge("retrieve_data", "analyze_energy")
    workflow.add_edge("analyze_energy", "generate_response")
    workflow.add_edge("generate_response", END)

    return workflow.compile(checkpointer=checkpointer)


energy_graph = build_energy_graph()