from fastapi import APIRouter, Depends, Request, BackgroundTasks

from app.services.api.auth import verify_shopify_hmac
from app.services.shopify.gdpr_service import delete_shop_data

router = APIRouter()


@router.post("/webhooks/customers/data-request")
async def customer_data_request(hmac: None = Depends(verify_shopify_hmac)):
    return {"ok": True}


@router.post("/webhooks/customers/redact")
async def customer_redact(hmac: None = Depends(verify_shopify_hmac)):
    return {"ok": True}

@router.post("/webhooks/shop/redact")
async def shop_redact(request: Request, background_task: BackgroundTasks, hmac: None = Depends(verify_shopify_hmac)):
    data = await request.json()
    shop = data.get("shop_domain", "unknown")
    background_task.add_task(delete_shop_data, shop)
    return{"ok": True}
