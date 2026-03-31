from fastapi import Depends, HTTPException, APIRouter, Request
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from app.services.api.auth import get_current_active_store
from app.models.inventory_prediction import InventoryPrediction, PredictionResponse
from app.models.products import Product
from app.models.variants import Variant
from app.models.stores import Store
from run import limiter

router = APIRouter()

@router.get("/predictions", response_model=list[PredictionResponse])
@limiter.limit("60/minute")
async def get_all_predictions(request: Request, store: Store = Depends(get_current_active_store), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(InventoryPrediction).join(Variant).join(Product)
                            .where(Product.store_id == store.id))
    predictions = result.scalars().all()
    return predictions

@router.get("/predictions/alerts", response_model=list[PredictionResponse])
@limiter.limit("60/minute")
async def get_alerted_predictions(request: Request, store: Store = Depends(get_current_active_store), session: AsyncSession = Depends(get_session)):
    results = await session.execute(select(InventoryPrediction).join(Variant).join(Product)
                                    .where(InventoryPrediction.low_stock_warning == True)
                                    .where(Product.store_id == store.id))
    predictions = results.scalars().all()
    return predictions

@router.get("/predictions/overstocked", response_model=list[PredictionResponse])
@limiter.limit("60/minute")
async def top_5_overstocked(request: Request, store: Store = Depends(get_current_active_store), session: AsyncSession = Depends(get_session)):
    results = await session.execute(select(InventoryPrediction).join(Variant).join(Product)
                                    .where(Product.store_id == store.id)
                                    .where(InventoryPrediction.days_of_stock_remaining != None)
                                    .order_by(InventoryPrediction.days_of_stock_remaining.desc())
                                    .limit(5))
    bottom_five = results.scalars().all()
    return bottom_five

@router.get("/predictions/{variant_sku}", response_model=PredictionResponse)
@limiter.limit("60/minute")
async def get_prediction(request: Request, variant_sku: str, store: Store = Depends(get_current_active_store), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(InventoryPrediction).join(Variant).join(Product)
                                   .where(Product.store_id == store.id)
                                   .where(InventoryPrediction.sku == variant_sku))
    prediction = result.scalars().first()
    if not prediction:
        raise HTTPException(status_code=404, detail="Variant not found.")
    return prediction
