"""Multi-camera vehicle detection API endpoints."""

import asyncio
import base64
import logging
from pathlib import Path
from typing import Optional

import cv2
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.core.live_system import camera_manager
from app.detection.camera_detector import YOLODetector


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
    worker = camera_manager.get_worker(camera_index)
    if worker is None or not worker.running:
        await websocket.send_json({
            "error": f"Camera {camera_index} is not running",
            "camera_index": camera_index,
        })
        await websocket.close(code=1008)
        return

    logger.info("Camera %s WebSocket connected", camera_index)
    last_frame_number = -1
    try:
        while True:
            snapshot = worker.snapshot(include_frame=True)
            jpeg = snapshot.pop("jpeg", None)
            frame_number = snapshot["frames_processed"]
            if jpeg is not None and frame_number != last_frame_number:
                snapshot["frame"] = base64.b64encode(jpeg).decode("utf-8")
                await websocket.send_json(snapshot)
                last_frame_number = frame_number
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
