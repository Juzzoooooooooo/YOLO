"""
Tests for:
  1. YOLO detection always labels detected objects as "vehicle" (not car/truck/etc.)
  2. Camera WebSocket stream sends keepalive pings when no new frame is available.
  3. Camera WebSocket stream recovers gracefully when the worker stops mid-stream.
"""

import asyncio
import time
import unittest
from unittest.mock import MagicMock, patch

import numpy as np


# ---------------------------------------------------------------------------
# 1. YOLO detection labels
# ---------------------------------------------------------------------------

class YOLODetectionLabelTests(unittest.TestCase):
    """
    YOLODetector.detect must label every accepted bounding box as "vehicle",
    regardless of the original COCO class (car, truck, bus, motorcycle, bicycle).
    """

    def _make_detector(self):
        from app.detection.camera_detector import YOLODetector
        from threading import Lock

        detector = YOLODetector.__new__(YOLODetector)
        detector.model_path = "fake.weights"
        detector.config_path = "fake.cfg"
        detector.classes_path = None
        detector._inference_lock = Lock()
        detector.output_layers = ["fake_layer"]

        # Minimal COCO class list – indices used below must match.
        detector.classes = [
            "person",       # 0
            "bicycle",      # 1
            "car",          # 2
            "motorcycle",   # 3
            "airplane",     # 4
            "bus",          # 5
            "train",        # 6
            "truck",        # 7
            "boat",         # 8
            "traffic light",# 9
        ]

        fake_net = MagicMock()
        # car=2, motorcycle=3, bus=5, truck=7, bicycle=1
        vehicle_class_ids = [1, 2, 3, 5, 7]
        rows = []
        for class_id in vehicle_class_ids:
            # YOLO row: [cx, cy, w, h, objectness, score_0, score_1, ...]
            # detection[5:] slices from index 5 onward → scores
            scores = [0.0] * len(detector.classes)
            scores[class_id] = 0.9
            row = [0.5, 0.5, 0.2, 0.2, 1.0] + scores
            rows.append(row)

        output = np.array(rows, dtype=np.float32)
        fake_net.forward.return_value = [output]
        detector.net = fake_net

        return detector

    def test_all_detections_labelled_vehicle(self):
        with patch("cv2.dnn.NMSBoxes") as mock_nms, \
             patch("cv2.dnn.blobFromImage", return_value=np.zeros((1, 3, 256, 256))):
            # NMS keeps every box — return a 1-D array of kept indices
            mock_nms.return_value = np.array([0, 1, 2, 3, 4])

            detector = self._make_detector()
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            detections, count = detector.detect(frame, confidence_threshold=0.5)

        self.assertEqual(count, 5)
        for det in detections:
            self.assertEqual(
                det.class_name,
                "vehicle",
                f"Expected 'vehicle' but got '{det.class_name}'",
            )

    def test_non_vehicle_classes_ignored(self):
        """Person and airplane detections must not be counted."""
        with patch("cv2.dnn.NMSBoxes") as mock_nms, \
             patch("cv2.dnn.blobFromImage", return_value=np.zeros((1, 3, 256, 256))):
            mock_nms.return_value = np.array([0, 1])

            detector = self._make_detector()
            # Replace detections with person (0) and airplane (4)
            non_vehicle_ids = [0, 4]
            rows = []
            for class_id in non_vehicle_ids:
                scores = [0.0] * len(detector.classes)
                scores[class_id] = 0.9
                row = [0.5, 0.5, 0.2, 0.2, 1.0] + scores
                rows.append(row)
            detector.net.forward.return_value = [np.array(rows, dtype=np.float32)]

            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            detections, count = detector.detect(frame, confidence_threshold=0.5)

        # NMSBoxes is never called because raw_boxes is empty.
        self.assertEqual(count, 0)
        self.assertEqual(detections, [])


# ---------------------------------------------------------------------------
# 2 & 3. Camera WebSocket keepalive and worker-stopped recovery
# ---------------------------------------------------------------------------

class CameraWebSocketStreamTests(unittest.IsolatedAsyncioTestCase):
    """
    managed_camera_stream must:
      - send a keepalive JSON message when no new frame has arrived for ≥2 s
      - send an error/status message (not silently close) when the worker stops
    """

    def _make_worker(self, *, running=True, frame_number=0, jpeg=None):
        worker = MagicMock()
        worker.running = running
        worker.lane_id = 1
        worker.label = "test"
        worker.last_frame_at = time.time()
        worker.last_error = None
        worker.frames_processed = frame_number

        def snapshot(include_frame=False):
            snap = {
                "camera_index": 0,
                "lane_id": worker.lane_id,
                "label": worker.label,
                "status": "running" if worker.running else "stopped",
                "vehicle_count": 3,
                "mode": "Basic",
                "last_frame_at": worker.last_frame_at,
                "last_error": worker.last_error,
                "frames_processed": worker.frames_processed,
                "detections": [],
            }
            if include_frame:
                snap["jpeg"] = jpeg
            return snap

        worker.snapshot.side_effect = snapshot
        return worker

    async def test_keepalive_sent_when_no_new_frame(self):
        """
        When the worker has no new frame the stream must send a lightweight
        keepalive JSON (no "frame" key) after the 2 s ping interval.
        """
        from app.api.detection import managed_camera_stream

        sent = []

        fake_ws = MagicMock()

        async def _accept():
            pass
        fake_ws.accept = _accept

        async def send_json(data):
            sent.append(data)

        fake_ws.send_json = send_json

        # Worker with no jpeg → no new frame ever
        worker = self._make_worker(running=True, frame_number=42, jpeg=None)

        call_count = 0

        async def fake_sleep(t):
            nonlocal call_count
            call_count += 1
            if call_count >= 25:  # 25 × 0.1 s = 2.5 s simulated
                raise asyncio.CancelledError

        # Provide a monotonically-increasing fake clock (0.1 s increments)
        clock_ticks = iter(i * 0.1 for i in range(1000))

        with patch("app.api.detection.camera_manager") as mock_mgr, \
             patch("asyncio.sleep", new=fake_sleep), \
             patch("asyncio.get_event_loop") as mock_loop:

            mock_loop.return_value.time.side_effect = lambda: next(clock_ticks)
            mock_mgr.get_worker.return_value = worker

            with self.assertRaises(asyncio.CancelledError):
                await managed_camera_stream(fake_ws, camera_index=0)

        # At least one keepalive must have been sent (no "frame" key)
        keepalives = [m for m in sent if "frame" not in m and "error" not in m]
        self.assertGreater(len(keepalives), 0, "Expected at least one keepalive message")
        self.assertIn("vehicle_count", keepalives[0])

    async def test_stream_continues_when_worker_stops(self):
        """
        If the worker stops mid-stream the socket must receive error messages
        rather than being silently closed.
        """
        from app.api.detection import managed_camera_stream

        sent = []

        fake_ws = MagicMock()

        async def _accept():
            pass
        fake_ws.accept = _accept

        async def send_json(data):
            sent.append(data)
            if len(sent) >= 3:
                raise asyncio.CancelledError

        fake_ws.send_json = send_json

        stopped_worker = self._make_worker(running=False, frame_number=0, jpeg=None)

        async def fake_sleep(t):
            pass

        clock_ticks = iter(range(1000))

        with patch("app.api.detection.camera_manager") as mock_mgr, \
             patch("asyncio.sleep", new=fake_sleep), \
             patch("asyncio.get_event_loop") as mock_loop:

            mock_loop.return_value.time.side_effect = lambda: next(clock_ticks)
            mock_mgr.get_worker.return_value = stopped_worker

            with self.assertRaises(asyncio.CancelledError):
                await managed_camera_stream(fake_ws, camera_index=0)

        # Messages sent for a stopped worker must carry an "error" key.
        error_msgs = [m for m in sent if "error" in m]
        self.assertGreater(len(error_msgs), 0, "Expected error messages for stopped worker")
        self.assertIn("not running", error_msgs[0]["error"])


if __name__ == "__main__":
    unittest.main()
