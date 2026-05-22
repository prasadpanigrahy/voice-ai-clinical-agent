import pytest
import time
import asyncio
from unittest.mock import MagicMock
from app.agent.orchestrator import RealTimePipelineOrchestrator

class MockAsyncSession:
    async def execute(self, *args, **kwargs):
        # Stub the structural results layer with a fallback patient state
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = MagicMock(id=1, name="Prasad", preferred_language="en")
        mock_result.scalars.return_value.all.return_value = []
        return mock_result
        
    async def flush(self): 
        pass

class MockRedis:
    async def get(self, key): 
        return None
    async def setex(self, key, ttl, val): 
        pass

@pytest.mark.asyncio
async def test_pipeline_latency_compliance():
    """Asserts that the system handles end-to-end processing within the required limit."""
    orchestrator = RealTimePipelineOrchestrator(db=MockAsyncSession(), redis_client=MockRedis())
    
    dummy_audio = b"\x00\x11\x22\x33_test_chunk"
    
    start = time.perf_counter()
    _ = await orchestrator.process_voice_interaction(
        session_id="test_session_123",
        patient_id=1,
        incoming_audio=dummy_audio
    )
    duration_ms = (time.perf_counter() - start) * 1000
    
    print(f"\n[BENCHMARK] Audited execution length: {duration_ms:.2f} ms")
    assert duration_ms < 450, f"Target latency violation: {duration_ms} ms exceeds 450 ms limit!"