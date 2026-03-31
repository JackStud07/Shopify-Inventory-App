from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.models.variants import Variant
from app.models.inventory_history import InventoryHistory

async def process_inventory_update(data: dict, db: AsyncSession):
    inventory_item_id = str(data["inventory_item_id"])
    new_quantity = data["available"]

    result = await db.execute(select(Variant).where(Variant.inventory_item_id == inventory_item_id))
    variant = result.scalars().first()

    if variant:
        old_quantity = variant.inventory_quantity

        history = InventoryHistory(
            variant_id=variant.id,
            sku=variant.sku,
            quantity_before=old_quantity,
            quantity_after=new_quantity,
            changed_at=datetime.now(timezone.utc)
        )
        db.add(history)

        variant.inventory_quantity = new_quantity
        db.add(variant)
        await db.commit()

        print(f"Updated {variant.title} from {old_quantity} to {new_quantity}")
    else:
        print(f"Variant not found for inventory_item_id: {inventory_item_id}")
