from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal["New", "Processing", "Completed", "Cancelled"]
Priority = Literal["High", "Medium", "Low"]


class OrderInput(BaseModel):
    customer_name: str = Field(min_length=1, max_length=120)
    product_description: str = Field(min_length=5, max_length=3000)
    status: Status = "New"

    @field_validator("customer_name", "product_description", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class OrderOutput(OrderInput):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    priority: Priority
    confidence: float
    revision: int
    created_at: datetime
    updated_at: datetime


class PredictionInput(BaseModel):
    product_description: str = Field(min_length=5, max_length=3000)


class LogOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    order_revision: int
    state: str
    email_content: str | None
    error_message: str | None
    model: str | None
    attempts: int
    created_at: datetime
    updated_at: datetime
