"""
Status Panel - Displays system status information
"""
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QGridLayout,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette


class StatusPanel(QWidget):
    """Panel showing system status"""

    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._setup_ui()

    def _setup_ui(self):
        """Setup UI components"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("System Status")
        title.setStyleSheet("font-weight: bold; font-size: 12pt;")
        layout.addWidget(title)
        
        # Status grid
        grid = QGridLayout()
        
        # Connection status
        grid.addWidget(QLabel("Server:"), 0, 0)
        self.connection_label = QLabel("Disconnected")
        self.connection_indicator = self._create_indicator()
        grid.addWidget(self.connection_label, 0, 1)
        grid.addWidget(self.connection_indicator, 0, 2)
        
        # Camera status
        grid.addWidget(QLabel("Camera:"), 1, 0)
        self.camera_label = QLabel("Stopped")
        self.camera_indicator = self._create_indicator()
        grid.addWidget(self.camera_label, 1, 1)
        grid.addWidget(self.camera_indicator, 1, 2)
        
        # FPS
        grid.addWidget(QLabel("FPS:"), 2, 0)
        self.fps_label = QLabel("0.0")
        grid.addWidget(self.fps_label, 2, 1, 1, 2)
        
        # Detected faces
        grid.addWidget(QLabel("Faces:"), 3, 0)
        self.faces_label = QLabel("0")
        grid.addWidget(self.faces_label, 3, 1, 1, 2)
        
        # Check-ins today
        grid.addWidget(QLabel("Check-ins:"), 4, 0)
        self.checkins_label = QLabel("0")
        grid.addWidget(self.checkins_label, 4, 1, 1, 2)
        
        # Queue size
        grid.addWidget(QLabel("Queue:"), 5, 0)
        self.queue_label = QLabel("0")
        grid.addWidget(self.queue_label, 5, 1, 1, 2)
        
        layout.addLayout(grid)
        layout.addStretch()

    def _create_indicator(self) -> QFrame:
        """Create status indicator (colored circle)"""
        indicator = QFrame()
        indicator.setFixedSize(12, 12)
        indicator.setStyleSheet("""
            QFrame {
                border-radius: 6px;
                background-color: #CC0000;
            }
        """)
        return indicator

    def update_status(self, stats: dict):
        """Update status display"""
        # Update FPS
        if "fps" in stats:
            self.fps_label.setText(f"{stats['fps']:.1f}")
        
        # Update faces
        if "faces" in stats:
            self.faces_label.setText(str(stats["faces"]))
        
        # Update check-ins
        if "checkins" in stats:
            self.checkins_label.setText(str(stats["checkins"]))
        
        # Update queue
        if "queue_size" in stats:
            self.queue_label.setText(str(stats["queue_size"]))
        
        # Update camera status
        if "camera_running" in stats:
            if stats["camera_running"]:
                self.camera_label.setText("Running")
                self.camera_indicator.setStyleSheet("""
                    QFrame {
                        border-radius: 6px;
                        background-color: #00CC00;
                    }
                """)
            else:
                self.camera_label.setText("Stopped")
                self.camera_indicator.setStyleSheet("""
                    QFrame {
                        border-radius: 6px;
                        background-color: #CC0000;
                    }
                """)

    def set_connection_status(self, status: str):
        """Set connection status"""
        self.connection_label.setText(status)
        
        if status.lower() == "connected":
            self.connection_indicator.setStyleSheet("""
                QFrame {
                    border-radius: 6px;
                    background-color: #00CC00;
                }
            """)
        else:
            self.connection_indicator.setStyleSheet("""
                QFrame {
                    border-radius: 6px;
                    background-color: #CC0000;
                }
            """)
