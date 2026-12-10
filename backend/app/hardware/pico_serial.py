"""Background reader for newline-delimited Pico ultrasonic telemetry."""

from __future__ import annotations

import json
import logging
from threading import Event, Thread
import time
from typing import Callable, Optional


logger = logging.getLogger(__name__)

TelemetryCallback = Callable[[int, Optional[float], bool], None]


class PicoSerialReader:
    """Read ten sensor values from a Pico USB serial connection."""

    def __init__(
        self,
        callback: TelemetryCallback,
        enabled: bool = False,
        port: str = "/dev/ttyACM0",
        baud_rate: int = 115200,
        presence_threshold_cm: float = 35.0,
    ) -> None:
        self.callback = callback
        self.enabled = enabled
        self.port = port
        self.baud_rate = baud_rate
        self.presence_threshold_cm = presence_threshold_cm
        self.connected = False
        self.last_packet_at: Optional[float] = None
        self.last_error: Optional[str] = None
        self._stop_event = Event()
        self._thread: Optional[Thread] = None
        self._serial = None

    def reconfigure(
        self,
        enabled: bool,
        port: str,
        baud_rate: int,
        presence_threshold_cm: float,
    ) -> None:
        """
        Apply new Pico serial settings.
        Restarts the reader thread if it was already running.
        """
        was_running = self._thread and self._thread.is_alive()
        if was_running:
            self.stop()

        self.enabled = enabled
        self.port = port
        self.baud_rate = baud_rate
        self.presence_threshold_cm = presence_threshold_cm
        self.last_error = None

        if was_running and enabled:
            self.start()

    def start(self) -> None:
        if not self.enabled or (self._thread and self._thread.is_alive()):
            return
        self._stop_event.clear()
        self._thread = Thread(
            target=self._run,
            name="pico-ultrasonic-reader",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._close_serial()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self.connected = False

    def ingest_payload(self, payload: dict) -> int:
        """Validate and dispatch one decoded Pico payload."""
        readings = payload.get("sensors")
        if not isinstance(readings, list):
            raise ValueError("Pico payload must contain a sensors list")

        accepted = 0
        for reading in readings:
            if not isinstance(reading, dict):
                continue
            channel = int(reading.get("channel", 0))
            if not 1 <= channel <= 8:
                continue
            raw_distance = reading.get("distance_cm")
            distance = (
                None
                if raw_distance is None
                else max(0.0, round(float(raw_distance), 2))
            )
            present_value = reading.get("present")
            present = (
                bool(present_value)
                if present_value is not None
                else distance is not None
                and 0 < distance <= self.presence_threshold_cm
            )
            self.callback(channel, distance, present)
            accepted += 1

        self.last_packet_at = time.time()
        return accepted

    def status(self) -> dict:
        return {
            "enabled": self.enabled,
            "connected": self.connected,
            "port": self.port,
            "baud_rate": self.baud_rate,
            "presence_threshold_cm": self.presence_threshold_cm,
            "last_packet_at": self.last_packet_at,
            "last_error": self.last_error,
        }

    def _run(self) -> None:  # pragma: no cover - requires a physical serial port
        while not self._stop_event.is_set():
            try:
                if self._serial is None:
                    import serial

                    self._serial = serial.Serial(
                        self.port,
                        self.baud_rate,
                        timeout=1.0,
                    )
                    self.connected = True
                    self.last_error = None
                    logger.info("Connected to Pico telemetry on %s", self.port)

                raw_line = self._serial.readline()
                if not raw_line:
                    continue
                payload = json.loads(raw_line.decode("utf-8").strip())
                self.ingest_payload(payload)
            except Exception as exc:
                self.connected = False
                self.last_error = str(exc)
                logger.warning("Pico telemetry unavailable: %s", exc)
                self._close_serial()
                self._stop_event.wait(2.0)

    def _close_serial(self) -> None:
        if self._serial is not None:
            try:
                self._serial.close()
            except Exception:
                logger.debug("Error while closing Pico serial port", exc_info=True)
        self._serial = None
