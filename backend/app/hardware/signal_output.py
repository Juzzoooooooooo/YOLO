"""Optional MCP23017 signal output with a fail-safe in-memory fallback."""

from __future__ import annotations

import logging
from threading import RLock
from typing import Dict, Optional


logger = logging.getLogger(__name__)


class SignalOutput:
    """
    Publish coordinated phases to two MCP23017 expanders.

    Physical output is disabled by default. It must only be enabled after the
    traffic-light driver polarity and current-limiting circuitry are verified.
    """

    IODIRA = 0x00
    IODIRB = 0x01
    OLATA = 0x14
    OLATB = 0x15

    def __init__(
        self,
        enabled: bool = False,
        bus_number: int = 1,
        first_address: int = 0x20,
        second_address: int = 0x21,
        active_high: bool = True,
    ) -> None:
        self.enabled = enabled
        self.bus_number = bus_number
        self.addresses = (first_address, second_address)
        self.active_high = active_high
        self.connected = False
        self.last_error: Optional[str] = None
        self.last_phases: Dict[int, str] = {
            channel: "RED" for channel in range(1, 9)
        }
        self._bus = None
        self._lock = RLock()

    def reconfigure(
        self,
        enabled: bool,
        bus_number: int,
        first_address: int,
        second_address: int,
        active_high: bool,
    ) -> None:
        """
        Apply new MCP23017 settings without opening I2C yet.
        Call initialize() afterwards to connect with the new settings.
        Safe to call before or after initialize().
        """
        with self._lock:
            # If already connected, shut down cleanly first.
            if self.connected:
                try:
                    self.all_red()
                except Exception:
                    pass
                self._close_bus()
                self.connected = False

            self.enabled = enabled
            self.bus_number = bus_number
            self.addresses = (first_address, second_address)
            self.active_high = active_high
            self.last_error = None

    def initialize(self) -> None:
        """Open I2C, configure all expander pins as outputs, and command red."""
        with self._lock:
            if not self.enabled:
                self.connected = False
                self.last_error = None
                return

            try:
                from smbus2 import SMBus

                self._bus = SMBus(self.bus_number)
                for address in self.addresses:
                    safe_word = self._off_word()
                    # Preload the inactive latch state before changing pins
                    # from their power-on input mode, preventing an active-low
                    # board from briefly switching every lamp on.
                    self._bus.write_byte_data(address, self.OLATA, safe_word & 0xFF)
                    self._bus.write_byte_data(address, self.OLATB, (safe_word >> 8) & 0xFF)
                    self._bus.write_byte_data(address, self.IODIRA, 0x00)
                    self._bus.write_byte_data(address, self.IODIRB, 0x00)
                self.connected = True
                self.last_error = None
                self.apply({channel: "RED" for channel in range(1, 9)})
                logger.info(
                    "MCP23017 signal output initialized on I2C bus %s",
                    self.bus_number,
                )
            except Exception as exc:  # pragma: no cover - Raspberry Pi path
                self.connected = False
                self.last_error = str(exc)
                self._close_bus()
                logger.exception("Unable to initialize MCP23017 signal output")
                raise

    def apply(self, phases: Dict[int, str]) -> None:
        """Apply one RED/YELLOW/GREEN phase to every traffic-light module."""
        normalized = {
            channel: str(phases.get(channel, "RED")).upper()
            for channel in range(1, 9)
        }
        if any(phase not in {"RED", "YELLOW", "GREEN"} for phase in normalized.values()):
            raise ValueError("Signal phases must be RED, YELLOW, or GREEN")

        non_red = [
            channel
            for channel, phase in normalized.items()
            if phase in {"YELLOW", "GREEN"}
        ]
        if len(non_red) > 1:
            raise ValueError(
                "Default safety policy allows only one green or yellow channel"
            )

        with self._lock:
            self.last_phases = normalized
            if not self.enabled:
                return
            if not self.connected or self._bus is None:
                raise RuntimeError("MCP23017 output is enabled but not connected")

            words = [self._off_word(), self._off_word()]
            for channel, phase in normalized.items():
                expander_index = 0 if channel <= 4 else 1
                local_light = channel if channel <= 4 else channel - 4
                base_bit = (local_light - 1) * 3
                color_offset = {"RED": 0, "YELLOW": 1, "GREEN": 2}[phase]
                bit = base_bit + color_offset
                if self.active_high:
                    words[expander_index] |= 1 << bit
                else:
                    words[expander_index] &= ~(1 << bit)

            try:
                for address, word in zip(self.addresses, words):
                    self._bus.write_byte_data(address, self.OLATA, word & 0xFF)
                    self._bus.write_byte_data(address, self.OLATB, (word >> 8) & 0xFF)
                self.last_error = None
            except Exception as exc:  # pragma: no cover - Raspberry Pi path
                self.connected = False
                self.last_error = str(exc)
                raise

    def all_red(self) -> None:
        """Command every traffic-light module red."""
        self.apply({channel: "RED" for channel in range(1, 9)})

    def shutdown(self) -> None:
        """Leave all signals red and close the I2C device."""
        with self._lock:
            try:
                if self.connected:
                    self.all_red()
            finally:
                self._close_bus()
                self.connected = False

    def status(self) -> dict:
        return {
            "enabled": self.enabled,
            "connected": self.connected,
            "bus_number": self.bus_number,
            "addresses": [f"0x{address:02X}" for address in self.addresses],
            "active_high": self.active_high,
            "last_error": self.last_error,
        }

    def _off_word(self) -> int:
        # Keep spare GPB7 off as well as all assigned outputs.
        return 0x0000 if self.active_high else 0xFFFF

    def _close_bus(self) -> None:
        if self._bus is not None:
            try:
                self._bus.close()
            except Exception:
                logger.debug("Error while closing I2C bus", exc_info=True)
        self._bus = None
