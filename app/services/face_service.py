"""
Face Service - Manages face detection and recognition
"""
from typing import List, Optional, Tuple
import hashlib
import numpy as np
from loguru import logger

try:
    from rust_face_detector import FaceDetector, FaceDetection
except ImportError:
    logger.warning("Rust face detector not available")
    FaceDetector = None
    FaceDetection = None


class FaceInfo:
    """Information about a detected face"""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        confidence: float,
        yaw: float,
        pitch: float,
        roll: float,
        is_frontal: bool,
        face_id: Optional[str] = None,
    ):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.confidence = confidence
        self.yaw = yaw
        self.pitch = pitch
        self.roll = roll
        self.is_frontal = is_frontal
        self.face_id = face_id or self._generate_id()

    def _generate_id(self) -> str:
        """Generate unique face ID based on position"""
        data = f"{self.x}_{self.y}_{self.width}_{self.height}"
        return hashlib.md5(data.encode()).hexdigest()[:8]

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "confidence": self.confidence,
            "yaw": self.yaw,
            "pitch": self.pitch,
            "roll": self.roll,
            "is_frontal": self.is_frontal,
            "face_id": self.face_id,
        }

    def __repr__(self) -> str:
        return (
            f"FaceInfo(id={self.face_id}, pos=({self.x},{self.y}), "
            f"size={self.width}x{self.height}, frontal={self.is_frontal})"
        )


class FaceService:
    """Face detection and recognition service"""

    def __init__(
        self,
        model_path: str,
        eye_cascade_path: Optional[str] = None,
        min_face_size: Tuple[int, int] = (80, 80),
        scale_factor: float = 1.1,
        min_neighbors: int = 5,
        head_pose_threshold: float = 25.0,
    ):
        self.model_path = model_path
        self.eye_cascade_path = eye_cascade_path
        self.min_face_size = min_face_size
        self.scale_factor = scale_factor
        self.min_neighbors = min_neighbors
        self.head_pose_threshold = head_pose_threshold
        
        self.detector: Optional[FaceDetector] = None
        self._initialize_detector()

    def _initialize_detector(self):
        """Initialize face detector"""
        if FaceDetector is None:
            logger.error("Rust face detector not available")
            return

        try:
            self.detector = FaceDetector(
                model_path=self.model_path,
                eye_cascade_path=self.eye_cascade_path,
                min_face_size=self.min_face_size,
                scale_factor=self.scale_factor,
                min_neighbors=self.min_neighbors,
                head_pose_threshold=self.head_pose_threshold,
            )
            logger.info("Face detector initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize face detector: {e}")
            self.detector = None

    def detect_faces(self, frame: np.ndarray) -> List[FaceInfo]:
        """Detect faces in a frame"""
        if self.detector is None:
            return []

        try:
            # Prepare frame data
            height, width = frame.shape[:2]
            channels = frame.shape[2] if len(frame.shape) == 3 else 1
            
            # Convert frame to bytes
            frame_bytes = frame.tobytes()
            
            # Detect faces using Rust
            detections = self.detector.detect_faces(
                frame_data=list(frame_bytes),
                width=width,
                height=height,
                channels=channels,
            )
            
            # Convert to FaceInfo objects
            faces = []
            for det in detections:
                face = FaceInfo(
                    x=det.x,
                    y=det.y,
                    width=det.width,
                    height=det.height,
                    confidence=det.confidence,
                    yaw=det.yaw,
                    pitch=det.pitch,
                    roll=det.roll,
                    is_frontal=det.is_frontal,
                )
                faces.append(face)
            
            return faces
            
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return []

    def check_face_quality(
        self,
        frame: np.ndarray,
        face: FaceInfo,
        min_brightness: float = 50.0,
        min_sharpness: float = 30.0,
    ) -> bool:
        """Check if face quality is sufficient"""
        if self.detector is None:
            return False

        try:
            height, width = frame.shape[:2]
            frame_bytes = frame.tobytes()
            
            # Create FaceDetection object for Rust
            rust_face = FaceDetection()
            rust_face.x = face.x
            rust_face.y = face.y
            rust_face.width = face.width
            rust_face.height = face.height
            
            return self.detector.check_face_quality(
                frame_data=list(frame_bytes),
                width=width,
                height=height,
                face=rust_face,
                min_brightness=min_brightness,
                min_sharpness=min_sharpness,
            )
            
        except Exception as e:
            logger.error(f"Face quality check error: {e}")
            return False

    def extract_face_image(self, frame: np.ndarray, face: FaceInfo) -> Optional[np.ndarray]:
        """Extract face region from frame"""
        try:
            y1 = max(0, face.y)
            y2 = min(frame.shape[0], face.y + face.height)
            x1 = max(0, face.x)
            x2 = min(frame.shape[1], face.x + face.width)
            
            face_img = frame[y1:y2, x1:x2]
            return face_img
            
        except Exception as e:
            logger.error(f"Face extraction error: {e}")
            return None

    def calculate_face_distance(self, face1: FaceInfo, face2: FaceInfo) -> float:
        """Calculate distance between two faces (for tracking)"""
        center1_x = face1.x + face1.width / 2
        center1_y = face1.y + face1.height / 2
        center2_x = face2.x + face2.width / 2
        center2_y = face2.y + face2.height / 2
        
        distance = np.sqrt(
            (center1_x - center2_x) ** 2 + (center1_y - center2_y) ** 2
        )
        return distance

    def is_same_face(
        self, face1: FaceInfo, face2: FaceInfo, threshold: float = 50.0
    ) -> bool:
        """Check if two detections are the same face"""
        distance = self.calculate_face_distance(face1, face2)
        size_diff = abs(face1.width - face2.width) + abs(face1.height - face2.height)
        
        return distance < threshold and size_diff < 30
