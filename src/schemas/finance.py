"""
Finance Schemas.
"""

from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field


class FinanceDraft(BaseModel):
    """
    Schema for a finance transaction while in draft state.
    """
    
    type: Literal["income", "expense"] = Field(
        default="expense",
        description="Type of transaction: income or expense"
    )
    
    amount: float = Field(
        default=0.0,
        description="Transaction amount"
    )
    
    description: str = Field(
        default="",
        description="Description of the transaction"
    )
    
    date: str | None = Field(
        default=None,
        description="Date of the transaction (optional)"
    )

    def to_dict(self) -> dict:
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: dict) -> "FinanceDraft":
        return cls(**data)


class FinanceRecord(BaseModel):
    """
    Schema for a persisted finance record in MockDB.
    """
    
    id: str
    created_at: datetime
    updated_at: datetime
    
    type: Literal["income", "expense"]
    amount: float
    description: str
    date: str | None = None
    
    @classmethod
    def from_db_record(cls, record: dict) -> "FinanceRecord":
        return cls(
            id=record["id"],
            created_at=datetime.fromisoformat(record["created_at"]),
            updated_at=datetime.fromisoformat(record["updated_at"]),
            type=record.get("type", "expense"),
            amount=record.get("amount", 0.0),
            description=record.get("description", ""),
            date=record.get("date"),
        )


class FinanceExtraction(BaseModel):
    """
    Output schema for extracting finance information.
    """
    
    type: Literal["income", "expense"] = Field(
        description="Whether it's income or an expense"
    )
    
    amount: float = Field(
        description="The numerical amount"
    )
    
    description: str = Field(
        description="What the money was spent on or where it came from"
    )
    
    date: str | None = Field(
        default=None,
        description="Date of transaction if mentioned"
    )


class FinanceRefinement(BaseModel):
    """
    Output schema for refining a finance draft.
    """
    
    updated_fields: dict = Field(
        description="Dictionary of field names to new values"
    )
    
    summary: str = Field(
        description="Human-readable summary of changes made"
    )
