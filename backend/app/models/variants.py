from sqlmodel import SQLModel, Field, Relationship
from pydantic import BaseModel
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.products import Product

class Variant(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    shopify_variant_id: str = Field(unique=True, index=True)
    inventory_item_id: str = Field(index=True)
    title: str
    sku: str | None = None
    inventory_quantity: int = Field(default=0)
    product: "Product" = Relationship(back_populates="variants")

class VariantResponse(BaseModel):
    id: int
    shopify_variant_id: str
    title: str
    sku: str | None
    inventory_quantity: int

    class Config:
        from_attributes = True
