"""
Configuration Loader - Handles loading and saving configuration
"""
import json
from pathlib import Path
from typing import Dict, Any
from loguru import logger


class ConfigLoader:
    """Configuration loader and saver"""

    @staticmethod
    def load(config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        path = Path(config_path)
        
        if not path.exists():
            logger.warning(f"Config file not found: {config_path}")
            return ConfigLoader._get_default_config()
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            return ConfigLoader._get_default_config()

    @staticmethod
    def save(config_path: str, config: Dict[str, Any]):
        """Save configuration to JSON file"""
        path = Path(config_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            logger.info(f"Configuration saved to {config_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")

    @staticmethod
    def _get_default_config() -> Dict[str, Any]:
        """Get default configuration"""
        return {
            "app": {
                "name": "Check-in Desktop App",
                "version": "1.0.0",
                "log_level": "INFO",
            },
            "camera": {
                "device_id": 0,
                "width": 1280,
                "height": 720,
                "fps": 30,
                "min_brightness": 50,
                "min_sharpness": 30,
            },
            "face_detection": {
                "model_path": "models/haarcascade_frontalface_default.xml",
                "eye_cascade_path": "models/haarcascade_eye.xml",
                "min_face_size": [80, 80],
                "scale_factor": 1.1,
                "min_neighbors": 5,
                "head_pose_threshold": 25.0,
                "confidence_threshold": 0.7,
                "detection_interval_ms": 100,
            },
            "checkin": {
                "capture_delay_ms": 500,
                "cooldown_seconds": 5,
                "debounce_duration_ms": 500,
                "enable_auto_capture": True,
            },
            "server": {
                "base_url": "https://api.example.com",
                "api_endpoint": "/api/face/identify",
                "websocket_url": "wss://api.example.com/ws/checkin",
                "timeout_seconds": 10,
                "retry_attempts": 3,
                "enable_ssl_verify": True,
            },
            "offline": {
                "enable_offline_mode": True,
                "queue_max_size": 100,
                "queue_storage_path": "data/offline_queue.db",
                "retry_interval_seconds": 30,
                "max_retry_attempts": 5,
            },
            "ui": {
                "window_width": 1200,
                "window_height": 800,
                "show_fps_counter": True,
            },
        }
