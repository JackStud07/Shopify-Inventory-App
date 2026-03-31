from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.products import Product
from app.models.variants import Variant
from app.services.shopify.shopify_client import shopify_graphql
from app.models.stores import Store

async def sync_inventory(shop: str, db: AsyncSession):
    result = await db.execute(select(Store).where(Store.shop_domain == shop))
    store = result.scalars().first()

    cursor = None

    while True:
        after = f'after: "{cursor}",' if cursor else ""
        query = f"""
        {{
          products(first: 250 {after}) {{
            edges {{
              node {{
                id
                title
                totalInventory
                variants(first: 250) {{
                  edges {{
                    node {{
                      id
                      title
                      sku
                      inventoryQuantity
                      inventoryItem {{
                        id
                      }}
                    }}
                  }}
                }}
              }}
            }}
            pageInfo {{
              hasNextPage
              endCursor
            }}
          }}
        }}
        """

        data = await shopify_graphql(shop, query, db)

        for edge in data["data"]["products"]["edges"]:
            product_data = edge["node"]
            shopify_product_id = product_data["id"]

            result = await db.execute(select(Product).where(Product.shopify_product_id == shopify_product_id))
            existing_product = result.scalars().first()

            if existing_product:
                existing_product.total_inventory = product_data["totalInventory"]
                db.add(existing_product)
                product_id = existing_product.id
            else:
                new_product = Product(
                    store_id=store.id,
                    shopify_product_id=shopify_product_id,
                    title=product_data["title"],
                    total_inventory=product_data["totalInventory"]
                )
                db.add(new_product)
                await db.commit()
                await db.refresh(new_product)
                product_id = new_product.id

            for variant_edge in product_data["variants"]["edges"]:
                variant_data = variant_edge["node"]
                shopify_variant_id = variant_data["id"]

                result = await db.execute(select(Variant).where(Variant.shopify_variant_id == shopify_variant_id))
                existing_variant = result.scalars().first()

                if existing_variant:
                    existing_variant.inventory_quantity = variant_data["inventoryQuantity"]
                    existing_variant.sku = variant_data.get("sku")
                    db.add(existing_variant)
                else:
                    new_variant = Variant(
                        shopify_variant_id=shopify_variant_id,
                        inventory_item_id=variant_data["inventoryItem"]["id"].split("/")[-1],
                        product_id=product_id,
                        title=variant_data["title"],
                        sku=variant_data.get("sku"),
                        inventory_quantity=variant_data["inventoryQuantity"]
                    )
                    db.add(new_variant)

        await db.commit()

        page_info = data["data"]["products"]["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    return {"message": f"Inventory synced successfully for {shop}"}
