from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime
from datetime import datetime
from pydantic import BaseModel
 
class OrderHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    shopify_order_id: str = Field(index=True)
    variant_id: int = Field(foreign_key="variant.id", index=True)
    sku: str | None = None
    inventory_item_id: str = Field(index=True)
    quantity: int
    ordered_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

class OrderHistoryResponse(BaseModel):
    id: int
    shopify_order_id: str
    variant_id: int
    sku: str | None
    inventory_item_id: str
    quantity: int
    ordered_at: datetime
