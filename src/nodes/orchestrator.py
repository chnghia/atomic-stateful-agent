"""
Orchestrator Node - The Sticky Router.

This module implements the entry point for all user messages.
It handles:
1. Intent classification (if no active_intent)
2. Sticky routing (if active_intent is set)
3. Stop/Cancel handling (release locks)

The Orchestrator embodies "State Over Syntax" - routing decisions
are made based on state fields, not prompt engineering.
"""

from pathlib import Path
from typing import Literal

from langchain_core.messages import HumanMessage, AIMessage

from ..core import AtomicUnit
from ..state import AgentState, clear_draft_state
from ..schemas.intents import IntentClassification


# Create AtomicUnit for intent classification
intent_classifier = AtomicUnit(
    template_name="intent_classification.j2",
    output_schema=IntentClassification,
    temperature=0.3,
    max_retries=2,
    prompts_dir=Path(__file__).parent.parent / "prompts",
)


def orchestrator_node(state: AgentState) -> dict:
    """
    Orchestrator: The Sticky Router entry point.
    
    Implements the routing logic:
    1. If active_intent is set → route directly (Sticky)
    2. If active_intent is None → classify intent
    3. If intent is "stop" → clear state and return to idle
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state dict with routing decision
    """
    # Extract the last user message
    messages = state.get("messages", [])
    if not messages:
        return {"final_response": "Hi! How can I help you?"}
    
    last_message = messages[-1]
    if not isinstance(last_message, HumanMessage):
        return {}
    
    user_message = last_message.content
    active_intent = state.get("active_intent")
    active_draft = state.get("active_draft")
    
    print(f"\n🔀 [ORCHESTRATOR] Processing message...")
    print(f"   Active Intent: {active_intent}")
    print(f"   Has Draft: {active_draft is not None}")
    
    # STICKY ROUTING: If intent is locked, check for stop/cancel only
    if active_intent:
        # Quick check for stop keywords without LLM call
        stop_keywords = ["cancel", "stop", "exit", "abort", "discard"]
        if any(keyword in user_message.lower() for keyword in stop_keywords):
            print("   → User requested STOP, clearing state")
            return {
                **clear_draft_state(state),
                "final_response": "❌ Cancelled. Anything else?",
            }
        
        # Route directly to the locked agent
        print(f"   → Sticky routing to: {active_intent}")
        return {"final_response": ""}  # Clear response to ensure routing continues
    
    # NO ACTIVE INTENT: Classify intent
    print("   → Classifying intent...")
    
    # Prepare context for classification
    context = {
        "user_message": user_message,
        "active_intent": active_intent,
        "active_draft": active_draft,
        "chat_history": messages[-5:] if len(messages) > 1 else None,
    }
    
    # Call AtomicUnit for classification
    try:
        classification = intent_classifier.run(context)
    except Exception as e:
        print(f"   ⚠️ Classification error: {e}")
        # Fallback to chat
        return {
            "active_intent": None,
            "final_response": f"Sorry, I didn't understand. Could you clarify?",
        }
    
    print(f"   Intent: {classification.intent}")
    print(f"   Confidence: {classification.confidence:.2f}")
    print(f"   Reason: {classification.reason}")
    
    # Handle STOP intent
    if classification.intent == "stop":
        return {
            **clear_draft_state(state),
            "final_response": "👋 OK, let me know if you need anything!",
        }
    
    # Handle CHAT intent (no state change, direct response)
    if classification.intent == "chat":
        return {
            "active_intent": None,
            "final_response": "💬 " + classification.reason,  # Simple chat response
        }
    
    # Lock intent for daily_log or finance
    return {
        "active_intent": classification.intent,
        "edit_query": classification.edit_query if classification.is_edit_request else None,
        "final_response": "",  # Clear response to ensure routing continues
    }


def route_to_agent(state: AgentState) -> Literal["daily_log", "finance", "end"]:
    """
    Conditional routing function for LangGraph.
    
    Pure orchestration logic - no LLM calls.
    Routes based on active_intent field.
    
    Args:
        state: Current agent state
        
    Returns:
        Node name to route to
    """
    active_intent = state.get("active_intent")
    final_response = state.get("final_response", "")
    
    # If we already have a final response, end the flow
    if final_response:
        return "end"
    
    # Route to appropriate sub-agent
    if active_intent == "daily_log":
        return "daily_log"
    elif active_intent == "finance":
        return "finance"
    else:
        return "end"
