"""
Finance Node - Placeholder Sub-Agent.

This module is a placeholder for the Finance sub-agent.
It demonstrates routing but does not implement full functionality.

In a complete implementation, this would handle:
- Income tracking
- Expense tracking
- Budget queries
"""

from ..state import AgentState, clear_draft_state


def finance_node(state: AgentState) -> dict:
    """
    Finance Sub-Agent: Placeholder implementation.
    
    Returns a stub response indicating the feature is not yet implemented.
    Demonstrates that the routing system works correctly.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with placeholder response
    """
    print("\n💰 [FINANCE] Processing message...")
    print("   → Placeholder: Finance features coming soon")
    
    # Clear the intent lock since we're not actually processing anything
    return {
        **clear_draft_state(state),
        "final_response": "💰 Finance Agent (Placeholder)\n\n"
                         "Finance management features are under development.\n"
                         "In the full version, you will be able to:\n"
                         "  - Income: 'Record income 5 million from salary'\n"
                         "  - Expense: 'Spent 200k on lunch'\n"
                         "  - View balance: 'How much money is left?'\n\n"
                         "Anything else?",
    }
