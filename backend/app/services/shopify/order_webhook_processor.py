from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.variants import Variant
from app.models.order_history import OrderHistory
from app.services.shopify.prediction_service import recalculate_prediction_for_variant


async def process_order_created(data: dict, db: AsyncSession):
    shopify_order_id = str(data["id"])
    ordered_at = datetime.fromisoformat(data["created_at"])

    result = await db.execute(select(OrderHistory).where(OrderHistory.shopify_order_id == shopify_order_id))
    existing = result.scalars().first()
    if existing:
        print(f"[orders] Order {shopify_order_id} already processed, skipping")
        return

    affected_variant_ids = []

    for line_item in data.get("line_items", []):
        shopify_variant_id = line_item.get("variant_id")
        quantity = line_item.get("quantity", 0)

        if not shopify_variant_id or quantity <= 0:
            continue

        shopify_variant_gid = f"gid://shopify/ProductVariant/{shopify_variant_id}"

        result = await db.execute(select(Variant).where(Variant.shopify_variant_id == shopify_variant_gid))
        variant = result.scalars().first()

        if not variant:
            print(f"[orders] No variant found for shopify_variant_id {shopify_variant_gid}, skipping line item")
            continue

        order_record = OrderHistory(
            shopify_order_id=shopify_order_id,
            variant_id=variant.id,
            sku=variant.sku,
            inventory_item_id=variant.inventory_item_id,
            quantity=quantity,
            ordered_at=ordered_at,
        )
        db.add(order_record)
        affected_variant_ids.append(variant.id)

    await db.commit()

    for variant_id in affected_variant_ids:
        await recalculate_prediction_for_variant(variant_id, db)

    print(f"[orders] Processed order {shopify_order_id} — {len(affected_variant_ids)} variants updated")
