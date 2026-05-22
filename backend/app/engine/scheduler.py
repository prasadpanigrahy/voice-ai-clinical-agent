import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.engine.models import DoctorSchedule, Appointment, Doctor

class AppointmentScheduler:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_availability(self, doctor_specialization: str, requested_date: datetime.date):
        """Finds available slots for a specific type of doctor on a given day."""
        query = select(DoctorSchedule).join(Doctor).where(
            and_(
                Doctor.specialization.ilike(doctor_specialization),
                DoctorSchedule.slot_time >= datetime.datetime.combine(requested_date, datetime.time.min),
                DoctorSchedule.slot_time <= datetime.datetime.combine(requested_date, datetime.time.max),
                DoctorSchedule.is_booked == False
            )
        )
        result = await self.db.execute(query)
        schedules = result.scalars().all()
        return [s.slot_time.strftime("%I:%M %p") for s in schedules]

    async def book_appointment(self, patient_id: int, doctor_specialization: str, requested_time: datetime.datetime):
        """Books a specific slot while preventing past bookings and double bookings."""
        # 1. Validation: Prevent booking past times
        if requested_time < datetime.datetime.now():
            return {"status": "error", "message": "Cannot book appointments in past times."}

        # 2. Find the relevant doctor and open slot
        query = select(DoctorSchedule).join(Doctor).where(
            and_(
                Doctor.specialization.ilike(doctor_specialization),
                DoctorSchedule.slot_time == requested_time,
                DoctorSchedule.is_booked == False
            )
        )
        result = await self.db.execute(query)
        schedule_slot = result.scalars().first()

        if not schedule_slot:
            # Slot unavailable -> Fetch alternative suggestions automatically
            alternatives = await self.check_availability(doctor_specialization, requested_time.date())
            return {
                "status": "conflict", 
                "message": "Requested slot is unavailable or double-booked.",
                "alternatives": alternatives[:3]
            }

        # 3. Commit Booking Atomically
        schedule_slot.is_booked = True
        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=schedule_slot.doctor_id,
            appointment_time=requested_time,
            status="confirmed"
        )
        self.db.add(new_appointment)
        await self.db.flush()
        
        return {
            "status": "success", 
            "appointment_id": new_appointment.id, 
            "time": requested_time.strftime("%I:%M %p")
        }

    async def cancel_appointment(self, appointment_id: int):
        """Cancels an existing appointment and re-opens the doctor's time slot."""
        query = select(Appointment).where(Appointment.id == appointment_id)
        result = await self.db.execute(query)
        appointment = result.scalars().first()

        if not appointment or appointment.status == "cancelled":
            return {"status": "error", "message": "Appointment record not found or already cancelled."}

        appointment.status = "cancelled"
        
        # Free up the doctor's schedule slot
        sched_query = select(DoctorSchedule).where(
            and_(
                DoctorSchedule.doctor_id == appointment.doctor_id,
                DoctorSchedule.slot_time == appointment.appointment_time
            )
        )
        sched_result = await self.db.execute(sched_query)
        slot = sched_result.scalars().first()
        if slot:
            slot.is_booked = False

        return {"status": "success", "message": "Appointment cancelled successfully."}