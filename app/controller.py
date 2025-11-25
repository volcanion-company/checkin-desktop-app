"""
Application Controller - Main business logic coordinator
"""
import os
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List
import cv2
import numpy as np
from loguru import logger

from app.services import CameraService, FaceService, CheckinService, QueueService, FaceInfo
from app.utils.config_loader import ConfigLoader

try:
    from rust_scheduler import FaceScheduler
except ImportError:
    logger.warning("Rust scheduler not available")
    FaceScheduler = None


class AppController:
    """Main application controller"""

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = ConfigLoader.load(config_path)
        
        # Services
        self.camera_service: Optional[CameraService] = None
        self.face_service: Optional[FaceService] = None
        self.checkin_service: Optional[CheckinService] = None
        self.queue_service: Optional[QueueService] = None
        self.scheduler: Optional[FaceScheduler] = None
        
        # State
        self.current_frame: Optional[np.ndarray] = None
        self.detected_faces: List[FaceInfo] = []
        self.is_running = False
        self.checkin_count = 0
        
        # Processing thread
        self.process_thread: Optional[threading.Thread] = None
        
        self._initialize_services()

    def _initialize_services(self):
        """Initialize all services"""
        logger.info("Initializing services...")
        
        # Camera service
        camera_config = self.config.get("camera", {})
        self.camera_service = CameraService(
            device_id=camera_config.get("device_id", 0),
            width=camera_config.get("width", 1280),
            height=camera_config.get("height", 720),
            fps=camera_config.get("fps", 30),
        )
        
        # Face service
        face_config = self.config.get("face_detection", {})
        model_path = face_config.get("model_path", "models/haarcascade_frontalface_default.xml")
        eye_cascade = face_config.get("eye_cascade_path")
        
        # Ensure model exists
        if not os.path.exists(model_path):
            logger.warning(f"Face detection model not found: {model_path}")
            logger.info("Downloading default model...")
            self._download_cascade_models()
        
        self.face_service = FaceService(
            model_path=model_path,
            eye_cascade_path=eye_cascade,
            min_face_size=tuple(face_config.get("min_face_size", [80, 80])),
            scale_factor=face_config.get("scale_factor", 1.1),
            min_neighbors=face_config.get("min_neighbors", 5),
            head_pose_threshold=face_config.get("head_pose_threshold", 25.0),
        )
        
        # Check-in service
        server_config = self.config.get("server", {})
        self.checkin_service = CheckinService(
            base_url=server_config.get("base_url", "https://api.example.com"),
            api_endpoint=server_config.get("api_endpoint", "/api/face/identify"),
            websocket_url=server_config.get("websocket_url", "wss://api.example.com/ws/checkin"),
            timeout=server_config.get("timeout_seconds", 10),
            retry_attempts=server_config.get("retry_attempts", 3),
            ssl_verify=server_config.get("enable_ssl_verify", True),
        )
        
        # Queue service
        offline_config = self.config.get("offline", {})
        self.queue_service = QueueService(
            db_path=offline_config.get("queue_storage_path", "data/offline_queue.db"),
            max_queue_size=offline_config.get("queue_max_size", 100),
            retry_interval=offline_config.get("retry_interval_seconds", 30),
            max_retry_attempts=offline_config.get("max_retry_attempts", 5),
        )
        
        # Scheduler
        if FaceScheduler:
            checkin_config = self.config.get("checkin", {})
            self.scheduler = FaceScheduler(
                cooldown_seconds=checkin_config.get("cooldown_seconds", 5.0),
                debounce_ms=checkin_config.get("debounce_duration_ms", 500),
            )
        
        logger.info("Services initialized successfully")

    def _download_cascade_models(self):
        """Download Haar Cascade models from OpenCV"""
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        base_url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/"
        models = [
            "haarcascade_frontalface_default.xml",
            "haarcascade_eye.xml",
        ]
        
        import urllib.request
        for model in models:
            model_path = models_dir / model
            if not model_path.exists():
                logger.info(f"Downloading {model}...")
                try:
                    urllib.request.urlretrieve(
                        f"{base_url}{model}",
                        str(model_path),
                    )
                    logger.info(f"Downloaded {model}")
                except Exception as e:
                    logger.error(f"Failed to download {model}: {e}")

    def start_camera(self) -> bool:
        """Start camera and processing"""
        if self.is_running:
            return True
        
        if self.camera_service.start():
            self.is_running = True
            
            # Start processing thread
            self.process_thread = threading.Thread(target=self._processing_loop, daemon=True)
            self.process_thread.start()
            
            # Connect to WebSocket
            if self.checkin_service:
                self.checkin_service.connect_websocket()
            
            logger.info("Camera and processing started")
            return True
        
        return False

    def stop_camera(self):
        """Stop camera and processing"""
        self.is_running = False
        
        if self.camera_service:
            self.camera_service.stop()
        
        if self.checkin_service:
            self.checkin_service.disconnect_websocket()
        
        logger.info("Camera and processing stopped")

    def _processing_loop(self):
        """Main processing loop"""
        last_detection_time = 0
        detection_interval = self.config.get("face_detection", {}).get("detection_interval_ms", 100) / 1000.0
        
        while self.is_running:
            try:
                # Get frame from camera
                frame = self.camera_service.get_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                self.current_frame = frame.copy()
                
                # Detect faces at configured interval
                current_time = time.time()
                if current_time - last_detection_time >= detection_interval:
                    faces = self.face_service.detect_faces(frame)
                    self.detected_faces = faces
                    last_detection_time = current_time
                    
                    # Process each detected face
                    for face in faces:
                        self._process_face(face, frame)
                
                time.sleep(0.01)  # Small sleep to prevent busy-waiting
                
            except Exception as e:
                logger.error(f"Error in processing loop: {e}")
                time.sleep(0.1)

    def _process_face(self, face: FaceInfo, frame: np.ndarray):
        """Process detected face for check-in"""
        if not self.scheduler:
            return
        
        # Check if face is frontal
        if not face.is_frontal:
            return
        
        # Check scheduler conditions
        if not self.scheduler.should_capture(face.face_id):
            return
        
        # Check face quality
        camera_config = self.config.get("camera", {})
        min_brightness = camera_config.get("min_brightness", 50)
        min_sharpness = camera_config.get("min_sharpness", 30)
        
        if not self.face_service.check_face_quality(
            frame, face, min_brightness, min_sharpness
        ):
            logger.debug(f"Face quality check failed for {face.face_id}")
            return
        
        # Extract face image
        face_img = self.face_service.extract_face_image(frame, face)
        if face_img is None:
            return
        
        # Mark as captured in scheduler
        self.scheduler.mark_captured(face.face_id)
        
        # Submit check-in
        self._submit_checkin(face_img, face)

    def _submit_checkin(self, face_img: np.ndarray, face: FaceInfo):
        """Submit check-in to server"""
        try:
            # Encode image as JPEG
            _, encoded_img = cv2.imencode('.jpg', face_img)
            img_bytes = encoded_img.tobytes()
            
            # Prepare metadata
            metadata = {
                "face_id": face.face_id,
                "confidence": face.confidence,
                "yaw": face.yaw,
                "pitch": face.pitch,
                "roll": face.roll,
            }
            
            # Submit to server
            result = self.checkin_service.submit_checkin(img_bytes, metadata)
            
            if result["success"]:
                self.checkin_count += 1
                logger.info(f"Check-in successful for face {face.face_id}")
            else:
                # Add to offline queue if enabled
                offline_config = self.config.get("offline", {})
                if offline_config.get("enable_offline_mode", True):
                    # Save image to temp file
                    temp_dir = Path("data/temp")
                    temp_dir.mkdir(parents=True, exist_ok=True)
                    temp_path = temp_dir / f"{face.face_id}_{int(time.time())}.jpg"
                    cv2.imwrite(str(temp_path), face_img)
                    
                    # Add to queue
                    self.queue_service.enqueue(str(temp_path), metadata)
                    logger.info(f"Added failed check-in to queue: {face.face_id}")
            
        except Exception as e:
            logger.error(f"Error submitting check-in: {e}")

    def get_current_frame(self) -> Optional[np.ndarray]:
        """Get current camera frame"""
        return self.current_frame

    def get_statistics(self) -> Dict[str, Any]:
        """Get application statistics"""
        stats = {
            "fps": self.camera_service.get_fps() if self.camera_service else 0.0,
            "faces": len(self.detected_faces),
            "checkins": self.checkin_count,
            "queue_size": self.queue_service.get_queue_size() if self.queue_service else 0,
            "camera_running": self.is_running,
        }
        return stats

    def update_config(self, new_config: dict):
        """Update configuration"""
        self.config.update(new_config)
        ConfigLoader.save(self.config_path, self.config)
        logger.info("Configuration updated")

    def shutdown(self):
        """Shutdown application"""
        logger.info("Shutting down application...")
        self.stop_camera()
        
        # Cleanup
        if self.scheduler:
            self.scheduler.cleanup()
        
        logger.info("Application shutdown complete")
