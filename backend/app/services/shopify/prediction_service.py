from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from app.models.variants import Variant
from app.models.products import Product
from app.models.stores import Store
from app.models.order_history import OrderHistory
from app.models.inventory_prediction import InventoryPrediction
from app.services.shopify.shopify_client import shopify_graphql

LOOKBACK_DAYS = 365
LOW_STOCK_WARNING_DAYS = 14


async def get_variant_prediction(variant: Variant, db: AsyncSession) -> InventoryPrediction:
    now = datetime.now(timezone.utc)

    result = await db.execute(select(OrderHistory.ordered_at, OrderHistory.quantity)
                                   .where(OrderHistory.variant_id == variant.id)
                                   .order_by(OrderHistory.ordered_at))
    rows = result.all()
    if not rows:
        return InventoryPrediction(
            variant_id=variant.id,
            sku=variant.sku,
            current_stock=variant.inventory_quantity,
            daily_sales_rate=0.0,
            days_of_stock_remaining=None,
            stockout_date=None,
            low_stock_warning=False,
            last_predicted_at=now
        )
    
    series = pd.Series({row.ordered_at: row.quantity for row in rows})
    series.index = pd.to_datetime(series.index)
    series = series.resample("D").sum()
    series = series.asfreq("D", fill_value=0)

    mean = series.mean()
    std = series.std()
    series = series.clip(lower=mean - 2*std, upper=mean + 2*std)

    num_days = len(series)
    total_sales = series.sum()

    if num_days < 14 or total_sales < 10:
        daily_rate = total_sales/num_days if num_days > 0 else 0
        days_remaining = variant.inventory_quantity / daily_rate if daily_rate > 0 else None
        stockout_date = now + timedelta(days=days_remaining) if days_remaining and days_remaining > 0 else None

        return InventoryPrediction(
            variant_id=variant.id,
            sku=variant.sku,
            current_stock=variant.inventory_quantity,
            daily_sales_rate=round(float(daily_rate), 2),
            days_of_stock_remaining=round(days_remaining, 1) if days_remaining else None,
            stockout_date=stockout_date,
            low_stock_warning=days_remaining <= LOW_STOCK_WARNING_DAYS if days_remaining else False,
            last_predicted_at=now
        )
    
    if num_days < 30:
        trend = "add"
        seasonal = None
        seasonal_periods = None
    else:
        trend = "add"
        seasonal = "add"
        seasonal_periods = 7

    model = ExponentialSmoothing(series, trend=trend, seasonal=seasonal, seasonal_periods=seasonal_periods)
    fit = model.fit()
    forecast = fit.forecast(365).clip(lower=0)

    cumulative = forecast.cumsum()
    stockout_days = cumulative[cumulative >= variant.inventory_quantity]

    if len(stockout_days) == 0:
        stockout_date = None
        days_remaining = None
    else:
        stockout_date = stockout_days.index[0].to_pydatetime()
        days_remaining = (stockout_days.index[0] - pd.Timestamp.now()).days

    daily_rate = float(series.mean())

    return InventoryPrediction(
        variant_id=variant.id,
        sku=variant.sku,
        current_stock=variant.inventory_quantity,
        daily_sales_rate=round(daily_rate, 4),
        days_of_stock_remaining=round(days_remaining, 1) if days_remaining else None,
        stockout_date=stockout_date,
        low_stock_warning=float(days_remaining) <= LOW_STOCK_WARNING_DAYS if days_remaining is not None else False,
        last_predicted_at=now
    )


async def upsert_prediction(prediction: InventoryPrediction, db: AsyncSession):
    existing = await db.execute(select(InventoryPrediction).where(InventoryPrediction.variant_id == prediction.variant_id))
    existing_prediction = existing.scalars().first()

    if existing_prediction:
        existing_prediction.current_stock = prediction.current_stock
        existing_prediction.daily_sales_rate = prediction.daily_sales_rate
        existing_prediction.days_of_stock_remaining = prediction.days_of_stock_remaining
        existing_prediction.stockout_date = prediction.stockout_date
        existing_prediction.low_stock_warning = prediction.low_stock_warning
        existing_prediction.last_predicted_at = prediction.last_predicted_at
        existing_prediction.sku = prediction.sku
        db.add(existing_prediction)
    else:
        db.add(prediction)

    await db.commit()


async def recalculate_prediction_for_variant(variant_id: int, db: AsyncSession):
    result = await db.execute(select(Variant).where(Variant.id == variant_id))
    variant = result.scalars().first()

    if not variant:
        print(f"[predictions] Variant {variant_id} not found, skipping")
        return

    prediction = await get_variant_prediction(variant, db)
    await upsert_prediction(prediction, db)
    print(f"[predictions] Recalculated variant {variant_id} ({variant.sku})")


async def run_predictions_for_shop(shop: str, db: AsyncSession):
    result = await db.execute(select(Variant).join(Product).join(Store).where(Store.shop_domain == shop))
    variants = result.scalars().all()

    for variant in variants:
        prediction = await get_variant_prediction(variant, db)
        await upsert_prediction(prediction, db)

    print(f"[predictions] Full recalculation done for {shop} — {len(variants)} variants processed")


async def fetch_and_backfill_orders(shop: str, db: AsyncSession):
    lookback_date = (datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    cursor = None

    while True:
        after = f'after: "{cursor}",' if cursor else ""
        query = f"""
        {{
          orders(
            first: 250
            {after}
            query: "created_at:>={lookback_date} financial_status:paid"
          ) {{
            edges {{
              node {{
                id
                createdAt
                lineItems(first: 50) {{
                  edges {{
                    node {{
                      quantity
                      variant {{
                        inventoryItem {{
                          id
                        }}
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
        orders_data = data["data"]["orders"]

        for edge in orders_data["edges"]:
            order = edge["node"]
            shopify_order_id = str(order["id"])
            ordered_at = datetime.fromisoformat(order["createdAt"])

            existing = await db.execute(
                select(OrderHistory).where(OrderHistory.shopify_order_id == shopify_order_id)
            )
            if existing.scalars().first():
                continue

            for line_edge in order["lineItems"]["edges"]:
                line = line_edge["node"]
                variant = line.get("variant")
                if not variant:
                    continue
                inventory_item = variant.get("inventoryItem")
                if not inventory_item:
                    continue

                raw_id = inventory_item["id"].split("/")[-1]

                variant_result = await db.execute(
                    select(Variant).where(Variant.inventory_item_id == raw_id)
                )
                db_variant = variant_result.scalars().first()
                if not db_variant:
                    continue

                db.add(OrderHistory(
                    shopify_order_id=shopify_order_id,
                    variant_id=db_variant.id,
                    sku=db_variant.sku,
                    inventory_item_id=raw_id,
                    quantity=line["quantity"],
                    ordered_at=ordered_at,
                ))

        await db.commit()

        page_info = orders_data["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    print(f"[predictions] Backfill complete for {shop}")
    await run_predictions_for_shop(shop, db)
