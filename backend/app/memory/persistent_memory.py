from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.engine.models import Patient, Appointment

class PersistentMemoryManager:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def fetch_patient_profile(self, patient_id: int) -> dict:
        """Loads permanent patient traits, language selections, and old logs."""
        patient_query = select(Patient).where(Patient.id == patient_id)
        patient_res = await self.db.execute(patient_query)
        patient = patient_res.scalars().first()

        if not patient:
            return {}

        appt_query = select(Appointment).where(Appointment.patient_id == patient_id).order_by(Appointment.appointment_time.desc())
        appt_res = await self.db.execute(appt_query)
        past_appointments = appt_res.scalars().all()

        return {
            "patient_id": patient.id,
            "name": patient.name,
            "preferred_language": patient.preferred_language,
            "history": [{"date": a.appointment_time.strftime("%Y-%m-%d"), "status": a.status} for a in past_appointments]
        }