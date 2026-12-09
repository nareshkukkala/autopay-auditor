from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

# AD-4: amounts are Decimal in memory and 2-dp strings in JSON.
Money = Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str, when_used="json")]


class Transaction(BaseModel):
    date: date
    description: str
    debit: Money
    credit: Money
    balance: Money
