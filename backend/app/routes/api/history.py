from fastapi import Depends, APIRouter, HTTPException, Request
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from app.services.api.auth import get_current_active_store
from app.models.inventory_history import InventoryHistory, InventoryHistoryResponse
from app.models.variants import Variant
from app.models.products import Product
from app.models.stores import Store
from app.models.order_history import OrderHistoryResponse, OrderHistory
from run import limiter


router = APIRouter()

@router.get("/inventory/history/{variant_sku}", response_model=list[InventoryHistoryResponse])
@limiter.limit("30/minute")
async def get_inventory_history(request: Request, variant_sku: str, store: Store = Depends(get_current_active_store),
                                 session: AsyncSession = Depends(get_session)):
    results = await session.execute(select(InventoryHistory).join(Variant).join(Product)
                                    .where(Product.store_id == store.id)
                                    .where(InventoryHistory.sku == variant_sku))
    history = results.scalars().all()
    if not history:
        raise HTTPException(status_code=404, detail="Variant not found.")
    return history

@router.get("/orders/recent", response_model=list[OrderHistoryResponse])
@limiter.limit("30/minute")
async def get_10_most_recent_orders(request: Request, store: Store = Depends(get_current_active_store),
                                 session: AsyncSession = Depends(get_session)):
    results = await session.execute(select(OrderHistory).join(Variant).join(Product)
                                    .where(Product.store_id == store.id)
                                    .order_by(OrderHistory.ordered_at.desc())
                                    .limit(10))
    history = results.scalars().all()
    return history

@router.get("/orders/{variant_sku}", response_model=list[OrderHistoryResponse])
@limiter.limit("30/minute")
async def get_order_history(request: Request, variant_sku: str, store: Store = Depends(get_current_active_store),
                                 session: AsyncSession = Depends(get_session)):
    results = await session.execute(select(OrderHistory).join(Variant).join(Product)
                                    .where(Product.store_id == store.id)
                                    .where(OrderHistory.sku == variant_sku))
    history = results.scalars().all()
    if not history:
        raise HTTPException(status_code=404, detail="Variant not found.")
    return history
