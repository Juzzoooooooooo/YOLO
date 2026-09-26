"""Shared live hardware services used by API routes and camera workers."""

from app.control.adaptive_controller import AdaptiveTrafficController
from app.core.config import settings
from app.detection.camera_manager import CameraManager
from app.hardware.pico_serial import PicoSerialReader
from app.hardware.signal_output import SignalOutput


signal_output = SignalOutput(
    enabled=settings.HARDWARE_ENABLED and settings.MCP_OUTPUT_ENABLED,
    bus_number=settings.MCP_I2C_BUS,
    first_address=settings.MCP_FIRST_ADDRESS,
    second_address=settings.MCP_SECOND_ADDRESS,
    active_high=settings.MCP_ACTIVE_HIGH,
)

traffic_controller = AdaptiveTrafficController(
    channel_count=10,
    min_green_seconds=settings.SIGNAL_MIN_GREEN,
    max_green_seconds=settings.SIGNAL_MAX_GREEN,
    yellow_seconds=settings.SIGNAL_YELLOW,
    all_red_seconds=settings.SIGNAL_ALL_RED,
    seconds_per_vehicle=settings.ADAPTIVE_SECONDS_PER_VEHICLE,
    camera_stale_seconds=settings.CAMERA_STALE_SECONDS,
    ultrasonic_stale_seconds=settings.ULTRASONIC_STALE_SECONDS,
    output_callback=signal_output.apply,
)

pico_reader = PicoSerialReader(
    callback=lambda channel, distance, present: traffic_controller.update_ultrasonic(
        channel,
        distance,
        present,
    ),
    enabled=settings.PICO_SERIAL_ENABLED,
    port=settings.PICO_SERIAL_PORT,
    baud_rate=settings.PICO_BAUD_RATE,
    presence_threshold_cm=settings.ULTRASONIC_PRESENCE_THRESHOLD_CM,
)

camera_manager = CameraManager(
    demand_callback=lambda lane_id, count, source: traffic_controller.update_camera(
        lane_id,
        count,
        source,
    ),
    remove_callback=lambda lane_id, source: traffic_controller.remove_camera_source(
        lane_id,
        source,
    ),
    max_active=settings.CAMERA_MAX_ACTIVE,
    process_fps=settings.CAMERA_PROCESS_FPS,
)
