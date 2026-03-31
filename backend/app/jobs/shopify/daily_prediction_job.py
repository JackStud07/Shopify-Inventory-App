from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from database import AsyncSessionLocal
from app.models.stores import Store
from app.services.shopify.prediction_service import run_predictions_for_shop

scheduler = AsyncIOScheduler()


async def run_nightly_predictions():
    print("[prediction_job] Starting nightly prediction run")
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Store))
        stores = result.scalars().all()

        for store in stores:
            try:
                await run_predictions_for_shop(store.shop_domain, db)
            except Exception as e:
                print(f"[prediction_job] Failed for {store.shop_domain}: {e}")

    print("[prediction_job] Nightly prediction run complete")


def start_scheduler():
    scheduler.add_job(
        run_nightly_predictions,
        trigger=CronTrigger(hour=2, minute=0),
        id="nightly_predictions",
        replace_existing=True,
    )
    scheduler.start()
    print("[prediction_job] Scheduler started")


def stop_scheduler():
    scheduler.shutdown()
    print("[prediction_job] Scheduler stopped")
