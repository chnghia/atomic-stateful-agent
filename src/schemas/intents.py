"""
Intent Classification Schemas.

These schemas are used by the Orchestrator to:
1. Classify user intent (which sub-agent to route to)
2. Detect draft actions (create/refine/commit/cancel)
3. Detect recall requests (edit existing records)
"""

from typing import Literal
from pydantic import BaseModel, Field


class IntentClassification(BaseModel):
    """
    Output schema for the Orchestrator's intent classification.
    
    Used to route user messages to the appropriate sub-agent
    while respecting the Sticky Router pattern.
    """
    
    intent: Literal["daily_log", "finance", "chat", "stop"] = Field(
        description="The classified user intent. 'daily_log' for task management, "
                    "'finance' for financial operations, 'chat' for general conversation, "
                    "'stop' to cancel current operation."
    )
    
    confidence: float = Field(
        ge=0.0, le=1.0,
        default=0.8,
        description="Confidence score for the classification"
    )
    
    reason: str = Field(
        description="Brief explanation of why this intent was selected"
    )
    
    is_edit_request: bool = Field(
        default=False,
        description="True if user wants to edit an existing record (triggers Recall & Hydrate)"
    )
    
    edit_query: str | None = Field(
        default=None,
        description="Search query to find the record to edit (e.g., 'task hồi nãy')"
    )


class DraftAction(BaseModel):
    """
    Output schema for detecting what action to take on the current draft.
    
    Used by sub-agents to determine the next step in the Draft Lifecycle.
    """
    
    action: Literal["create", "refine", "commit", "cancel", "list"] = Field(
        description="The action to take: "
                    "'create' = initialize new draft, "
                    "'refine' = update existing draft fields, "
                    "'commit' = save draft to database, "
                    "'cancel' = discard draft and release lock, "
                    "'list' = show recent tasks"
    )
    
    extracted_fields: dict = Field(
        default_factory=dict,
        description="Fields extracted from user message to apply to draft"
    )
    
    user_confirmation: str = Field(
        default="",
        description="Message to show user for confirmation"
    )
