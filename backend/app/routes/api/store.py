from fastapi import Depends, APIRouter, Request

from app.models.stores import Store, StoreResponse
from app.services.api.auth import get_current_active_store
from run import limiter

router = APIRouter()

@router.get("/store/me", response_model=StoreResponse)
@limiter.limit("60/minute")
async def my_store(request: Request, store: Store = Depends(get_current_active_store)):
    return store
