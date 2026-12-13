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
from app.api.auth import router as auth_router, ensure_admin_exists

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
app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Demo Mode: {settings.DEMO_MODE}")
    
    # Initialize database
    try:
        init_db()
        ensure_admin_exists()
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
    # When HARDWARE_ENABLED is False (simulation / demo mode) signal_output.initialize()
    # is a no-op and will not raise, so output_ready stays True and the adaptive
    # controller still runs — it just drives the in-memory signal state rather than
    # physical GPIO pins. This is intentional: the controller's demand-scoring and
    # phase sequencing are exercised even without attached hardware.

    # Apply any MCP23017 config saved in the database, overriding the .env defaults.
    try:
        from app.core.hardware_config_store import get_mcp_config, get_pico_config, get_timing_config
        mcp_cfg = get_mcp_config(settings)
        signal_output.reconfigure(
            enabled=mcp_cfg["enabled"],
            bus_number=mcp_cfg["bus_number"],
            first_address=mcp_cfg["first_address"],
            second_address=mcp_cfg["second_address"],
            active_high=mcp_cfg["active_high"],
        )
        logger.info(
            "MCP23017 config restored from database: enabled=%s bus=%s 0x%02X/0x%02X active_high=%s",
            mcp_cfg["enabled"], mcp_cfg["bus_number"],
            mcp_cfg["first_address"], mcp_cfg["second_address"],
            mcp_cfg["active_high"],
        )
        pico_cfg = get_pico_config(settings)
        pico_reader.reconfigure(
            enabled=pico_cfg["enabled"],
            port=pico_cfg["port"],
            baud_rate=pico_cfg["baud_rate"],
            presence_threshold_cm=pico_cfg["presence_threshold_cm"],
        )
        logger.info(
            "Pico serial config restored from database: enabled=%s port=%s baud=%s",
            pico_cfg["enabled"], pico_cfg["port"], pico_cfg["baud_rate"],
        )
        timing_cfg = get_timing_config(settings)
        traffic_controller.min_green_seconds = float(timing_cfg["min_green"])
        traffic_controller.max_green_seconds = float(timing_cfg["max_green"])
        traffic_controller.yellow_seconds = float(timing_cfg["yellow"])
        traffic_controller.all_red_seconds = float(timing_cfg["all_red"])
        traffic_controller.seconds_per_vehicle = float(timing_cfg["seconds_per_vehicle"])
        traffic_controller.camera_stale_seconds = float(timing_cfg["camera_stale_seconds"])
        traffic_controller.ultrasonic_stale_seconds = float(timing_cfg["ultrasonic_stale_seconds"])
        logger.info(
            "Signal timing restored from database: green=%s-%ss yellow=%ss all_red=%ss spv=%ss",
            timing_cfg["min_green"], timing_cfg["max_green"],
            timing_cfg["yellow"], timing_cfg["all_red"],
            timing_cfg["seconds_per_vehicle"],
        )
    except Exception as e:
        logger.warning(f"Could not restore hardware config from database, using .env defaults: {e}")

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

    # Restore camera-to-lane assignments saved before the last shutdown.
    restored = camera_manager.restore_assignments()
    if restored:
        logger.info(f"Restored {restored} saved camera assignment(s)")

    # Probe only real capture devices — V4L2 on Linux creates metadata nodes
    # (e.g. /dev/video1, /dev/video3) that are NOT cameras. Probing all 32
    # indexes used to pick up /dev/video22 and similar ghost nodes and assign
    # them real lane IDs. probe_real_camera_indexes() opens each index 0-7,
    # reads one frame, and returns only the ones that actually deliver frames.
    def _auto_start_cameras() -> None:
        from app.detection.camera_manager import CameraManager

        real_indexes = CameraManager.probe_real_camera_indexes()
        logger.info("Camera probe found real capture indexes: %s", real_indexes)

        for camera_index in real_indexes:
            # restore_assignments() already completed before this thread
            # started, so any index it registered is already in _workers.
            if camera_manager.get_worker(camera_index) is not None:
                continue  # already restored from a saved assignment

            if camera_manager.status()["active_count"] >= settings.CAMERA_MAX_ACTIVE:
                break

            # Compute lane_id inside the manager's own lock via a fresh
            # active_count read — prevents two cameras racing to lane 1.
            with camera_manager._lock:
                lane_id = (
                    sum(1 for w in camera_manager._workers.values() if w.running) + 1
                )
                if lane_id > 8:
                    break

            try:
                camera_manager.start(camera_index, lane_id)
                worker = camera_manager.get_worker(camera_index)
                if worker and worker.running:
                    camera_manager.persist_assignment(camera_index, lane_id)
                    logger.info(f"Auto-started camera {camera_index} → lane {lane_id}")
                else:
                    camera_manager.stop(camera_index)
            except Exception as exc:
                logger.debug("Auto-start skipped camera %d: %s", camera_index, exc)

    # restore_assignments() above is synchronous and fully done before we
    # launch this thread, so there is no race between restore and auto-start.
    import threading
    threading.Thread(target=_auto_start_cameras, name="camera-auto-start", daemon=True).start()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    # stop_all() saves every active camera assignment to the database before
    # stopping the workers, so restore_assignments() on the next startup can
    # bring them all back automatically.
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
