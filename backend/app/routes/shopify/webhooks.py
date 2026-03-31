from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from app.services.shopify.shopify_client import shopify_graphql
from app.services.shopify.inventory_webhook_processor import process_inventory_update
from app.services.shopify.order_webhook_processor import process_order_created
from settings import settings
from app.models.stores import Store
from app.services.api.auth import get_current_active_store, verify_shopify_hmac
from run import limiter

router = APIRouter()

@router.post("/webhooks/inventory-update")
async def inventory_webhook(request: Request, db: AsyncSession = Depends(get_session), hmac_check: None = Depends(verify_shopify_hmac)):
    data = await request.json()
    await process_inventory_update(data, db)
    return {"ok": True}

@router.post("/webhooks/orders-created")
async def orders_webhook(request: Request, db: AsyncSession = Depends(get_session), hmac_check: None = Depends(verify_shopify_hmac)):
    data = await request.json()
    await process_order_created(data, db)
    return {"ok": True}


@router.post("/register-orders-webhook")
@limiter.limit("5/day")
async def register_orders_webhook(request: Request, store: Store = Depends(get_current_active_store), db: AsyncSession = Depends(get_session)):
    mutation = f"""
    mutation {{
      webhookSubscriptionCreate(
        topic: ORDERS_CREATE
        webhookSubscription: {{
          format: JSON
          callbackUrl: "{settings.shopify_webhook_callback_url}/webhooks/orders-created"
        }}
      ) {{
        userErrors {{
          field
          message
        }}
        webhookSubscription {{
          id
        }}
      }}
    }}
    """
    return await shopify_graphql(store.shop_domain, mutation, db)


@router.post("/register-inventory-webhook")
@limiter.limit("5/day")
async def register_inventory_webhook(request: Request, store: Store = Depends(get_current_active_store), db: AsyncSession = Depends(get_session)):
    mutation = f"""
    mutation {{
      webhookSubscriptionCreate(
        topic: INVENTORY_LEVELS_UPDATE
        webhookSubscription: {{
          format: JSON
          callbackUrl: "{settings.shopify_webhook_callback_url}/webhooks/inventory-update"
        }}
      ) {{
        userErrors {{
          field
          message
        }}
        webhookSubscription {{
          id
        }}
      }}
    }}
    """
    return await shopify_graphql(store.shop_domain, mutation, db)

@router.get("/list-webhooks")
async def list_webhooks(store: Store = Depends(get_current_active_store), db: AsyncSession = Depends(get_session)):
    query = """
    {
      webhookSubscriptions(first: 10) {
        edges {
          node {
            id
            topic
            endpoint {
              __typename
              ... on WebhookHttpEndpoint {
                callbackUrl
              }
            }
          }
        }
      }
    }
    """
    return await shopify_graphql(store.shop_domain, query, db)

@router.delete("/delete-webhook")
async def delete_webhook(webhook_id: str,
                          store: Store = Depends(get_current_active_store),
                          db: AsyncSession = Depends(get_session)):
    mutation = f"""
    mutation {{
      webhookSubscriptionDelete(id: "{webhook_id}") {{
        userErrors {{
          field
          message
        }}
        deletedWebhookSubscriptionId
      }}
    }}
    """
    return await shopify_graphql(store.shop_domain, mutation, db)
