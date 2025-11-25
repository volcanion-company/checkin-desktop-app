"""
Camera Service - Manages camera capture and frame processing
"""
import time
from typing import Optional, Callable
from loguru import logger
import numpy as np

try:
    from rust_camera_core import CameraCapture, CameraFrame
except ImportError:
    logger.warning("Rust camera core not available, using fallback OpenCV implementation")
    CameraCapture = None
    CameraFrame = None

import cv2


class CameraService:
    """High-performance camera service with Rust backend"""

    def __init__(
        self,
        device_id: int = 0,
        width: int = 1280,
        height: int = 720,
        fps: float = 30.0,
        buffer_size: int = 10,
    ):
        self.device_id = device_id
        self.width = width
        self.height = height
        self.fps = fps
        self.buffer_size = buffer_size
        
        self.camera: Optional[CameraCapture] = None
        self.fallback_camera: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.frame_callback: Optional[Callable] = None
        self.use_rust = CameraCapture is not None
        
        self._frame_count = 0
        self._last_fps_time = time.time()
        self._current_fps = 0.0

    def start(self) -> bool:
        """Start camera capture"""
        try:
            if self.use_rust:
                self._start_rust_camera()
            else:
                self._start_opencv_camera()
            
            self.is_running = True
            logger.info(f"Camera started: {self.width}x{self.height} @ {self.fps} FPS")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start camera: {e}")
            return False

    def _start_rust_camera(self):
        """Start Rust-based camera"""
        self.camera = CameraCapture(
            device_id=self.device_id,
            width=self.width,
            height=self.height,
            fps=self.fps,
            buffer_size=self.buffer_size,
        )
        self.camera.start()

    def _start_opencv_camera(self):
        """Start OpenCV fallback camera"""
        self.fallback_camera = cv2.VideoCapture(self.device_id)
        self.fallback_camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.fallback_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.fallback_camera.set(cv2.CAP_PROP_FPS, self.fps)
        
        if not self.fallback_camera.isOpened():
            raise RuntimeError("Failed to open camera")

    def stop(self):
        """Stop camera capture"""
        self.is_running = False
        
        if self.camera:
            self.camera.stop()
            self.camera.release()
            self.camera = None
        
        if self.fallback_camera:
            self.fallback_camera.release()
            self.fallback_camera = None
        
        logger.info("Camera stopped")

    def get_frame(self) -> Optional[np.ndarray]:
        """Get the latest frame as numpy array"""
        if not self.is_running:
            return None

        try:
            if self.use_rust and self.camera:
                return self._get_rust_frame()
            elif self.fallback_camera:
                return self._get_opencv_frame()
        except Exception as e:
            logger.error(f"Error getting frame: {e}")
        
        return None

    def _get_rust_frame(self) -> Optional[np.ndarray]:
        """Get frame from Rust camera"""
        frame = self.camera.get_frame()
        if frame is None:
            return None
        
        # Convert to numpy array
        data = np.frombuffer(frame.data, dtype=np.uint8)
        img = data.reshape((frame.height, frame.width, frame.channels))
        
        self._update_fps()
        return img

    def _get_opencv_frame(self) -> Optional[np.ndarray]:
        """Get frame from OpenCV camera"""
        ret, frame = self.fallback_camera.read()
        if not ret:
            return None
        
        self._update_fps()
        return frame

    def _update_fps(self):
        """Update FPS counter"""
        self._frame_count += 1
        current_time = time.time()
        elapsed = current_time - self._last_fps_time
        
        if elapsed >= 1.0:
            self._current_fps = self._frame_count / elapsed
            self._frame_count = 0
            self._last_fps_time = current_time

    def get_fps(self) -> float:
        """Get current FPS"""
        return self._current_fps

    def get_properties(self) -> dict:
        """Get camera properties"""
        if self.use_rust and self.camera:
            width, height, fps = self.camera.get_properties()
            return {
                "width": width,
                "height": height,
                "fps": fps,
                "backend": "Rust",
            }
        elif self.fallback_camera:
            return {
                "width": int(self.fallback_camera.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(self.fallback_camera.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": self.fallback_camera.get(cv2.CAP_PROP_FPS),
                "backend": "OpenCV",
            }
        return {}

    def set_frame_callback(self, callback: Callable):
        """Set callback for frame processing"""
        self.frame_callback = callback

    def is_healthy(self) -> bool:
        """Check if camera is healthy"""
        if not self.is_running:
            return False
        
        # Check if we're getting frames
        frame = self.get_frame()
        return frame is not None

    def __del__(self):
        """Cleanup on destruction"""
        self.stop()
