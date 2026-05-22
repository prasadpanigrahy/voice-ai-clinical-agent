import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TelemetryLogger")

class PipelineTelemetry:
    def __init__(self):
        self.timings = {}

    def start_metric(self, phase: str):
        self.timings[phase] = time.perf_counter()

    def end_metric(self, phase: str):
        if phase in self.timings:
            duration_ms = (time.perf_counter() - self.timings[phase]) * 1000
            logger.info(f"[LATENCY METRIC] Phase '{phase}' completed in {duration_ms:.2f} ms")
            return duration_ms
        return 0.0

    def log_total_roundtrip(self, total_ms: float):
        if total_ms < 450:
            logger.info(f"[PERFORMANCE OK] Total Latency: {total_ms:.2f} ms (Target achieved)")
        else:
            logger.warning(f"[PERFORMANCE ALERT] Total Latency breached limit: {total_ms:.2f} ms")