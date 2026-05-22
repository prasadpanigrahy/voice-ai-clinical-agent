import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis

from app.api import deps
from app.agent.orchestrator import RealTimePipelineOrchestrator

router = APIRouter()
logger = logging.getLogger("StreamRouteLogger")

@router.websocket("/ws/stream/{session_id}/{patient_id}")
async def handle_voice_stream(
    websocket: WebSocket,
    session_id: str,
    patient_id: int,
    db: AsyncSession = Depends(deps.get_db),
    redis_client: aioredis.Redis = Depends(deps.get_redis)
):
    """
    Handles full-duplex, real-time binary audio streaming exchanges over a persistent WebSocket[cite: 50, 193].
    Consumes binary audio blocks from the client microphone, pipes them into the 
    low-latency orchestration engine, and yields synthesized voice bytes back immediately[cite: 56, 193].
    """
    await websocket.accept()
    logger.info(f"[STREAM INIT] WebSocket connected for session: {session_id}, patient: {patient_id}")
    
    # Initialize the core pipeline orchestrator with transaction handlers [cite: 35, 119]
    orchestrator = RealTimePipelineOrchestrator(db, redis_client)

    try:
        while True:
            # Receive raw binary chunk payload from client mic stream [cite: 56, 193]
            data = await websocket.receive_bytes()
            
            if not data or len(data) == 0:
                continue

            try:
                # Core non-blocking atomic execution step [cite: 56, 65]
                outbound_audio = await orchestrator.process_voice_interaction(
                    session_id=session_id,
                    patient_id=patient_id,
                    incoming_audio=data
                )
                
                # Send back the raw synthesized audio stream buffer [cite: 17, 193]
                await websocket.send_bytes(outbound_audio)
                
            except Exception as pipeline_err:
                # Catch internal pipeline exceptions cleanly so the connection doesn't drop abruptly
                logger.error(f"[PIPELINE ERROR] Failed to process voice frame: {str(pipeline_err)}")
                
                # Human touch: Return an elegant textual fallback notice translated downstream if needed 
                fallback_text = "I'm having trouble processing that request. Could you repeat?" [cite: 238]
                fallback_audio = await orchestrator.tts.synthesize_speech_stream(fallback_text)
                await websocket.send_bytes(fallback_audio)

    except WebSocketDisconnect:
        logger.info(f"[STREAM DISCONNECT] Cleanly terminated active socket session: {session_id}")
    except Exception as socket_err:
        logger.error(f"[SOCKET CRITICAL] Unexpected socket failure context: {str(socket_err)}")
        try:
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        except Exception:
            pass # Socket already dead