"""Multi-camera vehicle detection API endpoints."""

import asyncio
import base64
import logging
import threading
import time
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.core.live_system import camera_manager
from app.detection.camera_detector import YOLODetector
from app.core.config import settings


router = APIRouter()
logger = logging.getLogger(__name__)


_yolo_status_detector: Optional[YOLODetector] = None


@router.get("/cameras/status")
async def cameras_status():
    """Return every persistent camera worker and its assigned lane."""
    return camera_manager.status()


@router.post("/cameras/{camera_index}/start")
async def start_managed_camera(camera_index: int, lane_id: int, label: str = None):
    """Start one camera worker and feed its count into one lane."""
    if not 0 <= camera_index <= 7:
        raise HTTPException(status_code=400, detail="Camera index must be between 0 and 7")
    try:
        camera = camera_manager.start(camera_index, lane_id)
        # Save the assignment so it survives a backend restart.
        camera_manager.persist_assignment(camera_index, lane_id, label)
        return {
            "success": True,
            "message": f"Camera {camera_index} is monitoring lane {lane_id}",
            "camera": camera,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/cameras/{camera_index}/stop")
async def stop_managed_camera(camera_index: int):
    """Stop one persistent camera worker."""
    stopped = camera_manager.stop(camera_index)
    # Mark the assignment inactive so it is not restored on the next restart.
    camera_manager.delete_assignment(camera_index)
    return {
        "success": stopped,
        "message": (
            f"Camera {camera_index} stopped"
            if stopped
            else f"Camera {camera_index} was not running"
        ),
    }


@router.post("/cameras/actions/stop-all")
async def stop_all_cameras():
    """Stop every active camera worker."""
    camera_manager.stop_all()
    # Deactivate all saved assignments.
    try:
        from app.core.database import SessionLocal
        from app.models.camera_assignment import CameraAssignment
        db = SessionLocal()
        try:
            db.query(CameraAssignment).update({"active": False})
            db.commit()
        finally:
            db.close()
    except Exception:
        logger.exception("Could not deactivate all camera assignments in database")
    return {"success": True, "message": "All cameras stopped"}


@router.websocket("/cameras/{camera_index}/stream")
async def managed_camera_stream(websocket: WebSocket, camera_index: int):
    """Stream cached frames from a persistent camera worker."""
    await websocket.accept()

    logger.info("Camera %s WebSocket connected", camera_index)
    last_frame_number = -1
    # Seconds between keepalive pings when no new frame is available.
    _PING_INTERVAL = 2.0
    last_ping_at = 0.0

    try:
        while True:
            worker = camera_manager.get_worker(camera_index)

            if worker is None or not worker.running:
                # Worker stopped after the connection was established; notify
                # the client so it can display an appropriate message instead
                # of silently hanging.
                await websocket.send_json({
                    "error": f"Camera {camera_index} is not running",
                    "camera_index": camera_index,
                    "vehicle_count": 0,
                    "frames_processed": last_frame_number,
                })
                await asyncio.sleep(0.5)
                continue

            snapshot = worker.snapshot(include_frame=True)
            jpeg = snapshot.pop("jpeg", None)
            frame_number = snapshot["frames_processed"]
            now = asyncio.get_event_loop().time()

            if jpeg is not None and frame_number != last_frame_number:
                snapshot["frame"] = base64.b64encode(jpeg).decode("utf-8")
                await websocket.send_json(snapshot)
                last_frame_number = frame_number
                last_ping_at = now
            elif now - last_ping_at >= _PING_INTERVAL:
                # Send a lightweight status update so the browser can tell the
                # connection is still alive and update counts / errors even
                # when no new frame has been produced.
                await websocket.send_json({
                    "camera_index": camera_index,
                    "lane_id": snapshot["lane_id"],
                    "label": snapshot["label"],
                    "status": snapshot["status"],
                    "vehicle_count": snapshot["vehicle_count"],
                    "mode": snapshot["mode"],
                    "last_frame_at": snapshot["last_frame_at"],
                    "last_error": snapshot["last_error"],
                    "frames_processed": frame_number,
                    "detections": snapshot["detections"],
                })
                last_ping_at = now

            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        logger.info("Camera %s WebSocket disconnected", camera_index)
    except Exception:
        logger.exception("Camera %s WebSocket failed", camera_index)


# Backwards-compatible single-camera routes used by earlier versions of the UI.
@router.post("/camera/start")
async def start_camera(camera_index: int = 0, lane_id: int = 1):
    return await start_managed_camera(camera_index, lane_id)


@router.post("/camera/stop")
async def stop_camera(camera_index: int = 0):
    return await stop_managed_camera(camera_index)


@router.get("/camera/status")
async def camera_status(camera_index: int = 0):
    worker = camera_manager.get_worker(camera_index)
    return worker.snapshot() if worker else {
        "camera_index": camera_index,
        "status": "stopped",
    }


@router.websocket("/camera/stream")
async def camera_stream(websocket: WebSocket, camera_index: int = 0):
    await managed_camera_stream(websocket, camera_index)


@router.get("/camera/snapshot")
async def get_snapshot(camera_index: int = 0):
    """Return the latest processed JPEG from an active camera."""
    worker = camera_manager.get_worker(camera_index)
    if worker is None or not worker.running:
        raise HTTPException(status_code=503, detail="Camera is not running")

    snapshot = worker.snapshot(include_frame=True)
    jpeg = snapshot.get("jpeg")
    if jpeg is None:
        raise HTTPException(status_code=503, detail="Camera frame is not ready")

    return StreamingResponse(
        iter([jpeg]),
        media_type="image/jpeg",
        headers={
            "X-Vehicle-Count": str(snapshot["vehicle_count"]),
            "X-Detection-Count": str(len(snapshot["detections"])),
            "X-Lane-ID": str(snapshot["lane_id"]),
        },
    )


@router.get("/yolo/status")
async def yolo_status():
    """Check whether the bundled YOLOv4-tiny model can be loaded."""
    global _yolo_status_detector
    try:
        if _yolo_status_detector is None:
            backend_dir = Path(__file__).parent.parent.parent
            weights = backend_dir / "yolov4-tiny.weights"
            config = backend_dir / "yolov4-tiny.cfg"
            classes = backend_dir / "coco.names"
            _yolo_status_detector = YOLODetector(
                str(weights),
                str(config),
                str(classes) if classes.exists() else None,
            )

        available = _yolo_status_detector.is_available()
        return {
            "available": available,
            "message": (
                "YOLO model loaded"
                if available
                else "YOLO unavailable; cameras use background subtraction"
            ),
        }
    except Exception as exc:
        return {"available": False, "message": f"YOLO not available: {exc}"}


@router.post("/detection/process_video")
async def process_video(video_path: str):
    """Inspect a video file before offline processing."""
    try:
        capture = cv2.VideoCapture(video_path)
        if not capture.isOpened():
            raise HTTPException(status_code=400, detail="Cannot open video file")

        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = int(capture.get(cv2.CAP_PROP_FPS))
        success, frame = capture.read()
        if not success:
            capture.release()
            raise HTTPException(status_code=400, detail="Cannot read video")

        height, width = frame.shape[:2]
        capture.release()
        return {
            "success": True,
            "video_info": {
                "path": video_path,
                "frame_count": frame_count,
                "fps": fps,
                "width": width,
                "height": height,
                "duration_seconds": frame_count / fps if fps > 0 else 0,
            },
            "message": "Video is ready for processing",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error processing video")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Image upload test endpoint — run YOLO on a single uploaded image
# ---------------------------------------------------------------------------

_shared_yolo_for_test: Optional[YOLODetector] = None


def _get_test_yolo() -> Optional[YOLODetector]:
    global _shared_yolo_for_test
    if _shared_yolo_for_test is not None:
        return _shared_yolo_for_test
    # Reuse the manager's shared detector if already initialised
    if camera_manager._shared_yolo is not None:
        _shared_yolo_for_test = camera_manager._shared_yolo
        return _shared_yolo_for_test
    backend_dir = Path(__file__).parent.parent.parent
    weights = backend_dir / "yolov4-tiny.weights"
    config  = backend_dir / "yolov4-tiny.cfg"
    classes = backend_dir / "coco.names"
    if not weights.exists() or not config.exists():
        return None
    det = YOLODetector(str(weights), str(config), str(classes) if classes.exists() else None)
    if det.is_available():
        _shared_yolo_for_test = det
    return _shared_yolo_for_test


CATEGORY_COLORS = {
    "car":        (0,   255,   0),
    "truck":      (0,   128, 255),
    "bus":        (255,   0, 128),
    "motorcycle": (0,   255, 255),
    "bicycle":    (200, 200,   0),
}


@router.post("/test-image")
async def detect_from_image(file: UploadFile = File(...)):
    """
    Accept one image, run YOLO vehicle detection, return an annotated JPEG
    plus a JSON summary of detections.  The annotated image is base64-encoded
    so the browser can display it inline without a second round-trip.
    """
    try:
        raw = await file.read()
        arr = np.frombuffer(raw, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            raise HTTPException(status_code=400, detail="Cannot decode image — make sure it is a JPEG or PNG.")

        yolo = _get_test_yolo()
        detections_out = []
        vehicle_count = 0

        if yolo and yolo.is_available():
            detections, vehicle_count = yolo.detect(frame, confidence_threshold=settings.YOLO_CONFIDENCE_THRESHOLD)
            for det in detections:
                x, y, w, h = det.bbox
                color = CATEGORY_COLORS.get(det.class_name, (0, 255, 0))
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                label_text = f"{det.class_name} {det.confidence:.2f}"
                # Dark background behind the label for readability
                (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
                cv2.rectangle(frame, (x, y - th - 8), (x + tw + 4, y), color, -1)
                cv2.putText(frame, label_text, (x + 2, y - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2)
                detections_out.append({
                    "class": det.class_name,
                    "confidence": round(det.confidence, 3),
                    "bbox": list(det.bbox),
                })
            mode = "YOLO"
        else:
            mode = "no-model"

        # Overlay summary
        cv2.putText(frame, f"Vehicles: {vehicle_count}  [{mode}]", (10, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        encoded = base64.b64encode(buf.tobytes()).decode()

        # Tally per category
        counts: dict[str, int] = {}
        for d in detections_out:
            counts[d["class"]] = counts.get(d["class"], 0) + 1

        return {
            "vehicle_count": vehicle_count,
            "mode": mode,
            "counts_by_category": counts,
            "detections": detections_out,
            "annotated_image": encoded,   # base64 JPEG
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error running detection on uploaded image")
        raise HTTPException(status_code=500, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Auto-slideshow: scan test_images/, run YOLO, delete after 1 minute
# ---------------------------------------------------------------------------

TEST_IMAGES_DIR = Path(__file__).parent.parent.parent / "test_images"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
DELETE_AFTER_SECONDS = 60  # 1 minute

CATEGORY_COLORS = {
    "car":        (0,   255,   0),
    "truck":      (0,   128, 255),
    "bus":        (255,   0, 128),
    "motorcycle": (0,   255, 255),
    "bicycle":    (200, 200,   0),
}

# In-memory state for the current slide
_slide_lock = threading.Lock()
_current_slide: dict = {
    "filename": None,
    "annotated_image": None,   # base64 JPEG
    "vehicle_count": 0,
    "counts_by_category": {},
    "detections": [],
    "mode": "idle",
    "loaded_at": None,
    "delete_at": None,
}


def _get_slideshow_yolo() -> Optional[YOLODetector]:
    """Reuse the shared YOLO from camera manager if available."""
    if camera_manager._shared_yolo and camera_manager._shared_yolo.is_available():
        return camera_manager._shared_yolo
    backend_dir = Path(__file__).parent.parent.parent
    weights = backend_dir / "yolov4-tiny.weights"
    cfg     = backend_dir / "yolov4-tiny.cfg"
    names   = backend_dir / "coco.names"
    if not weights.exists() or not cfg.exists():
        return None
    det = YOLODetector(str(weights), str(cfg), str(names) if names.exists() else None)
    return det if det.is_available() else None


def _process_image(path: Path) -> dict:
    """Run YOLO on one image file and return slide data (does not delete)."""
    raw = path.read_bytes()
    arr = np.frombuffer(raw, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return {}

    yolo = _get_slideshow_yolo()
    detections_out = []
    vehicle_count = 0
    mode = "no-model"

    if yolo:
        detections, vehicle_count = yolo.detect(
            frame, confidence_threshold=settings.YOLO_CONFIDENCE_THRESHOLD
        )
        mode = "YOLO"
        for det in detections:
            x, y, w, h = det.bbox
            color = CATEGORY_COLORS.get(det.class_name, (0, 255, 0))
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            label_text = f"{det.class_name} {det.confidence:.2f}"
            (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
            cv2.rectangle(frame, (x, y - th - 8), (x + tw + 4, y), color, -1)
            cv2.putText(frame, label_text, (x + 2, y - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2)
            detections_out.append({
                "class": det.class_name,
                "confidence": round(det.confidence, 3),
                "bbox": list(det.bbox),
            })

    cv2.putText(frame, f"Vehicles: {vehicle_count}  [{mode}]", (10, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    encoded = base64.b64encode(buf.tobytes()).decode()

    counts: dict[str, int] = {}
    for d in detections_out:
        counts[d["class"]] = counts.get(d["class"], 0) + 1

    return {
        "filename": path.name,
        "annotated_image": encoded,
        "vehicle_count": vehicle_count,
        "counts_by_category": counts,
        "detections": detections_out,
        "mode": mode,
        "loaded_at": time.time(),
        "delete_at": time.time() + DELETE_AFTER_SECONDS,
    }


def _slideshow_worker() -> None:
    """Background thread: pick next image, process, wait 1 min, delete, repeat."""
    logger.info("Slideshow worker started — watching %s", TEST_IMAGES_DIR)
    TEST_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    while True:
        images = sorted(
            p for p in TEST_IMAGES_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )

        if not images:
            # No images yet — idle, check again in 5 s
            with _slide_lock:
                _current_slide.update({
                    "filename": None, "annotated_image": None,
                    "vehicle_count": 0, "counts_by_category": {},
                    "detections": [], "mode": "idle",
                    "loaded_at": None, "delete_at": None,
                })
            time.sleep(5)
            continue

        path = images[0]
        try:
            slide = _process_image(path)
            if slide:
                with _slide_lock:
                    _current_slide.update(slide)
        except Exception as exc:
            logger.exception("Slideshow: error processing %s: %s", path.name, exc)

        # Wait 1 minute then delete
        time.sleep(DELETE_AFTER_SECONDS)
        try:
            path.unlink(missing_ok=True)
            logger.info("Slideshow: deleted %s after 1 minute", path.name)
        except Exception as exc:
            logger.warning("Slideshow: could not delete %s: %s", path.name, exc)


# Start worker thread once on import
_worker_thread = threading.Thread(target=_slideshow_worker, name="slideshow-worker", daemon=True)
_worker_thread.start()


@router.get("/slideshow/status")
async def slideshow_status():
    """Return the current slide (annotated image + detections)."""
    with _slide_lock:
        slide = dict(_current_slide)
    now = time.time()
    slide["seconds_remaining"] = (
        max(0, int(slide["delete_at"] - now)) if slide["delete_at"] else None
    )
    return slide


@router.get("/slideshow/folder")
async def slideshow_folder():
    """Return list of image files currently in the test_images folder."""
    TEST_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    files = [
        {"name": p.name, "size_kb": round(p.stat().st_size / 1024, 1)}
        for p in sorted(TEST_IMAGES_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    return {"folder": str(TEST_IMAGES_DIR), "images": files}
