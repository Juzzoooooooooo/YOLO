"""
FastAPI Main Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys

from app.core.config import settings
from app.core.database import init_db
from app.core.live_system import camera_manager, pico_reader, signal_output, traffic_controller
from app.api import intersections, scenarios, simulations, analytics, hardware, detection

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Traffic Control System Simulation for Municipality of Boac",
    debug=settings.DEBUG
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(intersections.router, prefix="/api/intersections", tags=["Intersections"])
app.include_router(scenarios.router, prefix="/api/scenarios", tags=["Scenarios"])
app.include_router(simulations.router, prefix="/api/simulations", tags=["Simulations"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(hardware.router, prefix="/api/hardware", tags=["Hardware"])
app.include_router(detection.router, prefix="/api/detection", tags=["Detection"])


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Demo Mode: {settings.DEMO_MODE}")
    
    # Initialize database
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
    
    # Load sample data if in demo mode
    if settings.DEMO_MODE:
        try:
            from app.core.sample_data import load_sample_data
            load_sample_data()
            logger.info("Sample data loaded")
        except Exception as e:
            logger.error(f"Failed to load sample data: {e}")

    # Initialize fail-safe physical output before adaptive decisions begin.
    output_ready = True
    try:
        signal_output.initialize()
    except Exception as e:
        output_ready = False
        logger.error(f"Physical signal output unavailable: {e}")

    if settings.ADAPTIVE_CONTROLLER_AUTOSTART and output_ready:
        traffic_controller.start()
        logger.info("Adaptive ten-channel controller started")
    elif not output_ready:
        traffic_controller.stop("MCP23017 initialization failed; all signals red")

    pico_reader.start()
    if settings.PICO_SERIAL_ENABLED:
        logger.info(f"Pico telemetry reader started on {settings.PICO_SERIAL_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    camera_manager.stop_all()
    pico_reader.stop()
    traffic_controller.shutdown()
    signal_output.shutdown()
    logger.info("Shutting down application")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "demo_mode": settings.DEMO_MODE
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
