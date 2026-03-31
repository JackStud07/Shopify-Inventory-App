
from sqlmodel import SQLModel, Field, Relationship
from pydantic import BaseModel
from typing import TYPE_CHECKING
from app.models.variants import VariantResponse

if TYPE_CHECKING:
    from app.models.variants import Variant

class Product(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    store_id: int = Field(foreign_key="store.id", index=True)
    shopify_product_id: str = Field(unique=True, index=True)
    title: str
    total_inventory: int = Field(default=0)
    variants: list["Variant"] = Relationship(back_populates="product")

class ProductResponse(BaseModel):
    id: int
    shopify_product_id: str
    title: str
    total_inventory: int
    variants: list[VariantResponse]

    class Config:
        from_attributes = True
