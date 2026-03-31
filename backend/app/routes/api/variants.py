from fastapi import Depends, APIRouter, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.variants import Variant, VariantResponse
from app.models.products import Product
from app.models.stores import Store
from database import get_session
from app.services.api.auth import get_current_active_store
from run import limiter

router = APIRouter()

@router.get("/variants/{sku}", response_model=VariantResponse)
@limiter.limit("60/minute")
async def get_variant(request: Request, sku: str, store: Store = Depends(get_current_active_store),
                 session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Variant).join(Product)
                            .where(Variant.sku == sku)
                            .where(Product.store_id == store.id))
    variant = result.scalars().first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found.")
    return variant
