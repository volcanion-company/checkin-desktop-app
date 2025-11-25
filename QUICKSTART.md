# Quick Start Guide

## 🚀 Cài đặt nhanh

### Bước 1: Clone repository

```bash
git clone https://github.com/volcanion-company/checkin-desktop-app.git
cd checkin-desktop-app
```

### Bước 2: Cài đặt dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Rust (nếu chưa có)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

### Bước 3: Build Rust modules

```bash
# Install maturin
pip install maturin

# Build and install Rust modules
cd rust/rust_face_detector && maturin develop --release && cd ../..
cd rust/rust_camera_core && maturin develop --release && cd ../..
cd rust/rust_scheduler && maturin develop --release && cd ../..
```

### Bước 4: Cấu hình

Chỉnh sửa `app/config/app_config.json`:

```json
{
  "server": {
    "base_url": "https://your-api-server.com",
    "api_endpoint": "/api/face/identify",
    "websocket_url": "wss://your-api-server.com/ws/checkin"
  }
}
```

### Bước 5: Chạy ứng dụng

```bash
python app/main.py
```

## 📖 Cách sử dụng

1. **Start Camera**: Click nút "Start Camera"
2. **Đứng trước camera**: Ứng dụng tự động phát hiện khuôn mặt
3. **Check-in tự động**: Khi khuôn mặt hợp lệ được phát hiện, ứng dụng tự động chụp và gửi
4. **Xem logs**: Kiểm tra panel bên phải để xem trạng thái check-in

## 🔧 Troubleshooting

### Camera không hoạt động

- Kiểm tra camera có được kết nối không
- Thử thay đổi `device_id` trong config (0, 1, 2...)
- Cấp quyền camera cho ứng dụng

### Lỗi import Rust modules

```bash
# Rebuild modules
maturin develop --release
```

### Server connection failed

- Kiểm tra URL trong config
- Kiểm tra kết nối internet
- Xem logs để biết chi tiết lỗi

## 📚 Tài liệu đầy đủ

- [README.md](README.md) - Tổng quan dự án
- [ARCHITECTURE.md](ARCHITECTURE.md) - Kiến trúc hệ thống
- [DEPLOYMENT.md](DEPLOYMENT.md) - Hướng dẫn deployment

## 💡 Tips

- Đảm bảo ánh sáng đủ cho camera
- Nhìn thẳng vào camera để được nhận diện tốt nhất
- Check-in sẽ có cooldown 5 giây giữa các lần
- Offline mode tự động lưu check-in khi mất mạng
