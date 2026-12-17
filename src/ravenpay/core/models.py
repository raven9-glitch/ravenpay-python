"""Core data models for RavenPay."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionStatus(StrEnum):
    PENDING = "pending"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    REVERSED = "reversed"
    UNKNOWN = "unknown"


class Money(BaseModel):
    model_config = ConfigDict(frozen=True)

    amount: Decimal = Field(..., ge=0)
    currency: str = Field(..., min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()


class CollectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference: str = Field(..., min_length=1, max_length=128)
    amount: Money
    msisdn: str = Field(..., description="Customer mobile number in E.164 or local format.")
    payer_message: str | None = Field(default=None, max_length=140)
    payee_note: str | None = Field(default=None, max_length=140)
    idempotency_key: str | None = None


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference: str
    provider: str
    status: TransactionStatus
    amount: Money | None = None
    msisdn: str | None = None
    provider_transaction_id: str | None = None
    provider_financial_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    reason: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class WebhookEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    reference: str | None = None
    status: TransactionStatus
    verified: bool
    raw: dict[str, Any] = Field(default_factory=dict)


class DisbursementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference: str = Field(..., min_length=1, max_length=128)
    amount: Money
    msisdn: str = Field(..., description="Recipient mobile number.")
    payee_message: str | None = Field(default=None, max_length=140)
    payer_note: str | None = Field(default=None, max_length=140)


class RefundRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference: str = Field(..., min_length=1, max_length=128)
    amount: Money
    reference_id_to_refund: str = Field(
        ...,
        description="Original MTN X-Reference-Id of the collection to refund.",
    )
    payer_message: str | None = Field(default=None, max_length=140)
    payee_note: str | None = Field(default=None, max_length=140)


class AccountBalance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available_balance: Decimal
    currency: str


class AccountHolderInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    msisdn: str
    active: bool


class BasicUserInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    given_name: str | None = None
    family_name: str | None = None
    birthdate: str | None = None
    locale: str | None = None
    gender: str | None = None
    status: str | None = None
