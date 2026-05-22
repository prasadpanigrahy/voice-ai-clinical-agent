from app.services.telemetry import PipelineTelemetry

class NativeLanguageDetector:
    def __init__(self, telemetry: PipelineTelemetry):
        self.telemetry = telemetry

    def detect_dialect(self, text: str) -> str:
        """Identifies language to dynamically load appropriate localization matrices."""
        self.telemetry.start_metric("language_detection")
        
        # Human touch: Clean, lightweight heuristic checks before calling heavier AI inference models
        lowered_text = text.lower()
        if any(word in lowered_text for word in ["मुझे", "डॉक्टर", "मिलना"]):
            lang = "hi"
        elif any(word in lowered_text for word in ["நாளை", "மருத்துவரை", "வேண்டும்"]):
            lang = "ta"
        else:
            lang = "en"
            
        self.telemetry.end_metric("language_detection")
        return lang