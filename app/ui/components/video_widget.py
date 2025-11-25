"""
Video Widget - Displays camera feed with face detection overlay
"""
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont
import numpy as np
from typing import List, Optional


class VideoWidget(QWidget):
    """Widget for displaying video feed"""

    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.current_frame: Optional[np.ndarray] = None
        self.detected_faces: List = []
        self.show_fps = True
        self.current_fps = 0.0
        
        self._setup_ui()

    def _setup_ui(self):
        """Setup UI components"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #000000;")
        self.image_label.setMinimumSize(640, 480)
        
        layout.addWidget(self.image_label)

    def update_frame(self, frame: np.ndarray):
        """Update video frame"""
        self.current_frame = frame.copy()
        self._render_frame()

    def update_faces(self, faces: List):
        """Update detected faces"""
        self.detected_faces = faces
        if self.current_frame is not None:
            self._render_frame()

    def set_fps(self, fps: float):
        """Set current FPS"""
        self.current_fps = fps

    def _render_frame(self):
        """Render frame with overlays"""
        if self.current_frame is None:
            return
        
        frame = self.current_frame.copy()
        
        # Draw face rectangles
        for face in self.detected_faces:
            x, y, w, h = face.x, face.y, face.width, face.height
            is_frontal = face.is_frontal
            
            # Choose color based on face orientation
            color = (0, 255, 0) if is_frontal else (255, 165, 0)
            
            # Draw rectangle
            import cv2
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            
            # Draw label
            label = f"ID:{face.face_id[:4]} ({face.confidence:.2f})"
            if is_frontal:
                label += " [FRONTAL]"
            
            cv2.putText(
                frame,
                label,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )
            
            # Draw head pose angles
            angle_text = f"Yaw:{face.yaw:.1f} Pitch:{face.pitch:.1f}"
            cv2.putText(
                frame,
                angle_text,
                (x, y + h + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1,
            )
        
        # Draw FPS counter
        if self.show_fps:
            import cv2
            fps_text = f"FPS: {self.current_fps:.1f}"
            cv2.putText(
                frame,
                fps_text,
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )
        
        # Convert to QImage
        height, width, channel = frame.shape
        bytes_per_line = 3 * width
        q_image = QImage(
            frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format_BGR888,
        )
        
        # Scale to fit label while maintaining aspect ratio
        pixmap = QPixmap.fromImage(q_image)
        scaled_pixmap = pixmap.scaled(
            self.image_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        
        self.image_label.setPixmap(scaled_pixmap)

    def clear(self):
        """Clear video display"""
        self.image_label.clear()
        self.current_frame = None
        self.detected_faces = []
