"""
Helpers for reading and writing persisted hardware configuration.

Keys follow the pattern used in app.core.config (uppercase snake_case) so they
can be compared directly to Settings field names.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# MCP23017 config keys stored in the database
MCP_KEYS = {
    "MCP_OUTPUT_ENABLED",
    "MCP_I2C_BUS",
    "MCP_FIRST_ADDRESS",
    "MCP_SECOND_ADDRESS",
    "MCP_ACTIVE_HIGH",
}

# Pico serial config keys
PICO_KEYS = {
    "PICO_SERIAL_ENABLED",
    "PICO_SERIAL_PORT",
    "PICO_BAUD_RATE",
    "ULTRASONIC_PRESENCE_THRESHOLD_CM",
}

ALL_KEYS = MCP_KEYS | PICO_KEYS


def _get_db():
    from app.core.database import SessionLocal
    return SessionLocal()


def load_config() -> dict:
    """Return every persisted key/value pair as a dict of strings."""
    try:
        from app.models.hardware_config import HardwareConfig
        db = _get_db()
        try:
            rows = db.query(HardwareConfig).all()
            return {row.key: row.value for row in rows}
        finally:
            db.close()
    except Exception:
        logger.exception("Could not load hardware config from database")
        return {}


def save_config(updates: dict) -> None:
    """Upsert a dict of key/value pairs (values must be strings)."""
    try:
        from app.models.hardware_config import HardwareConfig
        db = _get_db()
        try:
            for key, value in updates.items():
                if key not in ALL_KEYS:
                    continue  # Ignore unknown keys
                row = db.query(HardwareConfig).filter_by(key=key).first()
                if row is None:
                    db.add(HardwareConfig(key=key, value=str(value)))
                else:
                    row.value = str(value)
            db.commit()
        finally:
            db.close()
    except Exception:
        logger.exception("Could not save hardware config to database")


def get_mcp_config(fallback_settings) -> dict:
    """
    Return MCP23017 config, preferring database values over Settings defaults.
    Returns a dict with keys: enabled, bus_number, first_address,
    second_address, active_high.
    """
    stored = load_config()

    def _bool(key: str, default: bool) -> bool:
        v = stored.get(key)
        if v is None:
            return default
        return v.lower() in ("true", "1", "yes")

    def _int(key: str, default: int) -> int:
        v = stored.get(key)
        if v is None:
            return default
        try:
            # Accept hex strings like "0x20"
            return int(v, 0)
        except (ValueError, TypeError):
            return default

    return {
        "enabled": _bool("MCP_OUTPUT_ENABLED", fallback_settings.MCP_OUTPUT_ENABLED),
        "bus_number": _int("MCP_I2C_BUS", fallback_settings.MCP_I2C_BUS),
        "first_address": _int("MCP_FIRST_ADDRESS", fallback_settings.MCP_FIRST_ADDRESS),
        "second_address": _int("MCP_SECOND_ADDRESS", fallback_settings.MCP_SECOND_ADDRESS),
        "active_high": _bool("MCP_ACTIVE_HIGH", fallback_settings.MCP_ACTIVE_HIGH),
    }


def get_pico_config(fallback_settings) -> dict:
    """
    Return Pico serial config, preferring database values over Settings defaults.
    """
    stored = load_config()

    def _bool(key: str, default: bool) -> bool:
        v = stored.get(key)
        if v is None:
            return default
        return v.lower() in ("true", "1", "yes")

    def _int(key: str, default: int) -> int:
        v = stored.get(key)
        try:
            return int(v) if v is not None else default
        except (ValueError, TypeError):
            return default

    def _float(key: str, default: float) -> float:
        v = stored.get(key)
        try:
            return float(v) if v is not None else default
        except (ValueError, TypeError):
            return default

    def _str(key: str, default: str) -> str:
        v = stored.get(key)
        return v if v is not None else default

    return {
        "enabled": _bool("PICO_SERIAL_ENABLED", fallback_settings.PICO_SERIAL_ENABLED),
        "port": _str("PICO_SERIAL_PORT", fallback_settings.PICO_SERIAL_PORT),
        "baud_rate": _int("PICO_BAUD_RATE", fallback_settings.PICO_BAUD_RATE),
        "presence_threshold_cm": _float(
            "ULTRASONIC_PRESENCE_THRESHOLD_CM",
            fallback_settings.ULTRASONIC_PRESENCE_THRESHOLD_CM,
        ),
    }
