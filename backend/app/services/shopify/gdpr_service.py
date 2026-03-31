from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from database import AsyncSessionLocal
from app.models.products import Product
from app.models.stores import Store
from app.models.variants import Variant
from app.models.inventory_history import InventoryHistory
from app.models.order_history import OrderHistory
from app.models.inventory_prediction import InventoryPrediction


async def delete_shop_data(shop: str):
    async with AsyncSessionLocal() as db:
        db: AsyncSession
        result = await db.execute(select(Store).where(Store.shop_domain == shop))
        store = result.scalars().first()

        if not store:
            return {"ok": True}
    
        products_results = await db.execute(select(Product).where(Product.store_id == store.id))
        products = products_results.scalars().all()
        product_ids = [product.id for product in products]

        variant_ids = []
        if product_ids:
            variant_results = await db.execute(select(Variant).where(Variant.product_id.in_(product_ids)))
            variants = variant_results.scalars().all()
            variant_ids = [variant.id for variant in variants]

        if variant_ids:
            await db.execute(delete(InventoryPrediction).where(InventoryPrediction.variant_id.in_(variant_ids)))
            await db.execute(delete(OrderHistory).where(OrderHistory.variant_id.in_(variant_ids)))
            await db.execute(delete(InventoryHistory).where(InventoryHistory.variant_id.in_(variant_ids)))
            await db.execute(delete(Variant).where(Variant.id.in_(variant_ids)))
        if product_ids:
            await db.execute(delete(Product).where(Product.id.in_(product_ids)))
        await db.execute(delete(Store).where(Store.id == store.id))

        await db.commit()
