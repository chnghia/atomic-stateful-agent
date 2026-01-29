"""
AgentState - Global State Schema for the LangGraph Orchestration.

This module defines the shared state that flows through all nodes in the graph.
State follows the "State Over Syntax" philosophy - we rely on rigid state fields
to dictate agent behavior rather than prompt engineering.
"""

from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    The global state passed between all nodes in the LangGraph.
    
    This state implements the Draft-Commit Protocol where:
    - `active_draft` holds the working memory (not yet persisted)
    - `record_id` determines INSERT vs UPDATE behavior
    - `active_intent` enables "Sticky Routing" (intent locking)
    
    Attributes:
        messages: Chat history with automatic message aggregation
        active_intent: The "Sticky Lock" - if set, routing bypasses classification
        active_draft: Working memory for entity manipulation (decoupled from DB)
        record_id: None = New Record, Value = Existing Record (Update Mode)
        final_response: Unified output text for the frontend
    """
    
    # Chat history with LangGraph's message aggregation
    messages: Annotated[list[BaseMessage], add_messages]
    
    # Sticky Router: Locks routing to a specific sub-agent
    # Values: "daily_log", "finance", None
    active_intent: str | None
    
    # Draft-Commit Protocol: Working memory before persistence
    active_draft: dict | None
    
    # Entity Awareness: Determines INSERT vs UPDATE
    record_id: str | None
    
    # Recall & Hydrate: Search query for finding existing records
    edit_query: str | None
    
    # Single Persona Output: Unified response to frontend
    final_response: str


def create_initial_state() -> AgentState:
    """Create a fresh initial state for a new session."""
    return {
        "messages": [],
        "active_intent": None,
        "active_draft": None,
        "record_id": None,
        "edit_query": None,
        "final_response": "",
    }


def clear_draft_state(state: AgentState) -> dict:
    """Clear the draft-related state fields after commit or cancel."""
    return {
        "active_intent": None,
        "active_draft": None,
        "record_id": None,
        "edit_query": None,
    }
