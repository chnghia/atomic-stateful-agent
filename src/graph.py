"""
Graph Builder - LangGraph State Graph Configuration.

This module builds the LangGraph StateGraph with:
- Entry point: Orchestrator
- Conditional edges for routing
- Sub-agent nodes
- Human-in-the-loop flow

Architecture:
    ┌─────────────────────────────────────────┐
    │           ORCHESTRATION LAYER           │
    │              (LangGraph)                │
    │                                         │
    │  ┌─────────────────────────────────┐    │
    │  │         Orchestrator            │    │
    │  │    (Sticky Router + Intent)     │    │
    │  └──────────────┬──────────────────┘    │
    │                 │                       │
    │       ┌─────────┼─────────┐             │
    │       │         │         │             │
    │  ┌────▼────┐ ┌──▼───┐ ┌───▼──┐          │
    │  │DailyLog │ │Finance│ │ END  │          │
    │  │  Agent  │ │ Agent │ │      │          │
    │  └────┬────┘ └──┬───┘ └──────┘          │
    │       │         │                       │
    │       └─────────┴───────► END           │
    └─────────────────────────────────────────┘
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import AgentState
from .nodes.orchestrator import orchestrator_node, route_to_agent
from .nodes.daily_log import daily_log_node
from .nodes.finance import finance_node


def build_graph(with_memory: bool = True):
    """
    Build the LangGraph StateGraph for the Atomic Stateful Agent.
    
    Args:
        with_memory: If True, use MemorySaver for state persistence
        
    Returns:
        Compiled LangGraph application
    """
    # Create the graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("daily_log", daily_log_node)
    workflow.add_node("finance", finance_node)
    
    # Set entry point
    workflow.set_entry_point("orchestrator")
    
    # Add conditional edges from orchestrator
    workflow.add_conditional_edges(
        "orchestrator",
        route_to_agent,
        {
            "daily_log": "daily_log",
            "finance": "finance",
            "end": END,
        }
    )
    
    # All sub-agents go to END (wait for next user input)
    workflow.add_edge("daily_log", END)
    workflow.add_edge("finance", END)
    
    # Compile with or without memory
    if with_memory:
        checkpointer = MemorySaver()
        return workflow.compile(checkpointer=checkpointer)
    else:
        return workflow.compile()


def get_graph_state(app, thread_id: str) -> dict:
    """
    Get the current state of a conversation thread.
    
    Args:
        app: Compiled LangGraph application
        thread_id: Thread/session identifier
        
    Returns:
        Current state dictionary
    """
    config = {"configurable": {"thread_id": thread_id}}
    state = app.get_state(config)
    return state.values if state else {}


def invoke_graph(app, user_message: str, thread_id: str) -> dict:
    """
    Invoke the graph with a user message.
    
    Args:
        app: Compiled LangGraph application
        user_message: The user's message
        thread_id: Thread/session identifier
        
    Returns:
        Final state after processing
    """
    from langchain_core.messages import HumanMessage
    
    config = {"configurable": {"thread_id": thread_id}}
    
    result = app.invoke(
        {"messages": [HumanMessage(content=user_message)]},
        config=config,
    )
    
    return result
