import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis

from app.config import settings
from app.api.deps import AsyncSessionLocal
from app.api.routes.campaigns import execute_outbound_call_task
from app.engine.models import Patient
from sqlalchemy import select

logger = logging.getLogger("CampaignSchedulerLogger")

class BackgroundCampaignScheduler:
    def __init__(self):
        self.is_running = False

    async def start_polling_loop(self, interval_seconds: int = 60):
        self.is_running = True
        logger.info(f"[CAMPAIGN ENGINE] Outbound job scheduler started with a pooling interval of {interval_seconds}s.")
        
        while self.is_running:
            try:
                await self.process_pending_campaign_batch()
            except Exception as loop_err:
                logger.error(f"[CAMPAIGN ERROR] Exception occurred in background campaign loop: {str(loop_err)}")
            
            await asyncio.sleep(interval_seconds)

    async def stop_polling_loop(self):
        self.is_running = False
        logger.info("[CAMPAIGN ENGINE] Outbound job scheduler shut down safely.")

    async def process_pending_campaign_batch(self):
        """Queries the datastore and schedules automated voice streams asynchronously."""
        redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
        redis_client = await aioredis.from_url(redis_url, decode_responses=True)
        
        try:
            # 1. Fetch data with a quick standalone session context
            async with AsyncSessionLocal() as startup_db:
                query = select(Patient).limit(5)
                result = await startup_db.execute(query)
                patients = result.scalars().all()
            
            if not patients:
                return
            
            # 2. Re-map concurrent workers using completely separate database session instances
            tasks = []
            for patient in patients:
                task_session = AsyncSessionLocal()
                tasks.append(
                    self.run_isolated_call_task(patient.id, task_session, redis_client)
                )
            
            if tasks:
                logger.info(f"[CAMPAIGN POOL] Concurrently launching {len(tasks)} outbound automated calls...")
                await asyncio.gather(*tasks)
                
        finally:
            await redis_client.close()

    async def run_isolated_call_task(self, patient_id: int, db: AsyncSession, redis_client):
        """Ensures task sessions close and check back into the pool explicitly after completion."""
        try:
            await execute_outbound_call_task(
                patient_id=patient_id,
                campaign_type="reminder",
                db=db,
                redis=redis_client
            )
        finally:
            await db.close()