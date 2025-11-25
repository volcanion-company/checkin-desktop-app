"""
Main Window - PySide6 UI for Check-in App
"""
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QStatusBar,
    QGroupBox,
    QGridLayout,
    QSplitter,
)
from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QImage, QPixmap, QColor
import numpy as np
from typing import Optional
from loguru import logger

from .components.video_widget import VideoWidget
from .components.log_panel import LogPanel
from .components.status_panel import StatusPanel
from .components.config_dialog import ConfigDialog


class MainWindow(QMainWindow):
    """Main application window"""

    # Signals
    frame_ready = Signal(np.ndarray)
    face_detected = Signal(list)
    checkin_completed = Signal(dict)
    connection_changed = Signal(bool)

    def __init__(self, app_controller):
        super().__init__()
        
        self.app_controller = app_controller
        self.is_camera_running = False
        
        self._setup_ui()
        self._setup_timers()
        self._connect_signals()

    def _setup_ui(self):
        """Setup user interface"""
        self.setWindowTitle("Check-in Desktop App v1.0")
        self.setMinimumSize(1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel: Video preview
        left_panel = self._create_video_panel()
        
        # Right panel: Status and logs
        right_panel = self._create_control_panel()
        
        # Splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(splitter)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _create_video_panel(self) -> QWidget:
        """Create video preview panel"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Video widget
        self.video_widget = VideoWidget()
        layout.addWidget(self.video_widget)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("Start Camera")
        self.start_btn.clicked.connect(self._on_start_camera)
        
        self.stop_btn = QPushButton("Stop Camera")
        self.stop_btn.clicked.connect(self._on_stop_camera)
        self.stop_btn.setEnabled(False)
        
        self.config_btn = QPushButton("Settings")
        self.config_btn.clicked.connect(self._on_show_config)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.stop_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.config_btn)
        
        layout.addLayout(button_layout)
        
        return panel

    def _create_control_panel(self) -> QWidget:
        """Create control panel with status and logs"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Status panel
        self.status_panel = StatusPanel()
        layout.addWidget(self.status_panel)
        
        # Log panel
        log_group = QGroupBox("System Log")
        log_layout = QVBoxLayout()
        self.log_panel = LogPanel()
        log_layout.addWidget(self.log_panel)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # Check-in history
        history_group = QGroupBox("Check-in History")
        history_layout = QVBoxLayout()
        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setMaximumHeight(200)
        history_layout.addWidget(self.history_text)
        history_group.setLayout(history_layout)
        layout.addWidget(history_group)
        
        return panel

    def _setup_timers(self):
        """Setup update timers"""
        # Frame update timer
        self.frame_timer = QTimer()
        self.frame_timer.timeout.connect(self._update_frame)
        self.frame_timer.setInterval(33)  # ~30 FPS
        
        # Status update timer
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.setInterval(1000)  # 1 second
        self.status_timer.start()

    def _connect_signals(self):
        """Connect signals and slots"""
        self.frame_ready.connect(self.video_widget.update_frame)
        self.face_detected.connect(self._on_faces_detected)
        self.checkin_completed.connect(self._on_checkin_completed)
        self.connection_changed.connect(self._on_connection_changed)

    @Slot()
    def _on_start_camera(self):
        """Start camera capture"""
        if self.app_controller.start_camera():
            self.is_camera_running = True
            self.frame_timer.start()
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.status_bar.showMessage("Camera started")
            self.log_panel.add_log("Camera started", "info")
        else:
            self.status_bar.showMessage("Failed to start camera")
            self.log_panel.add_log("Failed to start camera", "error")

    @Slot()
    def _on_stop_camera(self):
        """Stop camera capture"""
        self.app_controller.stop_camera()
        self.is_camera_running = False
        self.frame_timer.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_bar.showMessage("Camera stopped")
        self.log_panel.add_log("Camera stopped", "info")

    @Slot()
    def _on_show_config(self):
        """Show configuration dialog"""
        dialog = ConfigDialog(self.app_controller.config, self)
        if dialog.exec():
            config = dialog.get_config()
            self.app_controller.update_config(config)
            self.log_panel.add_log("Configuration updated", "info")

    @Slot()
    def _update_frame(self):
        """Update video frame"""
        if not self.is_camera_running:
            return
        
        frame = self.app_controller.get_current_frame()
        if frame is not None:
            self.frame_ready.emit(frame)

    @Slot()
    def _update_status(self):
        """Update status information"""
        stats = self.app_controller.get_statistics()
        self.status_panel.update_status(stats)

    @Slot(list)
    def _on_faces_detected(self, faces):
        """Handle face detection event"""
        self.video_widget.update_faces(faces)
        if faces:
            self.log_panel.add_log(f"Detected {len(faces)} face(s)", "debug")

    @Slot(dict)
    def _on_checkin_completed(self, result):
        """Handle check-in completion"""
        if result.get("success"):
            message = f"Check-in successful: {result.get('data', {})}"
            self.log_panel.add_log(message, "success")
            self.history_text.append(f"[{self._get_timestamp()}] {message}")
        else:
            message = f"Check-in failed: {result.get('error', 'Unknown error')}"
            self.log_panel.add_log(message, "error")

    @Slot(bool)
    def _on_connection_changed(self, connected):
        """Handle connection status change"""
        if connected:
            self.status_panel.set_connection_status("Connected")
            self.log_panel.add_log("Server connected", "success")
        else:
            self.status_panel.set_connection_status("Disconnected")
            self.log_panel.add_log("Server disconnected", "warning")

    def _get_timestamp(self) -> str:
        """Get formatted timestamp"""
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")

    def closeEvent(self, event):
        """Handle window close event"""
        if self.is_camera_running:
            self.app_controller.stop_camera()
        
        self.app_controller.shutdown()
        event.accept()
