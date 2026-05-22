import json
from redis.asyncio import Redis
from app.config import settings

class SessionMemoryManager:
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.ttl = settings.REDIS_TTL

    async def get_session_context(self, session_id: str) -> dict:
        data = await self.redis.get(f"session:{session_id}")
        return json.loads(data) if data else {"intent": None, "pending_slots": []}

    async def update_session_context(self, session_id: str, context: dict):
        await self.redis.setex(
            f"session:{session_id}",
            self.ttl,
            json.dumps(context)
        )