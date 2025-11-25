# Architecture Documentation

## System Overview

Check-in Desktop App là ứng dụng hybrid Python + Rust được thiết kế với clean architecture pattern.

## Layers

### 1. Presentation Layer (UI)
- **Framework**: PySide6 (Qt for Python)
- **Components**:
  - `MainWindow`: Cửa sổ chính
  - `VideoWidget`: Hiển thị camera feed
  - `LogPanel`: System logs
  - `StatusPanel`: System status
  - `ConfigDialog`: Settings

### 2. Application Layer (Controller)
- **AppController**: Điều phối tất cả services
- **Responsibilities**:
  - Camera lifecycle management
  - Face detection coordination
  - Check-in submission
  - Offline queue management

### 3. Business Logic Layer (Services)
- **CameraService**: Camera capture và streaming
- **FaceService**: Face detection và quality check
- **CheckinService**: Server communication (HTTP + WebSocket)
- **QueueService**: Offline queue với SQLite

### 4. Performance Layer (Rust)
- **rust_camera_core**: High-speed camera capture
- **rust_face_detector**: Face detection với OpenCV bindings
- **rust_scheduler**: Debounce và cooldown logic

## Data Flow

```
┌──────────────┐
│   Camera     │ (30 FPS)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Frame Buffer │ (Queue<Frame>)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│Face Detector │ (100ms interval)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│Quality Check │ (brightness, sharpness)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Scheduler   │ (debounce + cooldown)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Submit API   │ (HTTP POST)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Success?   │
└──┬───────┬───┘
   │       │
  Yes      No
   │       │
   ▼       ▼
[Done]  [Queue]
```

## Threading Model

### Main Thread
- UI event loop (Qt)
- User interactions
- Rendering

### Processing Thread
- Frame capture loop
- Face detection
- Quality checks
- API submissions

### Background Threads
- WebSocket connection
- Offline queue retry
- Logging

## State Management

### Application States
- **IDLE**: Chờ khởi động
- **CAMERA_STARTING**: Đang mở camera
- **RUNNING**: Hoạt động bình thường
- **PAUSED**: Tạm dừng
- **STOPPING**: Đang tắt
- **ERROR**: Lỗi

### Face States
- **DETECTED**: Phát hiện khuôn mặt mới
- **DEBOUNCING**: Đang kiểm tra stability
- **READY**: Sẵn sàng chụp
- **CAPTURING**: Đang chụp
- **COOLDOWN**: Chờ cooldown

## Error Handling

### Retry Strategy
```python
# Exponential backoff
retry_delay = base_delay * (2 ** attempt)
max_retries = 5
```

### Offline Mode
- Lưu failed submissions vào SQLite
- Retry khi network khả dụng
- Auto-cleanup old entries

## Performance Optimizations

### Rust Side
- Zero-copy frame passing
- Lock-free queues (crossbeam)
- Parallel processing (rayon)
- Memory pooling

### Python Side
- Frame buffering
- Lazy evaluation
- Async I/O (WebSocket)
- Connection pooling

## Security

### Data Protection
- HTTPS only
- SSL certificate verification
- No local face data storage
- Temporary files cleanup

### Privacy
- Face images deleted after submission
- No persistent identification
- Configurable data retention

## Scalability

### Horizontal Scaling
- Multiple devices → Same backend
- Device ID based routing
- Independent queues

### Vertical Scaling
- Configurable worker threads
- Adjustable buffer sizes
- GPU acceleration support

## Extension Points

### Adding New Detectors
```rust
// rust/rust_face_detector/src/lib.rs
pub trait FaceDetector {
    fn detect(&self, frame: &Mat) -> Vec<Detection>;
}
```

### Adding New Services
```python
# app/services/new_service.py
class NewService:
    def __init__(self, config):
        pass
    
    def process(self):
        pass
```

### Custom UI Components
```python
# app/ui/components/custom_widget.py
from PySide6.QtWidgets import QWidget

class CustomWidget(QWidget):
    pass
```

## Monitoring

### Metrics Collected
- FPS (frames per second)
- Detection latency
- API response time
- Queue size
- Error rate

### Logging Levels
- **DEBUG**: Detailed debugging info
- **INFO**: General information
- **WARNING**: Warning messages
- **ERROR**: Error messages
- **CRITICAL**: Critical errors

## Deployment

### Windows
- Single EXE with embedded dependencies
- Auto-update support
- Silent installation

### Linux
- AppImage (portable)
- .deb package (Debian/Ubuntu)
- Snap package

### macOS
- .app bundle
- DMG installer
- Code signing

## Configuration Management

### Config Hierarchy
1. Default config (hardcoded)
2. app_config.json
3. Environment variables
4. Command-line arguments

### Hot Reload
- Config changes apply on save
- No restart required for most settings

## Testing Strategy

### Unit Tests
- Service layer tests
- Utility function tests
- Rust module tests

### Integration Tests
- End-to-end workflows
- API mocking
- Camera simulation

### Performance Tests
- FPS benchmarks
- Memory profiling
- Latency measurements
