# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-11-25

### Added
- Initial release of Check-in Desktop App
- Cross-platform support (Windows, Linux, macOS)
- Real-time face detection with Haar Cascade
- Head pose estimation for frontal face detection
- High-performance camera capture with Rust backend
- Auto check-in with debounce and cooldown logic
- Offline queue with SQLite storage
- WebSocket real-time updates
- PySide6 UI with video preview and logs
- Configuration management
- Build scripts for all platforms
- Comprehensive documentation

### Features
- 30+ FPS camera streaming
- Sub-100ms face detection
- Quality checks (brightness, sharpness)
- Automatic retry with exponential backoff
- Clean architecture with service layer
- Extensive logging with loguru
- Unit tests for critical components

### Rust Modules
- `rust_face_detector` - Face detection with OpenCV
- `rust_camera_core` - High-speed camera capture
- `rust_scheduler` - Debounce and cooldown logic

### Python Services
- `CameraService` - Camera management
- `FaceService` - Face detection and quality check
- `CheckinService` - Server communication
- `QueueService` - Offline queue management

### UI Components
- Main window with video preview
- Log panel with color-coded messages
- Status panel with real-time metrics
- Configuration dialog
- FPS counter and face overlay

## [Unreleased]

### Planned
- GPU acceleration for face detection
- Deep learning models (MTCNN, FaceNet)
- Auto-update mechanism
- Multiple camera support
- Face tracking and ID persistence
- Advanced analytics dashboard
- Mobile companion app
