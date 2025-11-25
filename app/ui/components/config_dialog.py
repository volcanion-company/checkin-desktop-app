"""
Configuration Dialog - Settings UI
"""
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QPushButton,
    QTabWidget,
    QWidget,
    QDialogButtonBox,
)
from PySide6.QtCore import Qt


class ConfigDialog(QDialog):
    """Configuration dialog"""

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        
        self.config = config.copy()
        self._setup_ui()
        self._load_config()

    def _setup_ui(self):
        """Setup UI"""
        self.setWindowTitle("Settings")
        self.setMinimumWidth(500)
        
        layout = QVBoxLayout(self)
        
        # Tab widget
        tabs = QTabWidget()
        
        # Camera tab
        camera_tab = self._create_camera_tab()
        tabs.addTab(camera_tab, "Camera")
        
        # Face detection tab
        face_tab = self._create_face_tab()
        tabs.addTab(face_tab, "Face Detection")
        
        # Server tab
        server_tab = self._create_server_tab()
        tabs.addTab(server_tab, "Server")
        
        # Check-in tab
        checkin_tab = self._create_checkin_tab()
        tabs.addTab(checkin_tab, "Check-in")
        
        layout.addWidget(tabs)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)

    def _create_camera_tab(self) -> QWidget:
        """Create camera settings tab"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self.camera_device = QSpinBox()
        self.camera_device.setRange(0, 10)
        layout.addRow("Device ID:", self.camera_device)
        
        self.camera_width = QSpinBox()
        self.camera_width.setRange(320, 1920)
        self.camera_width.setSingleStep(160)
        layout.addRow("Width:", self.camera_width)
        
        self.camera_height = QSpinBox()
        self.camera_height.setRange(240, 1080)
        self.camera_height.setSingleStep(120)
        layout.addRow("Height:", self.camera_height)
        
        self.camera_fps = QSpinBox()
        self.camera_fps.setRange(15, 60)
        layout.addRow("FPS:", self.camera_fps)
        
        self.min_brightness = QSpinBox()
        self.min_brightness.setRange(0, 255)
        layout.addRow("Min Brightness:", self.min_brightness)
        
        self.min_sharpness = QSpinBox()
        self.min_sharpness.setRange(0, 100)
        layout.addRow("Min Sharpness:", self.min_sharpness)
        
        return widget

    def _create_face_tab(self) -> QWidget:
        """Create face detection settings tab"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self.head_pose_threshold = QDoubleSpinBox()
        self.head_pose_threshold.setRange(0, 90)
        self.head_pose_threshold.setSuffix("°")
        layout.addRow("Head Pose Threshold:", self.head_pose_threshold)
        
        self.confidence_threshold = QDoubleSpinBox()
        self.confidence_threshold.setRange(0.0, 1.0)
        self.confidence_threshold.setSingleStep(0.1)
        layout.addRow("Confidence Threshold:", self.confidence_threshold)
        
        self.detection_interval = QSpinBox()
        self.detection_interval.setRange(50, 1000)
        self.detection_interval.setSuffix(" ms")
        layout.addRow("Detection Interval:", self.detection_interval)
        
        return widget

    def _create_server_tab(self) -> QWidget:
        """Create server settings tab"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self.server_url = QLineEdit()
        layout.addRow("Server URL:", self.server_url)
        
        self.api_endpoint = QLineEdit()
        layout.addRow("API Endpoint:", self.api_endpoint)
        
        self.ws_url = QLineEdit()
        layout.addRow("WebSocket URL:", self.ws_url)
        
        self.timeout = QSpinBox()
        self.timeout.setRange(1, 60)
        self.timeout.setSuffix(" s")
        layout.addRow("Timeout:", self.timeout)
        
        self.retry_attempts = QSpinBox()
        self.retry_attempts.setRange(1, 10)
        layout.addRow("Retry Attempts:", self.retry_attempts)
        
        self.ssl_verify = QCheckBox("Verify SSL Certificate")
        layout.addRow("", self.ssl_verify)
        
        return widget

    def _create_checkin_tab(self) -> QWidget:
        """Create check-in settings tab"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self.capture_delay = QSpinBox()
        self.capture_delay.setRange(100, 5000)
        self.capture_delay.setSuffix(" ms")
        layout.addRow("Capture Delay:", self.capture_delay)
        
        self.cooldown = QSpinBox()
        self.cooldown.setRange(1, 60)
        self.cooldown.setSuffix(" s")
        layout.addRow("Cooldown:", self.cooldown)
        
        self.debounce = QSpinBox()
        self.debounce.setRange(100, 2000)
        self.debounce.setSuffix(" ms")
        layout.addRow("Debounce:", self.debounce)
        
        self.auto_capture = QCheckBox("Enable Auto Capture")
        layout.addRow("", self.auto_capture)
        
        self.offline_mode = QCheckBox("Enable Offline Mode")
        layout.addRow("", self.offline_mode)
        
        return widget

    def _load_config(self):
        """Load configuration values"""
        # Camera
        camera = self.config.get("camera", {})
        self.camera_device.setValue(camera.get("device_id", 0))
        self.camera_width.setValue(camera.get("width", 1280))
        self.camera_height.setValue(camera.get("height", 720))
        self.camera_fps.setValue(camera.get("fps", 30))
        self.min_brightness.setValue(camera.get("min_brightness", 50))
        self.min_sharpness.setValue(camera.get("min_sharpness", 30))
        
        # Face detection
        face = self.config.get("face_detection", {})
        self.head_pose_threshold.setValue(face.get("head_pose_threshold", 25.0))
        self.confidence_threshold.setValue(face.get("confidence_threshold", 0.7))
        self.detection_interval.setValue(face.get("detection_interval_ms", 100))
        
        # Server
        server = self.config.get("server", {})
        self.server_url.setText(server.get("base_url", ""))
        self.api_endpoint.setText(server.get("api_endpoint", ""))
        self.ws_url.setText(server.get("websocket_url", ""))
        self.timeout.setValue(server.get("timeout_seconds", 10))
        self.retry_attempts.setValue(server.get("retry_attempts", 3))
        self.ssl_verify.setChecked(server.get("enable_ssl_verify", True))
        
        # Check-in
        checkin = self.config.get("checkin", {})
        self.capture_delay.setValue(checkin.get("capture_delay_ms", 500))
        self.cooldown.setValue(checkin.get("cooldown_seconds", 5))
        self.debounce.setValue(checkin.get("debounce_duration_ms", 500))
        self.auto_capture.setChecked(checkin.get("enable_auto_capture", True))
        
        # Offline
        offline = self.config.get("offline", {})
        self.offline_mode.setChecked(offline.get("enable_offline_mode", True))

    def get_config(self) -> dict:
        """Get updated configuration"""
        config = self.config.copy()
        
        # Camera
        config["camera"]["device_id"] = self.camera_device.value()
        config["camera"]["width"] = self.camera_width.value()
        config["camera"]["height"] = self.camera_height.value()
        config["camera"]["fps"] = self.camera_fps.value()
        config["camera"]["min_brightness"] = self.min_brightness.value()
        config["camera"]["min_sharpness"] = self.min_sharpness.value()
        
        # Face detection
        config["face_detection"]["head_pose_threshold"] = self.head_pose_threshold.value()
        config["face_detection"]["confidence_threshold"] = self.confidence_threshold.value()
        config["face_detection"]["detection_interval_ms"] = self.detection_interval.value()
        
        # Server
        config["server"]["base_url"] = self.server_url.text()
        config["server"]["api_endpoint"] = self.api_endpoint.text()
        config["server"]["websocket_url"] = self.ws_url.text()
        config["server"]["timeout_seconds"] = self.timeout.value()
        config["server"]["retry_attempts"] = self.retry_attempts.value()
        config["server"]["enable_ssl_verify"] = self.ssl_verify.isChecked()
        
        # Check-in
        config["checkin"]["capture_delay_ms"] = self.capture_delay.value()
        config["checkin"]["cooldown_seconds"] = self.cooldown.value()
        config["checkin"]["debounce_duration_ms"] = self.debounce.value()
        config["checkin"]["enable_auto_capture"] = self.auto_capture.isChecked()
        
        # Offline
        config["offline"]["enable_offline_mode"] = self.offline_mode.isChecked()
        
        return config
