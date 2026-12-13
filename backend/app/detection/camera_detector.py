"""
Real-time camera-based vehicle detection with YOLO support
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional
import logging
from dataclasses import dataclass
import os
import sys
import time
from pathlib import Path
from threading import Lock

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Vehicle detection result"""
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x, y, width, height


class CameraDetector:
    """
    Smart vehicle detector - uses YOLO if available, falls back to background subtraction
    """
    
    def __init__(
        self,
        camera_index: int = 0,
        use_yolo: bool = True,
        shared_yolo_detector: Optional["YOLODetector"] = None,
    ):
        self.camera_index = camera_index
        self.cap: Optional[cv2.VideoCapture] = None
        self.use_yolo = use_yolo
        
        # Background subtraction (fallback)
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=100,
            varThreshold=50,
            detectShadows=False
        )
        self.min_contour_area = 6000
        self._last_yolo_inference = 0.0
        self._cached_yolo_detections: List[Detection] = []
        self._cached_yolo_count = 0
        self._has_yolo_result = False
        
        # Try to initialize YOLO
        self.yolo_detector = shared_yolo_detector
        if use_yolo and self.yolo_detector is None:
            try:
                # Look for YOLO weights in backend directory
                backend_dir = Path(__file__).parent.parent.parent
                yolo_weights = backend_dir / "yolov4-tiny.weights"
                yolo_cfg = backend_dir / "yolov4-tiny.cfg"
                coco_names = backend_dir / "coco.names"
                
                if yolo_weights.exists() and yolo_cfg.exists():
                    self.yolo_detector = YOLODetector(
                        str(yolo_weights),
                        str(yolo_cfg),
                        str(coco_names) if coco_names.exists() else None
                    )
                    if self.yolo_detector.is_available():
                        logger.info("🚀 YOLO AI detector initialized successfully!")
                    else:
                        logger.warning("⚠️  YOLO detector failed, using background subtraction")
                        self.yolo_detector = None
                else:
                    logger.warning("⚠️  YOLO weights not found, using background subtraction")
            except Exception as e:
                logger.warning(f"⚠️  Could not initialize YOLO: {e}, using background subtraction")
                self.yolo_detector = None
        
    def start_camera(self) -> bool:
        """Start camera capture"""
        try:
            # Use the default backend — on Windows, MSMF causes frame-grab
            # failures when multiple cameras are opened sequentially. The
            # default backend (usually MSMF for index 0 and VfW/DirectShow
            # for others) handles the selection automatically per index.
            if sys.platform.startswith("linux") and hasattr(cv2, "CAP_V4L2"):
                self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
            elif sys.platform.startswith("win") and hasattr(cv2, "CAP_DSHOW"):
                self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            else:
                self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened() and sys.platform.startswith("linux"):
                self.cap.release()
                self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                logger.warning(f"Camera {self.camera_index} not found or unavailable")
                self.cap = None
                return False

            # Set camera properties
            if settings.CAMERA_FORCE_MJPEG and hasattr(cv2, "VideoWriter_fourcc"):
                # MJPG greatly reduces USB bandwidth when several webcams share
                # one hub. DirectShow/V4L2 must be selected before this format.
                self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.CAMERA_CAPTURE_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.CAMERA_CAPTURE_HEIGHT)
            self.cap.set(cv2.CAP_PROP_FPS, settings.CAMERA_CAPTURE_FPS)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            # Drain the buffer — first few frames after open are often blank
            for _ in range(3):
                self.cap.read()

            ret, _ = self.cap.read()
            if not ret:
                logger.warning(f"Camera {self.camera_index} opened but cannot read frames")
                self.cap.release()
                self.cap = None
                return False

            logger.info(f"Camera {self.camera_index} started successfully")
            return True
        except Exception as e:
            logger.error(f"Error starting camera: {e}")
            if self.cap:
                self.cap.release()
                self.cap = None
            return False
    
    def stop_camera(self):
        """Stop camera capture"""
        if self.cap:
            self.cap.release()
            self.cap = None
            logger.info("Camera stopped")
    
    def detect_vehicles(self) -> Tuple[Optional[np.ndarray], List[Detection], int]:
        """
        Detect vehicles in current frame using YOLO or background subtraction
        
        Returns:
            frame: Current frame (BGR)
            detections: List of detected vehicles
            vehicle_count: Total count of vehicles detected
        """
        if not self.cap or not self.cap.isOpened():
            return None, [], 0
        
        ret, frame = self.cap.read()
        if not ret:
            return None, [], 0

        if frame.shape[1] != settings.CAMERA_CAPTURE_WIDTH or frame.shape[0] != settings.CAMERA_CAPTURE_HEIGHT:
            frame = cv2.resize(
                frame,
                (settings.CAMERA_CAPTURE_WIDTH, settings.CAMERA_CAPTURE_HEIGHT),
                interpolation=cv2.INTER_AREA,
            )
        
        # Use YOLO if available
        if self.yolo_detector and self.yolo_detector.is_available():
            now = time.monotonic()
            if (
                not self._has_yolo_result
                or now - self._last_yolo_inference >= settings.YOLO_INFERENCE_INTERVAL
            ):
                detections, vehicle_count = self.yolo_detector.detect(
                    frame,
                    confidence_threshold=settings.YOLO_CONFIDENCE_THRESHOLD,
                )
                self._cached_yolo_detections = list(detections)
                self._cached_yolo_count = vehicle_count
                self._last_yolo_inference = now
                self._has_yolo_result = True
            else:
                detections = list(self._cached_yolo_detections)
                vehicle_count = self._cached_yolo_count
            
            # Color per vehicle category
            category_colors = {
                'car':        (0, 255, 0),    # green
                'truck':      (0, 128, 255),  # orange
                'bus':        (255, 0, 128),  # pink
                'motorcycle': (255, 255, 0),  # cyan
                'bicycle':    (200, 200, 0),  # teal
            }

            # Draw detections on frame
            for det in detections:
                x, y, w, h = det.bbox
                color = category_colors.get(det.class_name, (0, 255, 0))
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                label = f"{det.class_name}: {det.confidence:.2f}"
                cv2.putText(frame, label, (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            # Add info overlay
            cv2.putText(frame, f"Vehicles: {vehicle_count} (YOLO)", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.putText(frame, "YOLO Detection Active", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            return frame, detections, vehicle_count
        
        # Fallback to background subtraction
        return self._detect_with_background_subtraction(frame)
    
    def _detect_with_background_subtraction(self, frame: np.ndarray) -> Tuple[np.ndarray, List[Detection], int]:
        """Background subtraction fallback method"""
        # Apply background subtraction
        fg_mask = self.bg_subtractor.apply(frame, learningRate=0.01)
        
        # Clean up mask
        _, fg_mask = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)
        # Morphological operations to remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel, iterations=1)
        
        # Find contours (potential vehicles)
        contours, _ = cv2.findContours(
            fg_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        detections = []
        vehicle_count = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            if area > self.min_contour_area:
                # Get bounding box
                x, y, w, h = cv2.boundingRect(contour)
                
                # Simple heuristic: aspect ratio for vehicles
                aspect_ratio = w / h if h > 0 else 0
                
                if 0.5 < aspect_ratio < 3.0:  # Typical vehicle aspect ratio
                    vehicle_count += 1
                    
                    # Simple classification
                    class_name = "vehicle"
                    
                    detection = Detection(
                        class_name=class_name,
                        confidence=0.7,
                        bbox=(x, y, w, h)
                    )
                    detections.append(detection)
                    
                    # Draw detection on frame
                    color = (0, 255, 0)  # Green
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(frame, f"Vehicle", (x, y - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # Add vehicle count to frame with warning
        cv2.putText(frame, f"Vehicles: {vehicle_count} (Basic)", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(frame, "Background Subtraction Mode", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)
        
        return frame, detections, vehicle_count
    
    def __del__(self):
        """Cleanup"""
        self.stop_camera()


class YOLODetector:
    """
    YOLO-based vehicle detector (requires model weights)
    This is a placeholder that can be implemented when YOLO weights are available
    """
    
    def __init__(self, model_path: str, config_path: str, classes_path: str):
        self.model_path = model_path
        self.config_path = config_path
        self.classes_path = classes_path
        self.net = None
        self.classes = []
        self.output_layers = []
        self._inference_lock = Lock()
        
        # Try to load YOLO model
        try:
            self._load_model()
        except Exception as e:
            logger.warning(f"YOLO model not available: {e}")
    
    def _load_model(self):
        """Load YOLO model (DNN module)"""
        try:
            # Load class names
            if self.classes_path and os.path.exists(self.classes_path):
                with open(self.classes_path, 'r') as f:
                    self.classes = [line.strip() for line in f.readlines()]
            else:
                # Default COCO classes for vehicles
                self.classes = ['person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 
                               'train', 'truck', 'boat', 'traffic light']
            
            if not settings.YOLO_USE_OPENCL and hasattr(cv2, "ocl"):
                cv2.ocl.setUseOpenCL(False)
            if settings.YOLO_CPU_THREADS > 0:
                cv2.setNumThreads(settings.YOLO_CPU_THREADS)

            # Load YOLO network using Darknet format
            self.net = cv2.dnn.readNetFromDarknet(self.config_path, self.model_path)
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
            layer_names = self.net.getLayerNames()
            output_indices = np.asarray(self.net.getUnconnectedOutLayers()).reshape(-1)
            self.output_layers = [
                layer_names[int(index) - 1] for index in output_indices
            ]
            
            logger.info("YOLO model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise
    
    def detect(self, frame: np.ndarray, confidence_threshold: float = 0.5) -> Tuple[List[Detection], int]:
        """
        Detect vehicles using YOLO
        
        Args:
            frame: Input image (BGR)
            confidence_threshold: Minimum confidence for detection
        
        Returns:
            detections: List of detected vehicles
            vehicle_count: Count of vehicles
        """
        if self.net is None:
            return [], 0
        
        height, width = frame.shape[:2]
        input_size = max(160, int(settings.YOLO_INPUT_SIZE))
        input_size -= input_size % 32
        
        # Create a small blob to keep CPU inference practical on Raspberry Pi.
        blob = cv2.dnn.blobFromImage(
            frame,
            1/255.0,
            (input_size, input_size),
            swapRB=True,
            crop=False
        )
        
        # OpenCV DNN networks are not safe for concurrent setInput/forward
        # calls. Multi-camera workers share this detector and serialize only
        # the inference section to limit Raspberry Pi memory usage.
        with self._inference_lock:
            self.net.setInput(blob)

            # Run forward pass
            outputs = self.net.forward(self.output_layers)
        
        # Process detections — collect raw candidates first, then apply NMS
        # to suppress duplicate boxes for the same vehicle.
        raw_boxes = []
        raw_confidences = []
        raw_class_names = []

        # Vehicle classes in COCO dataset
        vehicle_classes = {'car', 'motorcycle', 'bus', 'truck', 'bicycle'}

        for output in outputs:
            for detection in output:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]

                class_name = self.classes[class_id] if class_id < len(self.classes) else "unknown"

                if confidence > confidence_threshold and class_name in vehicle_classes:
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)

                    raw_boxes.append([x, y, w, h])
                    raw_confidences.append(float(confidence))
                    # Keep the actual vehicle category name
                    raw_class_names.append(class_name)

        # Apply Non-Maximum Suppression to remove overlapping duplicate boxes.
        detections = []
        if raw_boxes:
            nms_threshold = settings.YOLO_NMS_THRESHOLD
            indices = cv2.dnn.NMSBoxes(
                raw_boxes, raw_confidences, confidence_threshold, nms_threshold
            )
            # cv2.dnn.NMSBoxes returns a flat array in OpenCV 4.x.
            kept = indices.flatten() if len(indices) > 0 else []
            for i in kept:
                det = Detection(
                    class_name=raw_class_names[i],
                    confidence=raw_confidences[i],
                    bbox=tuple(raw_boxes[i]),
                )
                detections.append(det)

        return detections, len(detections)
    
    def is_available(self) -> bool:
        """Check if YOLO model is available"""
        return self.net is not None
