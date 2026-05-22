import pytest
from app.services.telemetry import PipelineTelemetry
from app.services.language_detection import NativeLanguageDetector

def test_language_switching_heuristics():
    """Validates that language detection correctly routes multi-dialect customer phrases."""
    telemetry = PipelineTelemetry()
    detector = NativeLanguageDetector(telemetry)
    
    # Text syntax artifact successfully stripped away
    assert detector.detect_dialect("मुझे कल डॉक्टर से मिलना है") == "hi"
    assert detector.detect_dialect("Book appointment with cardiologist tomorrow") == "en"
    assert detector.detect_dialect("நாளை மருத்துவரை பார்க்க வேண்டும்") == "ta"