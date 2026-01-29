"""
Daily Log Schemas.

These schemas define the structure for task management:
- TaskDraft: Working memory structure during drafting
- TaskRecord: Persisted record structure in MockDB
"""

from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field


class TaskDraft(BaseModel):
    """
    Schema for a task while in draft state (not yet committed).
    
    This is stored in `state['active_draft']` during the Draft-Commit cycle.
    """
    
    title: str = Field(
        description="The main title/description of the task"
    )
    
    priority: Literal["low", "normal", "high", "urgent"] = Field(
        default="normal",
        description="Task priority level"
    )
    
    status: Literal["pending", "in_progress", "completed"] = Field(
        default="pending",
        description="Current status of the task"
    )
    
    notes: str | None = Field(
        default=None,
        description="Additional notes or context"
    )
    
    tags: list[str] = Field(
        default_factory=list,
        description="Tags for categorization"
    )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for storage."""
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: dict) -> "TaskDraft":
        """Create from dictionary."""
        return cls(**data)


class TaskRecord(BaseModel):
    """
    Schema for a persisted task record in MockDB.
    
    Extends TaskDraft with metadata fields added by the database.
    """
    
    id: str = Field(
        description="Unique record identifier"
    )
    
    created_at: datetime = Field(
        description="When the record was created"
    )
    
    updated_at: datetime = Field(
        description="When the record was last updated"
    )
    
    # Task fields
    title: str
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    status: Literal["pending", "in_progress", "completed"] = "pending"
    notes: str | None = None
    tags: list[str] = Field(default_factory=list)
    
    @classmethod
    def from_db_record(cls, record: dict) -> "TaskRecord":
        """Create from MockDB record dictionary."""
        return cls(
            id=record["id"],
            created_at=datetime.fromisoformat(record["created_at"]),
            updated_at=datetime.fromisoformat(record["updated_at"]),
            title=record.get("title", ""),
            priority=record.get("priority", "normal"),
            status=record.get("status", "pending"),
            notes=record.get("notes"),
            tags=record.get("tags", []),
        )


class TaskExtraction(BaseModel):
    """
    Output schema for extracting task information from user message.
    
    Used by AtomicUnit to parse natural language into structured task data.
    """
    
    title: str = Field(
        description="The main task title extracted from user message"
    )
    
    priority: Literal["low", "normal", "high", "urgent"] | None = Field(
        default=None,
        description="Priority if mentioned, else None"
    )
    
    notes: str | None = Field(
        default=None,
        description="Any additional details mentioned"
    )
    
    tags: list[str] = Field(
        default_factory=list,
        description="Any tags or categories mentioned"
    )


class TaskRefinement(BaseModel):
    """
    Output schema for refining an existing draft.
    
    Used by AtomicUnit to determine which fields to update.
    """
    
    updated_fields: dict = Field(
        description="Dictionary of field names to new values"
    )
    
    summary: str = Field(
        description="Human-readable summary of changes made"
    )
