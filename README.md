# Check-in Desktop App 🎯

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![Rust](https://img.shields.io/badge/Rust-1.70+-orange.svg)](https://rust-lang.org)
[![PySide6](https://img.shields.io/badge/PySide6-6.6+-green.svg)](https://pypi.org/project/PySide6/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Ứng dụng Desktop đa nền tảng (Windows, Linux, macOS) cho check-in tự động qua nhận diện khuôn mặt. Sử dụng Python cho UI/logic nghiệp vụ và Rust cho xử lý hiệu năng cao.

## ✨ Tính năng chính

- 📷 **Camera Real-time**: Xử lý camera 30+ FPS với Rust backend
- 🤖 **Face Detection**: Phát hiện khuôn mặt với Haar Cascade + head pose estimation
- 🎯 **Auto Check-in**: Tự động chụp và gửi khi phát hiện khuôn mặt hợp lệ
- 🔌 **Offline Mode**: Queue offline với retry logic thông minh
- 🌐 **Real-time Sync**: WebSocket connection cho cập nhật tức thì
- 🖥️ **Cross-platform**: Windows, Linux, macOS

## 🏗️ Kiến trúc

```
┌─────────────────────────────────────────────────┐
│              PySide6 UI Layer                   │
│  (Main Window, Video Widget, Log Panel)         │
└────────────────┬────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────┐
│         Application Controller                  │
│  (Orchestrates services & business logic)       │
└─────┬──────────┬──────────┬───────────┬─────────┘
      │          │          │           │
┌─────▼───┐ ┌───▼────┐ ┌───▼─────┐ ┌──▼────────┐
│ Camera  │ │  Face  │ │ Checkin │ │   Queue   │
│ Service │ │ Service│ │ Service │ │  Service  │
└────┬────┘ └───┬────┘ └────┬────┘ └─────┬─────┘
     │          │           │            │
┌────▼──────────▼───────────▼────────────▼──────┐
│           Rust Performance Layer              │
│  • rust_camera_core    (High-speed capture)   │
│  • rust_face_detector  (Face detection)       │
│  • rust_scheduler      (Cooldown/debounce)    │
└───────────────────────────────────────────────┘
```

## 📂 Cấu trúc Project

```
checkin-desktop-app/
├── app/
│   ├── main.py                    # Entry point
│   ├── controller.py              # Application controller
│   ├── config/
│   │   └── app_config.json        # Configuration
│   ├── services/
│   │   ├── camera_service.py      # Camera management
│   │   ├── face_service.py        # Face detection
│   │   ├── checkin_service.py     # Server communication
│   │   └── queue_service.py       # Offline queue
│   ├── ui/
│   │   ├── main_window.py         # Main window
│   │   └── components/            # UI components
│   └── utils/
│       └── config_loader.py       # Config utilities
│
├── rust/
│   ├── rust_face_detector/        # Face detection (Rust)
│   ├── rust_camera_core/          # Camera core (Rust)
│   └── rust_scheduler/            # Scheduler (Rust)
│
├── build/
│   └── scripts/
│       ├── build-windows.ps1      # Windows build script
│       ├── build-linux.sh         # Linux build script
│       ├── build-macos.sh         # macOS build script
│       └── *.spec                 # PyInstaller specs
│
├── tests/                         # Unit tests
├── models/                        # ML models (Haar cascades)
├── data/                          # Runtime data
├── pyproject.toml                 # Python project config
├── Cargo.toml                     # Rust workspace config
└── README.md                      # This file
```

## 🚀 Cài đặt và Build

### Prerequisites

- **Python**: 3.9 hoặc mới hơn
- **Rust**: 1.70 hoặc mới hơn
- **OpenCV**: Cài đặt qua system package manager hoặc pip
- **Camera**: Webcam hoặc camera USB

### 1️⃣ Clone Repository

```bash
git clone https://github.com/volcanion-company/checkin-desktop-app.git
cd checkin-desktop-app
```

### 2️⃣ Cài đặt Dependencies

**Python dependencies:**

```bash
pip install -r requirements.txt
```

**Rust dependencies** (tự động download khi build):

```bash
cargo fetch
```

### 3️⃣ Build Rust Modules

```bash
# Build all Rust modules
cd rust/rust_face_detector && cargo build --release && cd ../..
cd rust/rust_camera_core && cargo build --release && cd ../..
cd rust/rust_scheduler && cargo build --release && cd ../..

# Build Python wheels với maturin
maturin develop
```

### 4️⃣ Chạy ứng dụng

```bash
python app/main.py
```

## 📦 Build Executable

### Windows

```powershell
# Build release executable
.\build\scripts\build-windows.ps1 -Release

# Output: dist/CheckinApp.exe
```

### Linux

```bash
# Build AppImage
chmod +x build/scripts/build-linux.sh
./build/scripts/build-linux.sh --release

# Output: dist/CheckinApp
```

### macOS

```bash
# Build app bundle
chmod +x build/scripts/build-macos.sh
./build/scripts/build-macos.sh --release

# Output: dist/CheckinApp.app
```

## ⚙️ Configuration

Chỉnh sửa `app/config/app_config.json`:

```json
{
  "camera": {
    "device_id": 0,
    "width": 1280,
    "height": 720,
    "fps": 30,
    "min_brightness": 50,
    "min_sharpness": 30
  },
  "face_detection": {
    "head_pose_threshold": 25.0,
    "confidence_threshold": 0.7,
    "detection_interval_ms": 100
  },
  "checkin": {
    "capture_delay_ms": 500,
    "cooldown_seconds": 5,
    "debounce_duration_ms": 500
  },
  "server": {
    "base_url": "https://your-api.com",
    "api_endpoint": "/api/face/identify",
    "websocket_url": "wss://your-api.com/ws/checkin"
  }
}
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific tests
pytest tests/test_queue_service.py
```

## 📡 API Integration

### HTTP API - Face Identification

**Endpoint:** `POST /api/face/identify`

**Request:**

```
Content-Type: multipart/form-data

file: image.jpeg (binary)
deviceId: string
timestamp: long
```

**Response:**

```json
{
  "success": true,
  "person": {
    "id": "12345",
    "name": "John Doe",
    "confidence": 0.95
  },
  "checkin_time": 1234567890
}
```

### WebSocket - Real-time Updates

**URL:** `wss://your-api.com/ws/checkin`

**Client → Server (Auth):**

```json
{
  "type": "auth",
  "deviceId": "device-uuid"
}
```

**Server → Client (Event):**

```json
{
  "type": "checkin_confirmed",
  "person_id": "12345",
  "timestamp": 1234567890
}
```

## 🔧 Development

### Project Structure

- **app/**: Python application code
  - `services/`: Business logic services
  - `ui/`: PySide6 UI components
  - `utils/`: Utility functions
- **rust/**: High-performance Rust modules
- **tests/**: Unit and integration tests

### Rust Modules

1. **rust_face_detector**: Face detection với Haar Cascade
2. **rust_camera_core**: High-performance camera capture
3. **rust_scheduler**: Debounce và cooldown logic

### Adding New Features

1. **Service Layer**: Thêm vào `app/services/`
2. **UI Component**: Thêm vào `app/ui/components/`
3. **Rust Module**: Tạo new crate trong `rust/`

## 🔍 Workflow

```
1. Camera Start
   ↓
2. Frame Capture (30 FPS)
   ↓
3. Face Detection (100ms interval)
   ↓
4. Quality Check (brightness, sharpness)
   ↓
5. Debounce Check (500ms stable)
   ↓
6. Cooldown Check (5s per face)
   ↓
7. Capture & Submit
   ↓
8. HTTP POST to Server
   ↓
9. Response / Offline Queue
```

## 📊 Performance

- **FPS**: 30+ frames per second
- **Detection Latency**: < 100ms
- **Memory Usage**: ~200MB (idle), ~400MB (active)
- **CPU Usage**: ~15-25% (with GPU: ~5-10%)

## 🐛 Troubleshooting

### Camera không mở được

```bash
# Kiểm tra camera device
ls /dev/video* (Linux)
# Thử device_id khác: 0, 1, 2...
```

### Rust module import error

```bash
# Rebuild và reinstall
maturin develop --release
```

### OpenCV not found

```bash
# Ubuntu/Debian
sudo apt-get install libopencv-dev python3-opencv

# macOS
brew install opencv

# Windows
pip install opencv-python
```

## 📝 License

MIT License - xem [LICENSE](LICENSE) để biết thêm chi tiết.

## 👥 Contributors

- **Volcanion Company** - Initial work

## 🙏 Acknowledgments

- OpenCV cho face detection models
- Rust community cho PyO3
- PySide6 team cho Qt bindings

## 📮 Support

- **Issues**: [GitHub Issues](https://github.com/volcanion-company/checkin-desktop-app/issues)
- **Email**: support@volcanion.com

---

Made with ❤️ by Volcanion Company
