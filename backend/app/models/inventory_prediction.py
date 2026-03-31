from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime
from datetime import datetime, timezone
from pydantic import BaseModel


class InventoryPrediction(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    variant_id: int = Field(foreign_key="variant.id", index=True, unique=True)
    sku: str | None = None
    current_stock: int
    daily_sales_rate: float
    days_of_stock_remaining: float | None = None
    stockout_date: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    low_stock_warning: bool = Field(default=False)
    last_predicted_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True))
    )

class PredictionResponse(BaseModel):
    id: int
    variant_id: int
    sku: str | None 
    current_stock: int
    daily_sales_rate: float
    days_of_stock_remaining: float | None
    stockout_date: datetime | None
    low_stock_warning: bool
    last_predicted_at: datetime
