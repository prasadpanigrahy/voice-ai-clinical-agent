import pytest
import datetime
from unittest.mock import AsyncMock, MagicMock
from app.engine.scheduler import AppointmentScheduler
from app.engine.models import DoctorSchedule, Appointment

@pytest.mark.asyncio
async def test_prevent_past_bookings():
    """Asserts that requests for appointments in the past are rejected gracefully."""
    mock_db = AsyncMock()
    scheduler = AppointmentScheduler(mock_db)
    
    past_time = datetime.datetime.now() - datetime.timedelta(hours=2)
    result = await scheduler.book_appointment(patient_id=1, doctor_specialization="cardiologist", requested_time=past_time)
    
    assert result["status"] == "error"
    assert "Cannot book appointments in past times" in result["message"]

@pytest.mark.asyncio
async def test_conflict_detection_and_alternatives():
    """Asserts that unavailable slots trigger alternative availability options."""
    # Instantiating a structured nested result matrix to intercept method chaining
    mock_result_set = MagicMock()
    mock_result_set.scalars.return_value.first.return_value = None
    
    mock_schedule_1 = MagicMock()
    mock_schedule_1.slot_time = datetime.datetime.now() + datetime.timedelta(days=1, hours=2)
    mock_result_set.scalars.return_value.all.return_value = [mock_schedule_1]
    
    mock_db = AsyncMock()
    # Explicitly forcing the database coroutine call resolution to yield our mock matrix
    mock_db.execute.return_value = mock_result_set
    
    scheduler = AppointmentScheduler(mock_db)
    target_time = datetime.datetime.now() + datetime.timedelta(days=1)
    
    result = await scheduler.book_appointment(patient_id=1, doctor_specialization="cardiologist", requested_time=target_time)
    
    assert result["status"] == "conflict"
    assert "alternatives" in result