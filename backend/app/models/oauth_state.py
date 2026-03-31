from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime
from datetime import datetime, timezone


class OAuthState(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    shop: str = Field(index=True)
    state: str = Field(unique=True, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True))
    )
