"""Thread-safe adaptive controller for ten monitored traffic channels."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from threading import Event, RLock, Thread
import time
from typing import Callable, Dict, Optional


logger = logging.getLogger(__name__)

SignalCallback = Callable[[Dict[int, str]], None]


@dataclass
class LaneState:
    """Live demand inputs and output state for one monitored lane."""

    channel: int
    signal_phase: str = "RED"
    camera_counts: Dict[str, int] = field(default_factory=dict)
    camera_updates: Dict[str, float] = field(default_factory=dict)
    ultrasonic_distance_cm: Optional[float] = None
    ultrasonic_present: bool = False
    ultrasonic_updated_at: Optional[float] = None
    demand_started_at: Optional[float] = None
    last_served_at: Optional[float] = None


class AdaptiveTrafficController:
    """
    Coordinate ten signal channels from camera and ultrasonic demand.

    The default conflict policy is deliberately conservative: only one channel
    can be green or yellow at a time. Compatible phase groups can be added once
    the physical intersection geometry is known and verified.
    """

    def __init__(
        self,
        channel_count: int = 10,
        min_green_seconds: float = 15.0,
        max_green_seconds: float = 90.0,
        yellow_seconds: float = 3.0,
        all_red_seconds: float = 2.0,
        seconds_per_vehicle: float = 2.0,
        camera_stale_seconds: float = 5.0,
        ultrasonic_stale_seconds: float = 3.0,
        output_callback: Optional[SignalCallback] = None,
        time_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self.channel_count = channel_count
        self.min_green_seconds = float(min_green_seconds)
        self.max_green_seconds = float(max_green_seconds)
        self.yellow_seconds = float(yellow_seconds)
        self.all_red_seconds = float(all_red_seconds)
        self.seconds_per_vehicle = float(seconds_per_vehicle)
        self.camera_stale_seconds = float(camera_stale_seconds)
        self.ultrasonic_stale_seconds = float(ultrasonic_stale_seconds)
        self.output_callback = output_callback
        self._time = time_fn

        self._lock = RLock()
        self._shutdown_event = Event()
        self._thread: Optional[Thread] = None
        self._lanes = {
            channel: LaneState(channel=channel)
            for channel in range(1, channel_count + 1)
        }

        self.running = False
        self.stage = "STOPPED"
        self.active_channel: Optional[int] = None
        self.next_channel: Optional[int] = None
        self.stage_started_at = self._time()
        self.transition_count = 0
        self.last_transition_reason = "Controller is stopped"
        self.last_error: Optional[str] = None
        self._last_output: Optional[Dict[int, str]] = None

        self._publish_output(force=True)

    def start(self) -> None:
        """Start adaptive decisions and ensure the tick thread is running."""
        with self._lock:
            self._ensure_thread()
            if self.running:
                return

            self.running = True
            self.stage = "IDLE"
            self.active_channel = None
            self.next_channel = None
            self.stage_started_at = self._time()
            self.last_transition_reason = "Adaptive control started; all signals red"
            self._set_all_red()
            self._publish_output(force=True)

    def stop(self, reason: str = "Adaptive control stopped") -> None:
        """Stop adaptive decisions and immediately command all channels red."""
        with self._lock:
            self.running = False
            self.stage = "STOPPED"
            self.active_channel = None
            self.next_channel = None
            self.stage_started_at = self._time()
            self.last_transition_reason = reason
            self._set_all_red()
            self._publish_output(force=True)

    def shutdown(self) -> None:
        """Stop the controller thread and leave every channel red."""
        self.stop("Application shutdown")
        self._shutdown_event.set()
        thread = self._thread
        if thread and thread.is_alive():
            thread.join(timeout=2.0)

    def update_camera(
        self,
        channel: int,
        vehicle_count: int,
        source: str,
        timestamp: Optional[float] = None,
    ) -> None:
        """Update a camera count for a lane."""
        self._validate_channel(channel)
        now = self._time() if timestamp is None else timestamp
        with self._lock:
            lane = self._lanes[channel]
            lane.camera_counts[source] = max(0, int(vehicle_count))
            lane.camera_updates[source] = now
            self._refresh_demand_tracking(lane, now)

    def remove_camera_source(self, channel: int, source: str) -> None:
        """Remove a stopped camera from a lane's demand calculation."""
        self._validate_channel(channel)
        now = self._time()
        with self._lock:
            lane = self._lanes[channel]
            lane.camera_counts.pop(source, None)
            lane.camera_updates.pop(source, None)
            self._refresh_demand_tracking(lane, now)

    def update_ultrasonic(
        self,
        channel: int,
        distance_cm: Optional[float],
        present: bool,
        timestamp: Optional[float] = None,
    ) -> None:
        """Update stop-line presence from a Pico ultrasonic reading."""
        self._validate_channel(channel)
        now = self._time() if timestamp is None else timestamp
        with self._lock:
            lane = self._lanes[channel]
            lane.ultrasonic_distance_cm = (
                round(float(distance_cm), 2) if distance_cm is not None else None
            )
            lane.ultrasonic_present = bool(present)
            lane.ultrasonic_updated_at = now
            self._refresh_demand_tracking(lane, now)

    def tick(self, now: Optional[float] = None) -> None:
        """Advance the state machine once. Exposed for deterministic tests."""
        current_time = self._time() if now is None else now
        with self._lock:
            if not self.running:
                return

            for lane in self._lanes.values():
                self._refresh_demand_tracking(lane, current_time)

            elapsed = max(0.0, current_time - self.stage_started_at)

            if self.stage == "IDLE":
                selected = self._select_channel(current_time)
                if selected is not None:
                    self._begin_green(selected, current_time, "Highest live lane demand")
                return

            if self.stage == "GREEN" and self.active_channel is not None:
                active = self._lanes[self.active_channel]
                competing = self._select_channel(
                    current_time,
                    exclude_channel=self.active_channel,
                )
                active_has_demand = self._has_demand(active, current_time)
                desired_green = self._desired_green_seconds(active, current_time)

                if competing is not None and elapsed >= self.max_green_seconds:
                    self._begin_yellow(
                        current_time,
                        competing,
                        "Maximum green reached while another lane is waiting",
                    )
                elif competing is not None and elapsed >= desired_green:
                    self._begin_yellow(
                        current_time,
                        competing,
                        "Demand-based green completed",
                    )
                elif elapsed >= self.min_green_seconds and not active_has_demand:
                    self._begin_yellow(
                        current_time,
                        competing,
                        "Current lane cleared",
                    )
                return

            if self.stage == "YELLOW":
                if elapsed >= self.yellow_seconds:
                    self._begin_all_red(current_time)
                return

            if self.stage == "ALL_RED" and elapsed >= self.all_red_seconds:
                selected = (
                    self.next_channel
                    if self.next_channel is not None
                    and self._has_demand(self._lanes[self.next_channel], current_time)
                    else self._select_channel(current_time)
                )
                if selected is None:
                    self.stage = "IDLE"
                    self.active_channel = None
                    self.next_channel = None
                    self.stage_started_at = current_time
                    self.last_transition_reason = "No lane demand; holding all red"
                    self._set_all_red()
                    self._publish_output()
                else:
                    self._begin_green(selected, current_time, "Clearance complete")

    def snapshot(self, now: Optional[float] = None) -> dict:
        """Return a JSON-serializable controller and lane snapshot."""
        current_time = self._time() if now is None else now
        with self._lock:
            elapsed = max(0.0, current_time - self.stage_started_at)
            if self.stage == "GREEN" and self.active_channel is not None:
                stage_duration = self._desired_green_seconds(
                    self._lanes[self.active_channel],
                    current_time,
                )
            elif self.stage == "YELLOW":
                stage_duration = self.yellow_seconds
            elif self.stage == "ALL_RED":
                stage_duration = self.all_red_seconds
            else:
                stage_duration = 0.0

            remaining = max(0.0, stage_duration - elapsed) if stage_duration else 0.0
            lanes = [
                self._lane_snapshot(lane, current_time)
                for lane in self._lanes.values()
            ]

            return {
                "running": self.running,
                "stage": self.stage,
                "active_channel": self.active_channel,
                "next_channel": self.next_channel,
                "stage_elapsed_seconds": round(elapsed, 1),
                "stage_remaining_seconds": round(remaining, 1),
                "transition_count": self.transition_count,
                "last_transition_reason": self.last_transition_reason,
                "last_error": self.last_error,
                "policy": "single-channel-safe",
                "timing": {
                    "minimum_green_seconds": self.min_green_seconds,
                    "maximum_green_seconds": self.max_green_seconds,
                    "yellow_seconds": self.yellow_seconds,
                    "all_red_seconds": self.all_red_seconds,
                    "seconds_per_vehicle": self.seconds_per_vehicle,
                },
                "channels": lanes,
            }

    def _lane_snapshot(self, lane: LaneState, now: float) -> dict:
        camera_count, camera_fresh = self._camera_count(lane, now)
        ultrasonic_fresh = self._ultrasonic_is_fresh(lane, now)
        has_demand = camera_count > 0 or (
            ultrasonic_fresh and lane.ultrasonic_present
        )
        waiting_seconds = (
            max(0.0, now - lane.demand_started_at)
            if lane.demand_started_at is not None and has_demand
            else 0.0
        )

        return {
            "channel": lane.channel,
            "camera_count": camera_count,
            "camera_fresh": camera_fresh,
            "ultrasonic_distance_cm": lane.ultrasonic_distance_cm,
            "ultrasonic_present": lane.ultrasonic_present if ultrasonic_fresh else False,
            "ultrasonic_fresh": ultrasonic_fresh,
            "has_demand": has_demand,
            "demand_score": round(self._demand_score(lane, now), 1),
            "waiting_seconds": round(waiting_seconds, 1),
            "signal_phase": lane.signal_phase,
        }

    def _begin_green(self, channel: int, now: float, reason: str) -> None:
        self._set_all_red()
        lane = self._lanes[channel]
        lane.signal_phase = "GREEN"
        lane.last_served_at = now
        # A lane's age bonus represents time waiting since its last service,
        # not the lifetime of a continuously detected queue.
        lane.demand_started_at = now if self._has_demand(lane, now) else None
        self.stage = "GREEN"
        self.active_channel = channel
        self.next_channel = None
        self.stage_started_at = now
        self.transition_count += 1
        self.last_transition_reason = f"Lane {channel}: {reason}"
        self._publish_output()

    def _begin_yellow(
        self,
        now: float,
        next_channel: Optional[int],
        reason: str,
    ) -> None:
        if self.active_channel is None:
            return
        self._set_all_red()
        self._lanes[self.active_channel].signal_phase = "YELLOW"
        self.stage = "YELLOW"
        self.next_channel = next_channel
        self.stage_started_at = now
        self.transition_count += 1
        self.last_transition_reason = f"Lane {self.active_channel}: {reason}"
        self._publish_output()

    def _begin_all_red(self, now: float) -> None:
        previous_channel = self.active_channel
        self._set_all_red()
        self.stage = "ALL_RED"
        self.active_channel = None
        self.stage_started_at = now
        self.transition_count += 1
        self.last_transition_reason = (
            f"Lane {previous_channel} cleared; all-red safety interval"
            if previous_channel is not None
            else "All-red safety interval"
        )
        self._publish_output()

    def _select_channel(
        self,
        now: float,
        exclude_channel: Optional[int] = None,
    ) -> Optional[int]:
        candidates = [
            lane
            for lane in self._lanes.values()
            if lane.channel != exclude_channel and self._has_demand(lane, now)
        ]
        if not candidates:
            return None

        candidates.sort(
            key=lambda lane: (
                self._demand_score(lane, now),
                -lane.channel,
            ),
            reverse=True,
        )
        return candidates[0].channel

    def _demand_score(self, lane: LaneState, now: float) -> float:
        camera_count, _ = self._camera_count(lane, now)
        ultrasonic_bonus = (
            5.0
            if self._ultrasonic_is_fresh(lane, now) and lane.ultrasonic_present
            else 0.0
        )
        waiting_seconds = (
            max(0.0, now - lane.demand_started_at)
            if lane.demand_started_at is not None
            else 0.0
        )
        return (camera_count * 3.0) + ultrasonic_bonus + (waiting_seconds * 0.25)

    def _desired_green_seconds(self, lane: LaneState, now: float) -> float:
        camera_count, _ = self._camera_count(lane, now)
        demand_seconds = self.min_green_seconds + (
            camera_count * self.seconds_per_vehicle
        )
        return min(self.max_green_seconds, max(self.min_green_seconds, demand_seconds))

    def _has_demand(self, lane: LaneState, now: float) -> bool:
        camera_count, _ = self._camera_count(lane, now)
        return camera_count > 0 or (
            self._ultrasonic_is_fresh(lane, now) and lane.ultrasonic_present
        )

    def _camera_count(self, lane: LaneState, now: float) -> tuple[int, bool]:
        fresh_counts = [
            max(0, lane.camera_counts[source])
            for source, updated_at in lane.camera_updates.items()
            if now - updated_at <= self.camera_stale_seconds
        ]
        if not fresh_counts:
            return 0, False
        # Multiple cameras can view the same lane. Taking the maximum avoids
        # double-counting a vehicle visible in overlapping camera views.
        return max(fresh_counts), True

    def _ultrasonic_is_fresh(self, lane: LaneState, now: float) -> bool:
        return (
            lane.ultrasonic_updated_at is not None
            and now - lane.ultrasonic_updated_at <= self.ultrasonic_stale_seconds
        )

    def _refresh_demand_tracking(self, lane: LaneState, now: float) -> None:
        if self._has_demand(lane, now):
            if lane.demand_started_at is None:
                lane.demand_started_at = now
        else:
            lane.demand_started_at = None

    def _set_all_red(self) -> None:
        for lane in self._lanes.values():
            lane.signal_phase = "RED"

    def _publish_output(self, force: bool = False) -> None:
        phases = {
            channel: lane.signal_phase
            for channel, lane in self._lanes.items()
        }
        if not force and phases == self._last_output:
            return
        self._last_output = dict(phases)
        if self.output_callback is None:
            return
        try:
            self.output_callback(phases)
            self.last_error = None
        except Exception as exc:  # pragma: no cover - hardware-specific path
            self.last_error = str(exc)
            logger.exception("Failed to publish signal output")
            # Stop decision-making after any physical output failure. A final
            # all-red write is attempted, but the installation must also use
            # external fail-safe driver circuitry because a broken I2C bus
            # cannot guarantee that software commands reach the lamps.
            self.running = False
            self.stage = "STOPPED"
            self.active_channel = None
            self.next_channel = None
            self.last_transition_reason = "Signal output error; controller stopped"
            self._set_all_red()
            red_phases = {
                channel: lane.signal_phase
                for channel, lane in self._lanes.items()
            }
            self._last_output = dict(red_phases)
            try:
                self.output_callback(red_phases)
            except Exception:
                logger.critical("Fail-safe all-red output also failed", exc_info=True)

    def _ensure_thread(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._shutdown_event.clear()
        self._thread = Thread(
            target=self._run_loop,
            name="adaptive-traffic-controller",
            daemon=True,
        )
        self._thread.start()

    def _run_loop(self) -> None:
        while not self._shutdown_event.wait(0.1):
            try:
                self.tick()
            except Exception as exc:  # pragma: no cover - defensive loop guard
                logger.exception("Adaptive controller tick failed")
                with self._lock:
                    self.last_error = str(exc)
                    self.running = False
                    self.stage = "STOPPED"
                    self.last_transition_reason = "Controller error; all signals red"
                    self._set_all_red()
                    self._publish_output(force=True)

    def _validate_channel(self, channel: int) -> None:
        if channel not in self._lanes:
            raise ValueError(
                f"Channel must be between 1 and {self.channel_count}; received {channel}"
            )
