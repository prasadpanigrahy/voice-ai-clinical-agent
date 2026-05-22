import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis

from app.api.deps import get_db, get_redis
from app.engine.models import Patient
from app.agent.orchestrator import RealTimePipelineOrchestrator
from sqlalchemy import select

logger = logging.getLogger("CampaignRouteLogger")
router = APIRouter()

async def execute_outbound_call_task(patient_id: int, campaign_type: str, db: AsyncSession, redis: aioredis.Redis):
    """Simulates initiating an automated outbound voice dialer connection."""
    async with db.begin():
        result = await db.execute(select(Patient).where(Patient.id == patient_id))
        patient = result.scalars().first()
        
    if not patient:
        logger.error(f"[CAMPAIGN] Patient with ID {patient_id} not found.")
        return

    orchestrator = RealTimePipelineOrchestrator(db, redis)
    session_id = f"campaign_{campaign_type}_{patient_id}"
    
    await orchestrator.session_mem.update_session_context(session_id, {
        "intent": "outbound_reminder",
        "campaign": campaign_type,
        "patient_name": patient.name
    })
    
    print(f"[OUTBOUND CALL] Dialing {patient.name} ({patient.phone}) for {campaign_type}...")

@router.post("/trigger")
async def trigger_campaign_manually(
    patient_id: int, 
    campaign_type: str, 
    db: AsyncSession = Depends(get_db), 
    redis: aioredis.Redis = Depends(get_redis)
):
    """Allows manual API invocation to enqueue an outbound call task."""
    await execute_outbound_call_task(patient_id, campaign_type, db, redis)
    return {"status": "enqueued", "message": "Outbound reminder campaign initiated."}