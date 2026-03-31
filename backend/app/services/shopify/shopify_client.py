import httpx
import asyncio
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stores import Store
from settings import settings
from app.services.shopify.encryption import decrypt_token


async def get_access_token(shop: str, db: AsyncSession) -> str:
    shop = shop.replace("https://", "").replace("http://", "").rstrip("/")
    result = await db.execute(select(Store).where(Store.shop_domain == shop))
    store = result.scalars().first()
    if not store:
        raise HTTPException(status_code=404, detail="Shop {shop} not connected")
    if not store.access_token:
        raise HTTPException(status_code=403, detail=f"Shop {shop} has not completed Shopify OAuth")
    return decrypt_token(store.access_token)


async def shopify_graphql(shop: str, query: str, db: AsyncSession) -> dict:
    token = await get_access_token(shop, db)
    url = f"https://{shop}/admin/api/{settings.shopify_api_version}/graphql.json"
    headers = {
        "X-Shopify-Access-Token": token,
        "Content-Type": "application/json"
    }
    async with httpx.AsyncClient() as client:
        for attempt in range(3):
            response = await client.post(url, json={"query": query}, headers=headers)
            if response.status_code == 429:
                wait = 2 ** attempt
                await asyncio.sleep(wait)
                continue
            break

    data = response.json()
    if "errors" in data:
        raise HTTPException(status_code=400, detail=f"Shopify API error: {data['errors']}")
    return data
