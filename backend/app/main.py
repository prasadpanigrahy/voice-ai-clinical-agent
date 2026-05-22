import asyncio
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
# Updated: Explicitly importing all routers including the websocket router
from app.api.routes import stream, appointments, campaigns, websocket
from app.services.campaign_scheduler import BackgroundCampaignScheduler

# Initialize the automated outreach job controller
scheduler_engine = BackgroundCampaignScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages application startup and shutdown events using non-blocking tasks.
    Spins up background queues for campaigns and cleans them up on exit.
    """
    # Uses native asyncio to build the background queue task
    loop_task = asyncio.create_task(
        scheduler_engine.start_polling_loop(interval_seconds=300)
    )
    
    yield  # The server serves requests here
    
    # Clean up and gracefully terminate loop cycles on server close
    await scheduler_engine.stop_polling_loop()
    loop_task.cancel()


# Initialize the core FastAPI Application instance with lifecycle context management
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Production-grade asynchronous real-time Voice AI pipeline engine for managing clinical lifecycles.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure Cross-Origin Resource Sharing (CORS) for frontend integrations
# This configuration allows your terminal test script and frontend layout dashboards to connect smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your explicit frontend domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["Infrastructure Monitoring"])
def health_check():
    """
    Validates baseline system operational statuses.
    Used by orchestrators like Docker/K8s to monitor deployment health.
    """
    return {"status": "running"}

# --- Modular Router Orchestration ---
# Separates streaming web sockets from transactional REST frameworks to maintain strict component boundaries.

# 1. Real-time Audio Stream Full-Duplex pipeline
app.include_router(
    stream.router, 
    tags=["Real-time Full-Duplex Audio Streaming Channels"]
)

# 2. FIXED: Real-time Voice Agent WebSocket pipeline
# Mounted securely under /api/v1 to align perfectly with the frontend network requests
app.include_router(
    websocket.router,
    prefix="/api/v1",
    tags=["Real-time Full-Duplex Audio Streaming Channels"]
)

# 3. Administrative REST Endpoint for Appointment CRUD & Dashboard visibility
app.include_router(
    appointments.router, 
    prefix="/api/v1/appointments", 
    tags=["Clinical Appointments Engine"]
)

# 4. Automation Engine Trigger for Outbound Campaigns
app.include_router(
    campaigns.router, 
    prefix="/api/v1/campaigns", 
    tags=["Outbound Patient Outreach Automation Campaigns"]
)


if __name__ == "__main__":
    # Provides a local standalone execution entry point matching assignment reference commands
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)