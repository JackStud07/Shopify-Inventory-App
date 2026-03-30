from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlmodel import SQLModel
from database import engine
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.routes.shopify.auth import router as shopify_auth_router
from app.routes.shopify.inventory import router as inventory_router
from app.routes.shopify.gdpr import router as gdpr_router
from app.routes.shopify.webhooks import router as webhooks_router
from app.routes.api.history import router as history_router
from app.routes.api.predictions import router as predictions_router
from app.routes.api.products import router as products_router
from app.routes.api.store import router as store_router
from app.routes.api.variants import router as variants_router
from app.jobs.shopify.daily_prediction_job import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    start_scheduler()
    yield
    stop_scheduler()

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(gdpr_router)
app.include_router(shopify_auth_router)
app.include_router(inventory_router)
app.include_router(webhooks_router)
app.include_router(history_router)
app.include_router(predictions_router)
app.include_router(products_router)
app.include_router(store_router)
app.include_router(variants_router)
