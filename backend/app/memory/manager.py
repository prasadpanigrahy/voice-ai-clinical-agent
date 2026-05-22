import asyncio
import logging
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.session_memory import SessionMemoryManager
from app.memory.persistent_memory import PersistentMemoryManager

logger = logging.getLogger("MemoryManagerLogger")

class UnifiedMemoryManager:
    """
    Coordinator pattern that unifies transient session cache tracking (Redis)
    and deep historical medical traits (PostgreSQL) into a singular state object.
    """
    def __init__(self, db_session: AsyncSession, redis_client: Redis):
        self.session_layer = SessionMemoryManager(redis_client)
        self.persistent_layer = PersistentMemoryManager(db_session)

    async def gather_complete_context(self, session_id: str, patient_id: int) -> dict:
        """
        Fetches both short-term session state and long-term history concurrently
        using asyncio.gather to shave off critical milliseconds from the pipeline loop.
        """
        try:
            # Execute both indexing lookups concurrently to prevent sequential IO bottlenecks
            session_task = self.session_layer.get_session_context(session_id)
            persistent_task = self.persistent_layer.fetch_patient_profile(patient_id)
            
            session_ctx, patient_profile = await asyncio.gather(session_task, persistent_task)
            
            # Combine profiles into a structured schema for the LLM's system injection context
            return {
                "session_id": session_id,
                "current_session": session_ctx,        # e.g., current intent, pending slot confirmations
                "patient_profile": patient_profile     # e.g., historical appointments, language preference
            }
            
        except Exception as memory_err:
            logger.error(f"[MEMORY CRITICAL] Concurrent state retrieval failed: {str(memory_err)}")
            # Human touch: Graceful fallback layout to ensure the pipeline continues unhindered
            return {
                "session_id": session_id,
                "current_session": {"intent": None, "pending_slots": []},
                "patient_profile": {"patient_id": patient_id, "preferred_language": "en", "history": []}
            }

    async def update_active_intent(self, session_id: str, intent: str, structural_payload: dict = None):
        """
        Updates the volatile short-term session state cache with low overhead.
        """
        context = {
            "intent": intent,
            "payload": structural_payload or {}
        }
        await self.session_layer.update_session_context(session_id, context)
        logger.info(f"[MEMORY STATE] Updated volatile cache for session: {session_id} to intent: {intent}")