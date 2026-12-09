from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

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


ActionName = Literal["keep", "cancel", "dispute"]  # spine Action enum


class RecurringItem(BaseModel):
    """One recurring item in the source PRD output schema. Fields owned by later stories stay null."""
    id: str = ""  # stable hash of normalised extracted merchant + channel (spine ID convention); set by detect, kept through enrich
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
    unused: bool = False  # the user's own mark, apart from the code's possibly_unused flag (E04-REQ-08)
    action: ActionName | None = None  # the user's choice, from the Session; never cached with the item
    enriched: bool = Field(default=False, exclude=True)  # True when Claude answered; fallbacks are not cached
