from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer

# AD-4: amounts are Decimal in memory and 2-dp strings in JSON.
Money = Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str, when_used="json")]


class Transaction(BaseModel):
    date: date
    description: str
    debit: Money
    credit: Money
    balance: Money


class Amount(BaseModel):
    date: date
    amount: Money


class RecurringItem(BaseModel):
    """One recurring item in the source PRD output schema. Fields owned by later stories stay null."""
    merchant: str
    raw_narration: str
    category: str | None = None
    channel: str
    frequency: str
    amounts: list[Amount]
    monthly_cost: Money
    yearly_cost: Money
    flags: list[dict] = []
    merchant_confidence: str | None = None
    explanation: str | None = None
    is_this_yours: bool = False
    enriched: bool = Field(default=False, exclude=True)  # True when Claude answered; fallbacks are not cached
