from fastapi import Depends, APIRouter, Request
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.products import Product, ProductResponse
from app.models.stores import Store
from app.services.api.auth import get_current_active_store
from database import get_session
from run import limiter

router = APIRouter()

@router.get("/products", response_model=list[ProductResponse])
@limiter.limit("60/minute")
async def get_all_products(request: Request, store: Store = Depends(get_current_active_store), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Product)
                                   .where(Product.store_id == store.id)
                                   .options(selectinload(Product.variants)))
    products = result.scalars().all()
    return products
