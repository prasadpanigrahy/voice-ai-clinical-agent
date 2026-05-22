import time
from app.services.speech_to_text import LowLatencySTT
from app.services.language_detection import NativeLanguageDetector
from app.agent.reasoning import AgentReasoningEngine
from app.agent.tools import AgentTools
from app.services.text_to_speech import LowLatencyTTS
from app.memory.session_memory import SessionMemoryManager
from app.memory.persistent_memory import PersistentMemoryManager
from app.services.telemetry import PipelineTelemetry

class RealTimePipelineOrchestrator:
    def __init__(self, db, redis_client):
        self.telemetry = PipelineTelemetry()
        self.stt = LowLatencySTT(self.telemetry)
        self.lang_detector = NativeLanguageDetector(self.telemetry)
        self.reasoning = AgentReasoningEngine(self.telemetry)
        self.tts = LowLatencyTTS(self.telemetry)
        
        self.session_mem = SessionMemoryManager(redis_client)
        self.persist_mem = PersistentMemoryManager(db)

    async def process_voice_interaction(self, session_id: str, patient_id: int, incoming_audio: bytes) -> bytes:
        """Executes the complete real-time conversational pipeline while managing latency profiles."""
        start_time = time.perf_counter()

        # 1. Speech to Text Conversion
        user_text = await self.stt.transcribe_audio_stream(incoming_audio)

        # 2. Extract Contextual Parameters
        language = self.lang_detector.detect_dialect(user_text)
        session_ctx = await self.session_mem.get_session_context(session_id)
        patient_ctx = await self.persist_mem.fetch_patient_profile(patient_id)
        
        combined_memory = {"session": session_ctx, "patient": patient_ctx}

        # 3. Agent Execution Logic Lifecycle
        decision = await self.reason_over_pipeline(user_text, language, combined_memory)

        # 4. Synthesize Voice Asset Back
        audio_response = await self.tts.synthesize_speech_stream(decision["spoken_fallback"])

        # Log Metrics
        total_latency = (time.perf_counter() - start_time) * 1000
        self.telemetry.log_total_roundtrip(total_latency)

        return audio_response

    async def reason_over_pipeline(self, text: str, language: str, memory: dict) -> dict:
        return await self.reasoning.reason_over_text(text, language, memory)