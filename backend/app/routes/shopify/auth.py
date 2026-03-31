from fastapi import APIRouter, Depends, Query, Request, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from sqlalchemy import select
import re

from database import get_session
from app.models.stores import Store
from settings import settings
from app.services.api.auth import generate_and_store_state, verify_and_confirm_state, verify_shopify_oauth_hmac
from app.services.shopify.encryption import encrypt_token

router = APIRouter()

@router.get("/install")
async def install(shop: str, db: AsyncSession = Depends(get_session)):
    if not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9\-]*\.myshopify\.com$', shop):
        raise HTTPException(status_code=400, detail="Invalid shop domain")
    state = await generate_and_store_state(shop, db)
    auth_url = (
        f"https://{shop}/admin/oauth/authorize"
        f"?client_id={settings.shopify_api_key}"
        f"&scope={settings.shopify_scopes}"
        f"&redirect_uri={settings.shopify_redirect_url}"
        f"&state={state}"
    )
    return RedirectResponse(auth_url)


@router.get("/callback")
async def callback(code: str, shop: str, request: Request, state: str = Query(...),
                    db: AsyncSession = Depends(get_session)):
    shop = shop.replace("https://", "").replace("http://", "").rstrip("/")

    verify_shopify_oauth_hmac(dict(request.query_params))

    await verify_and_confirm_state(shop, state, db)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"https://{shop}/admin/oauth/access_token",
            json={
                "client_id": settings.shopify_api_key,
                "client_secret": settings.shopify_api_secret,
                "code": code
            }
        )

    access_token = response.json()["access_token"]
    
    result = await db.execute(select(Store).where(Store.shop_domain == shop))
    store = result.scalars().first()
    if store:
        store.access_token = encrypt_token(access_token)
        db.add(store)
    else: 
        store = Store(
            shop_domain = shop,
            access_token = encrypt_token(access_token)
        )
        db.add(store)

    await db.commit()
    return RedirectResponse(f"https://{shop}/admin/apps/{settings.shopify_api_key}")
