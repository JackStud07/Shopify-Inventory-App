from sqlmodel import SQLModel, Field
from pydantic import BaseModel

class Store(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    shop_domain: str = Field(unique=True, index=True)
    access_token: str = Field(default="")
    is_active: bool = Field(default=True)


class StoreResponse(BaseModel):
    shop_domain: str

    class Config:
        from_attributes = True
