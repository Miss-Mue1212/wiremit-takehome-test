"""Shapes of the JSON going in and out of the API.

Field names are camelCase to match the brief (customerId, recipientId).
Money is returned as a string like "103.00" so no client turns it into a
float and loses cents.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

MAX_ID = 9_223_372_036_854_775_807  # largest value a PostgreSQL BIGINT can hold


class TransferStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class CreateTransferRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # reject unknown fields such as "fee"

    customerId: int = Field(gt=0, le=MAX_ID)
    recipientId: int = Field(gt=0, le=MAX_ID)
    amount: Decimal = Field(ge=10, le=1000, decimal_places=2,
                            description="USD, between 10 and 1000, at most 2 decimals")


class Transfer(BaseModel):
    id: int
    customerId: int
    recipientId: int
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: TransferStatus
    createdAt: datetime

    @classmethod
    def from_row(cls, row: dict) -> "Transfer":
        return cls(
            id=row["id"],
            customerId=row["customer_id"],
            recipientId=row["recipient_id"],
            amount=row["amount"],
            fee=row["fee"],
            total=row["total"],
            status=row["status"],
            createdAt=row["created_at"],
        )
