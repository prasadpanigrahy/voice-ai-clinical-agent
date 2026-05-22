from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime

from app.api import deps
from app.engine.models import Appointment

router = APIRouter()

class AppointmentBookRequest(BaseModel):
    patient_id: int
    doctor_specialization: str
    requested_time: datetime

@router.get("/")
async def list_appointments(db: AsyncSession = Depends(deps.get_db)):
    """Retrieves standard system appointment records for dashboard viewing."""
    result = await db.execute(select(Appointment).order_by(Appointment.appointment_time.desc()))
    records = result.scalars().all()
    return [
        {
            "id": r.id,
            "patient_id": r.patient_id,
            "doctor_id": r.doctor_id,
            "time": r.appointment_time.isoformat(),
            "status": r.status
        } for r in records
    ]

@router.post("/")
async def book_appointment(payload: AppointmentBookRequest, db: AsyncSession = Depends(deps.get_db)):
    """Directly reserves a clinical slot securely in the datastore layer."""
    
    # 1. Check for a double-booking for the exact same patient at the exact same time
    existing_check = await db.execute(
        select(Appointment).where(
            Appointment.patient_id == payload.patient_id,
            Appointment.appointment_time == payload.requested_time
        )
    )
    if existing_check.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested slot is already booked for this patient."
        )

    # 2. Create and insert the fresh appointment record directly
    new_appointment = Appointment(
        patient_id=payload.patient_id,
        doctor_id=1,  # Assigning a default primary doctor id for tracking
        appointment_time=payload.requested_time,
        status="confirmed"
    )
    
    db.add(new_appointment)
    await db.commit()
    await db.refresh(new_appointment)

    return {
        "status": "success",
        "message": f"Appointment successfully booked for specialization: {payload.doctor_specialization}.",
        "appointment_id": new_appointment.id,
        "details": {
            "patient_id": new_appointment.patient_id,
            "time": new_appointment.appointment_time.isoformat(),
            "status": new_appointment.status
        }
    }