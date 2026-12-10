"""Hardware inventory, sensor telemetry, and adaptive-controller endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.live_system import (
    camera_manager,
    pico_reader,
    signal_output,
    traffic_controller,
)


router = APIRouter()


class UltrasonicReading(BaseModel):
    channel: int = Field(ge=1, le=8)
    distance_cm: Optional[float] = Field(default=None, ge=0)
    present: Optional[bool] = None


class UltrasonicPayload(BaseModel):
    sensors: list[UltrasonicReading] = Field(min_length=1, max_length=8)


def _mcp_pin_names(channel_number: int) -> str:
    local_light = channel_number if channel_number <= 4 else channel_number - 4
    output_start = (local_light - 1) * 3
    output_names = []
    for output in range(output_start, output_start + 3):
        bank = "A" if output < 8 else "B"
        pin = output if output < 8 else output - 8
        output_names.append(f"GP{bank}{pin}")
    return " / ".join(output_names)


def _component_inventory(controller: dict, cameras: dict, pico: dict, output: dict) -> list[dict]:
    ultrasonic_live = any(
        channel["ultrasonic_fresh"] for channel in controller["channels"]
    )
    return [
        {
            "id": "main-controller",
            "name": "Raspberry Pi 4 Model B",
            "role": "Main controller and web server",
            "quantity": 1,
            "interface": "I2C, USB and localhost",
            "status": "online",
            "detail": "Runs traffic logic, the API, YOLO processing and the dashboard.",
        },
        {
            "id": "sensor-controller",
            "name": "Raspberry Pi Pico / Pico 2",
            "role": "Ultrasonic sensor controller",
            "quantity": 1,
            "interface": f"USB serial at {pico['port']}",
            "status": "online" if pico["connected"] else "configured",
            "detail": "Polls ten HC-SR04 sensors sequentially and reports stop-line presence.",
        },
        {
            "id": "gpio-expanders",
            "name": "MCP23017 GPIO Expanders",
            "role": "Traffic-light outputs",
            "quantity": 2,
            "interface": "I2C at 0x20 and 0x21",
            "status": "online" if output["connected"] else "configured",
            "detail": "Twenty-four outputs are assigned to eight signal modules; eight outputs remain spare.",
        },
        {
            "id": "ultrasonic-sensors",
            "name": "HC-SR04 Ultrasonic Sensors",
            "role": "Stop-line presence and camera fallback",
            "quantity": 8,
            "interface": "Pico GPIO GP2-GP17",
            "status": "online" if ultrasonic_live else "awaiting_telemetry",
            "detail": "Confirms waiting vehicles, green extension and lane-clear events.",
        },
        {
            "id": "traffic-lights",
            "name": "3-color Traffic Light Modules",
            "role": "Centrally coordinated signal heads",
            "quantity": 8,
            "interface": "24 MCP23017 output channels",
            "status": "online" if output["connected"] else "virtual",
            "detail": "The controller enforces green, yellow and all-red transitions across all channels.",
        },
        {
            "id": "webcams",
            "name": "USB Webcams",
            "role": "Lane vehicle count and queue demand",
            "quantity": None,
            "interface": "Powered USB hub camera indices 0-7",
            "status": "online" if cameras["active_count"] else "configured",
            "detail": f"{cameras['active_count']} persistent camera worker(s) currently active.",
        },
        {
            "id": "usb-hub",
            "name": "8-Port Powered USB Hub",
            "role": "Webcam connectivity and power",
            "quantity": 1,
            "interface": "USB to Raspberry Pi 4",
            "status": "configured",
            "detail": "Uses its own supply to avoid loading the Raspberry Pi USB rail.",
        },
        {
            "id": "power",
            "name": "Dedicated Power Supplies",
            "role": "Pi 4 and USB hub power",
            "quantity": 2,
            "interface": "Separate regulated supplies",
            "status": "configured",
            "detail": "One supply for the Raspberry Pi 4 and one for the powered USB hub.",
        },
    ]


@router.get("/status")
def get_hardware_status():
    """Return inventory plus current camera, sensor, controller and output state."""
    controller = traffic_controller.snapshot()
    pico = pico_reader.status()
    output = signal_output.status()
    cameras = camera_manager.status()
    live_channels = {
        channel["channel"]: channel for channel in controller["channels"]
    }
    channels = []

    for channel_number in range(1, 9):
        live = live_channels[channel_number]
        gpio_offset = 2 + ((channel_number - 1) * 2)
        expander_number = 1 if channel_number <= 5 else 2
        expander_address = "0x20" if expander_number == 1 else "0x21"
        telemetry_sources = []
        if live["camera_fresh"]:
            telemetry_sources.append("camera")
        if live["ultrasonic_fresh"]:
            telemetry_sources.append("ultrasonic")

        channels.append({
            "channel": channel_number,
            "sensor_id": f"HC-SR04-{channel_number:02d}",
            "sensor_pins": f"TRIG GP{gpio_offset} / ECHO GP{gpio_offset + 1}",
            "traffic_light_id": f"TL-{channel_number:02d}",
            "expander": f"MCP23017 #{expander_number}",
            "expander_address": expander_address,
            "light_pins": _mcp_pin_names(channel_number),
            "distance_cm": live["ultrasonic_distance_cm"],
            "ultrasonic_present": live["ultrasonic_present"],
            "ultrasonic_fresh": live["ultrasonic_fresh"],
            "camera_count": live["camera_count"],
            "camera_fresh": live["camera_fresh"],
            "has_demand": live["has_demand"],
            "demand_score": live["demand_score"],
            "waiting_seconds": live["waiting_seconds"],
            "signal_phase": live["signal_phase"],
            "status": (
                "+".join(telemetry_sources) if telemetry_sources else "awaiting_telemetry"
            ),
        })

    any_live_hardware = output["connected"] or pico["connected"] or cameras["active_count"] > 0
    return {
        "hardware_enabled": settings.HARDWARE_ENABLED,
        "hardware_host": settings.HARDWARE_HOST if settings.HARDWARE_ENABLED else None,
        "hardware_port": settings.HARDWARE_PORT if settings.HARDWARE_ENABLED else None,
        "status": "connected" if any_live_hardware else "configured",
        "mode": "hardware" if settings.HARDWARE_ENABLED else "simulation",
        "components": _component_inventory(controller, cameras, pico, output),
        "capacity": {
            "sensor_channels": 8,
            "traffic_lights": 8,
            "signal_outputs_used": 24,
            "signal_outputs_available": 32,
            "usb_hub_ports": settings.CAMERA_MAX_ACTIVE,
        },
        "data_flow": [
            "HC-SR04 sensors -> Pico presence telemetry -> adaptive controller",
            "USB webcams -> persistent YOLO workers -> per-lane vehicle counts",
            "Camera count + ultrasonic presence + waiting time -> lane demand score",
            "Adaptive controller -> yellow/all-red safety sequence -> MCP23017 signals",
        ],
        "safety_notes": [
            "Reduce every HC-SR04 ECHO signal from 5 V to 3.3 V before it reaches a Pico GPIO.",
            "Keep MCP_OUTPUT_ENABLED false until signal-driver polarity and current limits are verified.",
            "Connect the controller, sensor, signal-driver and power-supply grounds together.",
            "The default conflict policy permits only one green or yellow channel at a time.",
        ],
        "controller": controller,
        "signal_output": output,
        "pico_serial": pico,
        "cameras": cameras,
        "channels": channels,
    }


@router.post("/controller/start")
def start_controller():
    """Start centralized adaptive decisions."""
    if (
        settings.HARDWARE_ENABLED
        and settings.MCP_OUTPUT_ENABLED
        and not signal_output.connected
    ):
        raise HTTPException(
            status_code=503,
            detail="Physical output is enabled but MCP23017 boards are not connected",
        )
    traffic_controller.start()
    return {"success": True, "controller": traffic_controller.snapshot()}


@router.post("/controller/stop")
def stop_controller():
    """Stop adaptive decisions and command all channels red."""
    traffic_controller.stop("Stopped by operator; all signals red")
    return {"success": True, "controller": traffic_controller.snapshot()}


@router.post("/ultrasonic")
def receive_ultrasonic(payload: UltrasonicPayload):
    """Accept one batch of Pico-compatible ultrasonic readings."""
    accepted = 0
    for reading in payload.sensors:
        present = reading.present
        if present is None:
            present = (
                reading.distance_cm is not None
                and 0 < reading.distance_cm <= settings.ULTRASONIC_PRESENCE_THRESHOLD_CM
            )
        traffic_controller.update_ultrasonic(
            reading.channel,
            reading.distance_cm,
            present,
        )
        accepted += 1
    return {
        "success": True,
        "accepted": accepted,
        "controller": traffic_controller.snapshot(),
    }


@router.post("/signal")
def send_signal_command(direction: str, phase: str):
    """Reject unsafe direct output changes; centralized control owns all signals."""
    return {
        "success": False,
        "message": (
            "Direct signal commands are disabled. Use the adaptive controller so "
            "conflict checks, yellow, and all-red clearance cannot be bypassed."
        ),
        "requested_direction": direction,
        "requested_phase": phase,
    }


# ---------------------------------------------------------------------------
# Hardware configuration persistence
# ---------------------------------------------------------------------------

class McpConfigUpdate(BaseModel):
    enabled: bool
    bus_number: int = Field(ge=0, le=5)
    first_address: int = Field(ge=0x20, le=0x27)
    second_address: int = Field(ge=0x20, le=0x27)
    active_high: bool


class PicoConfigUpdate(BaseModel):
    enabled: bool
    port: str
    baud_rate: int = Field(ge=1200, le=921600)
    presence_threshold_cm: float = Field(ge=1.0, le=400.0)


@router.get("/config")
def get_hardware_config():
    """Return the currently active hardware configuration."""
    from app.core.hardware_config_store import load_config
    stored = load_config()
    output_st = signal_output.status()
    pico_st = pico_reader.status()
    return {
        "mcp": {
            "enabled": output_st["enabled"],
            "bus_number": output_st["bus_number"],
            "first_address": output_st["addresses"][0] if output_st["addresses"] else "0x20",
            "second_address": output_st["addresses"][1] if len(output_st["addresses"]) > 1 else "0x21",
            "active_high": output_st["active_high"],
        },
        "pico": {
            "enabled": pico_st["enabled"],
            "port": pico_st["port"],
            "baud_rate": pico_st["baud_rate"],
            "presence_threshold_cm": pico_st["presence_threshold_cm"],
        },
        "persisted_keys": list(stored.keys()),
    }


@router.post("/config/mcp")
def save_mcp_config(config: McpConfigUpdate):
    """
    Persist MCP23017 settings to the database and apply them immediately.
    The controller is stopped, the output is reconfigured, then restarted.
    """
    from app.core.hardware_config_store import save_config

    # Stop adaptive decisions before changing output hardware.
    traffic_controller.stop("MCP23017 reconfiguration in progress")

    signal_output.reconfigure(
        enabled=config.enabled,
        bus_number=config.bus_number,
        first_address=config.first_address,
        second_address=config.second_address,
        active_high=config.active_high,
    )

    output_ready = True
    try:
        signal_output.initialize()
    except Exception as exc:
        output_ready = False
        raise HTTPException(
            status_code=503,
            detail=f"MCP23017 initialization failed: {exc}",
        ) from exc

    save_config({
        "MCP_OUTPUT_ENABLED": str(config.enabled),
        "MCP_I2C_BUS": str(config.bus_number),
        "MCP_FIRST_ADDRESS": hex(config.first_address),
        "MCP_SECOND_ADDRESS": hex(config.second_address),
        "MCP_ACTIVE_HIGH": str(config.active_high),
    })

    if output_ready:
        traffic_controller.start()

    return {
        "success": True,
        "message": "MCP23017 configuration saved and applied",
        "output": signal_output.status(),
        "controller": traffic_controller.snapshot(),
    }


@router.post("/config/pico")
def save_pico_config(config: PicoConfigUpdate):
    """
    Persist Pico serial settings to the database and apply them immediately.
    """
    from app.core.hardware_config_store import save_config

    pico_reader.reconfigure(
        enabled=config.enabled,
        port=config.port,
        baud_rate=config.baud_rate,
        presence_threshold_cm=config.presence_threshold_cm,
    )

    save_config({
        "PICO_SERIAL_ENABLED": str(config.enabled),
        "PICO_SERIAL_PORT": config.port,
        "PICO_BAUD_RATE": str(config.baud_rate),
        "ULTRASONIC_PRESENCE_THRESHOLD_CM": str(config.presence_threshold_cm),
    })

    return {
        "success": True,
        "message": "Pico serial configuration saved and applied",
        "pico": pico_reader.status(),
    }


class TimingConfigUpdate(BaseModel):
    min_green: int = Field(ge=5, le=120)
    max_green: int = Field(ge=10, le=300)
    yellow: int = Field(ge=1, le=10)
    all_red: int = Field(ge=1, le=10)
    seconds_per_vehicle: float = Field(ge=0.5, le=10.0)
    ultrasonic_stale_seconds: float = Field(ge=1.0, le=30.0)
    camera_stale_seconds: float = Field(ge=1.0, le=30.0)


@router.get("/config/timing")
def get_timing_config():
    """Return current traffic signal timing configuration."""
    from app.core.hardware_config_store import get_timing_config
    return get_timing_config(settings)


@router.post("/config/timing")
def save_timing_config(config: TimingConfigUpdate):
    """
    Persist signal timing settings and apply them to the running controller immediately.
    """
    from app.core.hardware_config_store import save_config

    if config.min_green >= config.max_green:
        raise HTTPException(
            status_code=400,
            detail="Minimum green must be less than maximum green",
        )

    # Apply to the live controller immediately
    traffic_controller.min_green_seconds = float(config.min_green)
    traffic_controller.max_green_seconds = float(config.max_green)
    traffic_controller.yellow_seconds = float(config.yellow)
    traffic_controller.all_red_seconds = float(config.all_red)
    traffic_controller.seconds_per_vehicle = float(config.seconds_per_vehicle)
    traffic_controller.camera_stale_seconds = float(config.camera_stale_seconds)
    traffic_controller.ultrasonic_stale_seconds = float(config.ultrasonic_stale_seconds)

    save_config({
        "SIGNAL_MIN_GREEN": str(config.min_green),
        "SIGNAL_MAX_GREEN": str(config.max_green),
        "SIGNAL_YELLOW": str(config.yellow),
        "SIGNAL_ALL_RED": str(config.all_red),
        "ADAPTIVE_SECONDS_PER_VEHICLE": str(config.seconds_per_vehicle),
        "ULTRASONIC_STALE_SECONDS": str(config.ultrasonic_stale_seconds),
        "CAMERA_STALE_SECONDS": str(config.camera_stale_seconds),
    })

    return {
        "success": True,
        "message": "Signal timing saved and applied to live controller",
        "timing": {
            "min_green": config.min_green,
            "max_green": config.max_green,
            "yellow": config.yellow,
            "all_red": config.all_red,
            "seconds_per_vehicle": config.seconds_per_vehicle,
            "ultrasonic_stale_seconds": config.ultrasonic_stale_seconds,
            "camera_stale_seconds": config.camera_stale_seconds,
        },
    }
