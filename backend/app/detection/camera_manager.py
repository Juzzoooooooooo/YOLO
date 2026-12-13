"""Persistent multi-camera workers for lane monitoring."""

from __future__ import annotations

import logging
from pathlib import Path
from threading import Event, RLock, Thread
import time
from typing import Callable, Dict, Optional

import cv2

from app.core.config import settings
from app.detection.camera_detector import CameraDetector, YOLODetector


logger = logging.getLogger(__name__)

DemandCallback = Callable[[int, int, str], None]
RemoveCallback = Callable[[int, str], None]


class CameraWorker:
    """Continuously capture, detect, and cache frames for one USB webcam."""

    def __init__(
        self,
        camera_index: int,
        lane_id: int,
        detector: CameraDetector,
        process_fps: float,
        demand_callback: DemandCallback,
        remove_callback: RemoveCallback,
        label: Optional[str] = None,
        inference_offset: float = 0.0,
    ) -> None:
        self.camera_index = camera_index
        self.lane_id = lane_id
        self.label = label
        self.detector = detector
        self.process_fps = max(0.5, process_fps)
        self.demand_callback = demand_callback
        self.remove_callback = remove_callback
        self.source = f"camera:{camera_index}"
        self._inference_offset = inference_offset

        self.running = False
        self.last_vehicle_count = 0
        self.last_frame_at: Optional[float] = None
        self.last_error: Optional[str] = None
        self.frames_processed = 0
        self.mode = (
            "AI"
            if detector.yolo_detector and detector.yolo_detector.is_available()
            else "Basic"
        )

        self._latest_jpeg: Optional[bytes] = None
        self._latest_detections: list[dict] = []
        self._lock = RLock()
        self._stop_event = Event()
        self._thread: Optional[Thread] = None

    def start(self) -> bool:
        if self.running:
            return True
        if not self.detector.start_camera():
            self.last_error = f"Unable to open camera {self.camera_index}"
            return False

        self.running = True
        self.last_error = None
        self._stop_event.clear()
        self._thread = Thread(
            target=self._run,
            name=f"camera-worker-{self.camera_index}",
            daemon=True,
        )
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop_event.set()
        self.running = False
        self.detector.stop_camera()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self.remove_callback(self.lane_id, self.source)

    def set_lane(self, lane_id: int) -> None:
        if lane_id == self.lane_id:
            return
        previous_lane = self.lane_id
        self.lane_id = lane_id
        self.remove_callback(previous_lane, self.source)
        self.demand_callback(lane_id, self.last_vehicle_count, self.source)

    def snapshot(self, include_frame: bool = False) -> dict:
        with self._lock:
            result = {
                "camera_index": self.camera_index,
                "lane_id": self.lane_id,
                "label": self.label,
                "status": "running" if self.running else "stopped",
                "vehicle_count": self.last_vehicle_count,
                "mode": self.mode,
                "last_frame_at": self.last_frame_at,
                "last_error": self.last_error,
                "frames_processed": self.frames_processed,
                "detections": list(self._latest_detections),
            }
            if include_frame:
                result["jpeg"] = self._latest_jpeg
            return result

    def _run(self) -> None:
        interval = 1.0 / self.process_fps
        consecutive_failures = 0

        # Stagger: sleep the offset before first inference so cameras don't
        # all hit YOLO at the same millisecond.
        if self._inference_offset > 0:
            self._stop_event.wait(self._inference_offset)

        while not self._stop_event.is_set():
            started_at = time.monotonic()
            try:
                frame, detections, vehicle_count = self.detector.detect_vehicles()
                if frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= 5:
                        self.last_error = "Camera stopped returning frames"
                    self._stop_event.wait(min(interval, 0.5))
                    continue

                consecutive_failures = 0
                encoded, buffer = cv2.imencode(
                    ".jpg",
                    frame,
                    [cv2.IMWRITE_JPEG_QUALITY, settings.CAMERA_JPEG_QUALITY],
                )
                if not encoded:
                    raise RuntimeError("Unable to encode camera frame")

                detection_data = [
                    {
                        "class": detection.class_name,
                        "confidence": detection.confidence,
                        "bbox": list(detection.bbox),
                    }
                    for detection in detections
                ]
                now = time.time()
                with self._lock:
                    self._latest_jpeg = buffer.tobytes()
                    self._latest_detections = detection_data
                    self.last_vehicle_count = vehicle_count
                    self.last_frame_at = now
                    self.frames_processed += 1
                    self.last_error = None

                self.demand_callback(self.lane_id, vehicle_count, self.source)
            except Exception as exc:  # pragma: no cover - physical camera path
                self.last_error = str(exc)
                logger.exception("Camera %s worker failed", self.camera_index)

            elapsed = time.monotonic() - started_at
            self._stop_event.wait(max(0.0, interval - elapsed))

        self.running = False


class CameraManager:
    """Manage up to eight simultaneous USB camera workers."""

    def __init__(
        self,
        demand_callback: DemandCallback,
        remove_callback: RemoveCallback,
        max_active: int = 8,
        process_fps: float = 5.0,
    ) -> None:
        self.demand_callback = demand_callback
        self.remove_callback = remove_callback
        self.max_active = max_active
        self.process_fps = process_fps
        self._workers: Dict[int, CameraWorker] = {}
        self._shared_yolo: Optional[YOLODetector] = None
        self._yolo_attempted = False
        self._lock = RLock()

    def start(self, camera_index: int, lane_id: int, label: Optional[str] = None) -> dict:
        if not 0 <= camera_index <= 7:
            raise ValueError("Camera index must be between 0 and 7")
        if not 1 <= lane_id <= 8:
            raise ValueError("Lane ID must be between 1 and 8")

        with self._lock:
            existing = self._workers.get(camera_index)
            if existing and existing.running:
                existing.set_lane(lane_id)
                if label is not None:
                    existing.label = label
                return existing.snapshot()

            active_count = sum(1 for worker in self._workers.values() if worker.running)
            if active_count >= self.max_active:
                raise RuntimeError(f"Maximum of {self.max_active} active cameras reached")

            shared_yolo = self._get_shared_yolo()
            detector = CameraDetector(
                camera_index=camera_index,
                use_yolo=shared_yolo is not None,
                shared_yolo_detector=shared_yolo,
            )
            # Stagger inference phase per camera so all workers don't call
            # YOLO at the same instant — spreads the CPU spike evenly.
            active_count_before = sum(1 for w in self._workers.values() if w.running)
            inference_offset = active_count_before * (settings.YOLO_INFERENCE_INTERVAL / self.max_active)
            worker = CameraWorker(
                camera_index=camera_index,
                lane_id=lane_id,
                label=label,
                detector=detector,
                process_fps=self.process_fps,
                demand_callback=self.demand_callback,
                remove_callback=self.remove_callback,
                inference_offset=inference_offset,
            )
            if not worker.start():
                raise RuntimeError(worker.last_error or "Camera failed to start")
            self._workers[camera_index] = worker
            return worker.snapshot()
    def stop(self, camera_index: int) -> bool:
        with self._lock:
            worker = self._workers.pop(camera_index, None)
        if worker is None:
            return False
        worker.stop()
        return True

    def stop_all(self) -> None:
        # Snapshot active assignments BEFORE stopping workers so the DB
        # records their last-known lane and label.  Workers are stopped
        # after saving, ensuring restore_assignments() can bring them back
        # on the next startup.
        with self._lock:
            workers = list(self._workers.values())
            self._workers.clear()

        for worker in workers:
            if worker.running:
                try:
                    self.persist_assignment(
                        worker.camera_index, worker.lane_id, worker.label
                    )
                except Exception:
                    logger.exception(
                        "Could not persist assignment for camera %s before stop_all",
                        worker.camera_index,
                    )
            worker.stop()

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def persist_assignment(self, camera_index: int, lane_id: int, label: Optional[str] = None) -> None:
        """Upsert a camera-to-lane assignment in the database."""
        try:
            from app.core.database import SessionLocal
            from app.models.camera_assignment import CameraAssignment

            db = SessionLocal()
            try:
                row = db.query(CameraAssignment).filter_by(camera_index=camera_index).first()
                if row is None:
                    row = CameraAssignment(camera_index=camera_index, lane_id=lane_id, label=label, active=True)
                    db.add(row)
                else:
                    row.lane_id = lane_id
                    row.active = True
                    if label is not None:
                        row.label = label
                db.commit()
            finally:
                db.close()
        except Exception:
            logger.exception("Could not persist camera assignment for index %s", camera_index)

    def delete_assignment(self, camera_index: int) -> None:
        """Mark a camera assignment inactive (soft-delete) in the database."""
        try:
            from app.core.database import SessionLocal
            from app.models.camera_assignment import CameraAssignment

            db = SessionLocal()
            try:
                row = db.query(CameraAssignment).filter_by(camera_index=camera_index).first()
                if row is not None:
                    row.active = False
                    db.commit()
            finally:
                db.close()
        except Exception:
            logger.exception("Could not deactivate camera assignment for index %s", camera_index)

    def restore_assignments(self) -> int:
        """
        Re-start every active assignment stored in the database.
        Called once during application startup. Returns the count of
        assignments that were successfully restored.

        This method is synchronous and fully completes before returning,
        so the caller (startup) can safely launch _auto_start_cameras
        afterwards without a race on lane IDs or worker registration.
        """
        try:
            from app.core.database import SessionLocal
            from app.models.camera_assignment import CameraAssignment

            db = SessionLocal()
            try:
                rows = db.query(CameraAssignment).filter_by(active=True).all()
                # Read all data before closing the session
                assignments = [(row.camera_index, row.lane_id, row.label) for row in rows]
            finally:
                db.close()
        except Exception:
            logger.exception("Could not load saved camera assignments from database")
            return 0

        restored = 0
        for camera_index, lane_id, label in assignments:
            try:
                self.start(camera_index, lane_id, label)
                restored += 1
                logger.info(
                    "Restored camera %s → lane %s (%s) from saved assignments",
                    camera_index,
                    lane_id,
                    label or "no label",
                )
            except Exception as exc:
                logger.warning(
                    "Could not restore camera %s → lane %s: %s",
                    camera_index,
                    lane_id,
                    exc,
                )
                # Mark the saved assignment inactive so it doesn't block the
                # auto-start from using that lane slot on the next startup.
                self.delete_assignment(camera_index)

        return restored

    @staticmethod
    def probe_real_camera_indexes() -> list[int]:
        """
        Return only the camera indexes that are actual capture devices.

        On Linux/Raspberry Pi, V4L2 creates multiple /dev/videoN nodes per
        physical camera (e.g. /dev/video0 is the camera, /dev/video1 is its
        metadata node).  Probing all 32 indexes wastes minutes at startup and
        causes spurious workers for non-capture nodes.

        Strategy: attempt to open each index and read one frame.  Indexes that
        open but cannot deliver a frame are skipped.  We stop once we have
        tried all indexes 0-7 (matching CAMERA_MAX_ACTIVE).
        """
        found: list[int] = []
        import sys

        for idx in range(8):
            cap = None
            try:
                if sys.platform.startswith("linux") and hasattr(cv2, "CAP_V4L2"):
                    cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
                else:
                    cap = cv2.VideoCapture(idx)

                if not cap.isOpened():
                    continue

                # Drain one frame to confirm it is a real capture device.
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                ret, _ = cap.read()
                if ret:
                    found.append(idx)
                    logger.debug("Camera probe: index %d is a real capture device", idx)
                else:
                    logger.debug("Camera probe: index %d opened but no frame — skipping", idx)
            except Exception as exc:
                logger.debug("Camera probe: index %d error — %s", idx, exc)
            finally:
                if cap is not None:
                    cap.release()

        return found

    def get_worker(self, camera_index: int) -> Optional[CameraWorker]:
        with self._lock:
            return self._workers.get(camera_index)

    def statuses(self) -> list[dict]:
        with self._lock:
            workers = list(self._workers.values())
        return [worker.snapshot() for worker in workers]

    def status(self) -> dict:
        cameras = self.statuses()
        return {
            "active_count": sum(1 for camera in cameras if camera["status"] == "running"),
            "maximum_active": self.max_active,
            "process_fps": self.process_fps,
            "cameras": cameras,
        }

    def _get_shared_yolo(self) -> Optional[YOLODetector]:
        if self._yolo_attempted:
            return self._shared_yolo
        self._yolo_attempted = True

        backend_dir = Path(__file__).parent.parent.parent
        weights = backend_dir / "yolov4-tiny.weights"
        config = backend_dir / "yolov4-tiny.cfg"
        classes = backend_dir / "coco.names"
        if not weights.exists() or not config.exists():
            return None

        detector = YOLODetector(
            str(weights),
            str(config),
            str(classes) if classes.exists() else None,
        )
        if detector.is_available():
            self._shared_yolo = detector
        return self._shared_yolo
