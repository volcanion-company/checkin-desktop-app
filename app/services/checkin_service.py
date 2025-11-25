"""
Check-in Service - Manages communication with backend server
"""
import time
import uuid
from typing import Optional, Dict, Any, Callable
from pathlib import Path
import requests
import websocket
import threading
from loguru import logger
import json


class CheckinService:
    """Manages check-in operations and server communication"""

    def __init__(
        self,
        base_url: str,
        api_endpoint: str,
        websocket_url: str,
        timeout: int = 10,
        retry_attempts: int = 3,
        retry_backoff: int = 2,
        ssl_verify: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_endpoint = api_endpoint
        self.websocket_url = websocket_url
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.retry_backoff = retry_backoff
        self.ssl_verify = ssl_verify
        
        self.device_id = self._generate_device_id()
        self.ws: Optional[websocket.WebSocketApp] = None
        self.ws_thread: Optional[threading.Thread] = None
        self.is_connected = False
        
        self.on_checkin_result: Optional[Callable] = None
        self.on_connection_change: Optional[Callable] = None
        self.on_server_message: Optional[Callable] = None

    def _generate_device_id(self) -> str:
        """Generate unique device ID"""
        import platform
        import socket
        
        hostname = socket.gethostname()
        system = platform.system()
        machine = platform.machine()
        
        device_info = f"{hostname}_{system}_{machine}"
        device_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, device_info))
        
        logger.info(f"Device ID: {device_id}")
        return device_id

    def submit_checkin(
        self, face_image: bytes, metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Submit check-in to server"""
        url = f"{self.base_url}{self.api_endpoint}"
        
        # Prepare multipart form data
        files = {"file": ("image.jpg", face_image, "image/jpeg")}
        
        data = {
            "deviceId": self.device_id,
            "timestamp": int(time.time() * 1000),
        }
        
        if metadata:
            data.update(metadata)
        
        # Retry logic
        for attempt in range(self.retry_attempts):
            try:
                logger.info(f"Submitting check-in (attempt {attempt + 1}/{self.retry_attempts})")
                
                response = requests.post(
                    url,
                    files=files,
                    data=data,
                    timeout=self.timeout,
                    verify=self.ssl_verify,
                )
                
                response.raise_for_status()
                result = response.json()
                
                logger.info(f"Check-in successful: {result}")
                
                if self.on_checkin_result:
                    self.on_checkin_result(result)
                
                return {
                    "success": True,
                    "data": result,
                    "error": None,
                }
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Check-in attempt {attempt + 1} failed: {e}")
                
                if attempt < self.retry_attempts - 1:
                    time.sleep(self.retry_backoff * (attempt + 1))
                else:
                    return {
                        "success": False,
                        "data": None,
                        "error": str(e),
                    }
        
        return {
            "success": False,
            "data": None,
            "error": "Max retries exceeded",
        }

    def connect_websocket(self):
        """Connect to WebSocket for real-time updates"""
        if self.ws_thread and self.ws_thread.is_alive():
            logger.warning("WebSocket already connected")
            return
        
        def on_open(ws):
            logger.info("WebSocket connected")
            self.is_connected = True
            if self.on_connection_change:
                self.on_connection_change(True)
            
            # Send authentication
            ws.send(json.dumps({
                "type": "auth",
                "deviceId": self.device_id,
            }))
        
        def on_message(ws, message):
            try:
                data = json.loads(message)
                logger.info(f"WebSocket message: {data}")
                
                if self.on_server_message:
                    self.on_server_message(data)
                    
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
        
        def on_error(ws, error):
            logger.error(f"WebSocket error: {error}")
        
        def on_close(ws, close_status_code, close_msg):
            logger.info(f"WebSocket closed: {close_status_code} - {close_msg}")
            self.is_connected = False
            if self.on_connection_change:
                self.on_connection_change(False)
            
            # Auto-reconnect after delay
            time.sleep(5)
            if self.ws:  # Only reconnect if not explicitly closed
                self.connect_websocket()
        
        self.ws = websocket.WebSocketApp(
            self.websocket_url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
        )
        
        self.ws_thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self.ws_thread.start()

    def disconnect_websocket(self):
        """Disconnect WebSocket"""
        if self.ws:
            self.ws.close()
            self.ws = None
        
        if self.ws_thread:
            self.ws_thread = None
        
        self.is_connected = False
        logger.info("WebSocket disconnected")

    def check_connection(self) -> bool:
        """Check if server is reachable"""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=5,
                verify=self.ssl_verify,
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return False

    def get_device_info(self) -> Dict[str, str]:
        """Get device information"""
        import platform
        
        return {
            "device_id": self.device_id,
            "platform": platform.system(),
            "version": platform.version(),
            "machine": platform.machine(),
            "python_version": platform.python_version(),
        }
