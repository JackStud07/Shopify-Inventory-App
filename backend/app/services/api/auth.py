import hmac as hmac_lib
import hashlib
import base64
import secrets
from jose import jwt, JWTError
from fastapi import HTTPException, Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta, timezone, datetime

from settings import settings
from database import get_session
from app.models.stores import Store
from app.models.oauth_state import OAuthState

oauth_scheme = OAuth2PasswordBearer(tokenUrl="login", auto_error=False)

state_ttl_minutes = 10

async def generate_and_store_state(shop: str, db: AsyncSession) -> str:
    state = secrets.token_urlsafe(32)
    oauth_state = OAuthState(shop=shop, state=state)
    db.add(oauth_state)
    await db.commit()
    return state

async def verify_and_confirm_state(shop: str, state: str, db: AsyncSession) -> None:
    result = await db.execute(select(OAuthState).where(OAuthState.shop == shop))
    entry = result.scalars().first()

    if entry is None:
        raise HTTPException(status_code=403, detail="No pending OAuth state for this shop.")

    age = datetime.now(timezone.utc) - entry.created_at
    if age > timedelta(minutes=state_ttl_minutes):
        await db.delete(entry)
        await db.commit()
        raise HTTPException(status_code=403, detail="OAuth state has expired. Please restart and try again.")

    if not secrets.compare_digest(entry.state, state):
        await db.delete(entry)
        await db.commit()
        raise HTTPException(status_code=403, detail="Invalid OAuth state.")

    await db.delete(entry)
    await db.commit()

def verify_shopify_session_token(token: str) -> str:
    try:
        payload = jwt.decode(
            token,
            settings.shopify_api_secret,
            algorithms=["HS256"],
            options={"verify_aud": False}
        )
        dest: str = payload.get("dest", "")
        shop = dest.replace("https://", "").replace("http://", "").rstrip("/")
        if not shop:
            raise HTTPException(status_code=401, detail="Invalid session token: no shop")
        return shop
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid session token: {e}")


async def get_current_store(request: Request, session: AsyncSession = Depends(get_session)) -> Store:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing session token")
    
    token = auth_header.removeprefix("Bearer ")
    shop = verify_shopify_session_token(token)

    result = await session.execute(select(Store).where(Store.shop_domain == shop))
    store = result.scalars().first()
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return store

def get_current_active_store(current_store: Store = Depends(get_current_store)) -> Store:
    if not current_store.is_active:
        raise HTTPException(status_code=403, detail="Inactive store")
    return current_store

def verify_shopify_oauth_hmac(params: dict) -> None:
    hmac_to_verify = params.get("hmac")
    if not hmac_to_verify:
        raise HTTPException(status_code=403, detail="Missing HMAC parameter")
    
    filtered_params = {key: value for key, value in params.items() if key != "hmac"}
    sorted_params = "&".join(f"{k}={v}" for k, v in sorted(filtered_params.items()))

    computed = hmac_lib.new(
        settings.shopify_api_secret.encode(),
        sorted_params.encode(),
        hashlib.sha256
    ).hexdigest()

    if not secrets.compare_digest(computed, hmac_to_verify):
        raise HTTPException(status_code=403, detail="Invalid HMAC.")

async def verify_shopify_hmac(request: Request):
    shopify_hmac = request.headers.get("X-Shopify-Hmac-Sha256")
    if not shopify_hmac:
        raise HTTPException(status_code=401, detail="Missing HMAC header")
    body = await request.body()
    computed = base64.b64encode(hmac_lib.new(settings.shopify_api_secret.encode(), body, hashlib.sha256).digest()).decode()
    if not hmac_lib.compare_digest(computed, shopify_hmac):
        raise HTTPException(status_code=401, detail="Invalid HMAC")
