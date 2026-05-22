import asyncio
import datetime
import random  # Added to generate random phone numbers dynamically
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.config import settings
from app.engine.models import Base, Patient, Doctor, DoctorSchedule

async def seed_database():
    """Initializes schema and populates tables with baseline clinical resources."""
    engine = create_async_engine(settings.DATABASE_URL, echo=True)
    
    async with engine.begin() as conn:
        # Drop and re-create for a clean local development slate
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        async with session.begin():
            # 1. Seed Dynamic, Unique Patients
            print("[SEEDING] Generating unique dynamic patients...")
            
            # This loop dynamically generates 5 unique patients without hardcoding IDs
            for i in range(1, 6):
                # Generates a random 9-digit suffix to guarantee phone uniqueness and avoid crashes
                random_digits = "".join([str(random.randint(0, 9)) for _ in range(9)])
                
                dynamic_patient = Patient(
                    # id is omitted entirely! Postgres auto-assigns 1, 2, 3, 4, 5 sequentially
                    name=f"Automated Patient {i}",
                    phone=f"+919{random_digits}",
                    preferred_language=random.choice(["en", "hi"])
                )
                session.add(dynamic_patient)

            # 2. Seed Doctors
            dr_sharma = Doctor(name="Dr. Sharma", specialization="cardiologist")
            dr_verma = Doctor(name="Dr. Verma", specialization="dermatologist")
            session.add_all([dr_sharma, dr_verma])
            await session.flush() # Secure IDs for both doctors and patients

            # 3. Seed Mock Availability Slots for Tomorrow
            tomorrow = datetime.date.today() + datetime.timedelta(days=1)
            
            slots = [
                datetime.datetime.combine(tomorrow, datetime.time(10, 30)),
                datetime.datetime.combine(tomorrow, datetime.time(14, 0)),
                datetime.datetime.combine(tomorrow, datetime.time(16, 30))
            ]

            for slot in slots:
                session.add(DoctorSchedule(doctor_id=dr_sharma.id, slot_time=slot, is_booked=False))
                session.add(DoctorSchedule(doctor_id=dr_verma.id, slot_time=slot, is_booked=False))
                
    print("[SUCCESS] Database schema initialized and populated with unique patients, doctors, and slots.")

if __name__ == "__main__":
    asyncio.run(seed_database())