from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from app.services.shopify.inventory_sync import sync_inventory
from app.services.shopify.prediction_service import fetch_and_backfill_orders
from app.models.stores import Store
from app.services.api.auth import get_current_active_store
from run import limiter

router = APIRouter()

@router.get("/inventory")
@limiter.limit("10/hour")
async def get_inventory(request: Request,
                         store: Store = Depends(get_current_active_store), db: AsyncSession = Depends(get_session)):
    return await sync_inventory(store.shop_domain, db)

@router.get("/backfill-orders")
@limiter.limit("3/day")
async def backfill_orders(request: Request, store: Store = Depends(get_current_active_store), db: AsyncSession = Depends(get_session)):
    await fetch_and_backfill_orders(store.shop_domain, db)
    return {"message": f"Order history backfilled and predictions generated for {store.shop_domain}"}
