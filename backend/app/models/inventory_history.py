from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime
from datetime import datetime, timezone
from pydantic import BaseModel

class InventoryHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    variant_id: int = Field(foreign_key="variant.id", index=True)
    sku: str | None = None
    quantity_before: int
    quantity_after: int
    changed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                        sa_column=Column(DateTime(timezone=True)))
    
class InventoryHistoryResponse(BaseModel):
    id: int
    variant_id: int
    sku: str | None
    quantity_before: int
    quantity_after: int
    changed_at: datetime
