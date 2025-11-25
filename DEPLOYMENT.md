# Deployment Guide

## Prerequisites

### System Requirements

**Minimum:**
- CPU: Intel i3 or equivalent
- RAM: 4GB
- Storage: 500MB free space
- Camera: USB 2.0 webcam
- OS: Windows 10, Ubuntu 20.04, macOS 11

**Recommended:**
- CPU: Intel i5 or better
- RAM: 8GB
- Storage: 1GB free space
- Camera: USB 3.0 HD webcam
- OS: Windows 11, Ubuntu 22.04, macOS 13

## Build for Production

### Windows Deployment

```powershell
# 1. Build release version
.\build\scripts\build-windows.ps1 -Release -Clean

# 2. Output location
# dist/CheckinApp/CheckinApp.exe

# 3. Create installer (optional)
# Use Inno Setup or NSIS
```

### Linux Deployment

```bash
# 1. Build AppImage
./build/scripts/build-linux.sh --release --clean

# 2. Make executable
chmod +x dist/CheckinApp

# 3. Create .deb package (optional)
fpm -s dir -t deb -n checkin-app -v 1.0.0 \
    --prefix /opt/checkin-app \
    dist/CheckinApp/=/opt/checkin-app/

# 4. Install
sudo dpkg -i checkin-app_1.0.0_amd64.deb
```

### macOS Deployment

```bash
# 1. Build app bundle
./build/scripts/build-macos.sh --release --clean

# 2. Code signing (if you have certificate)
codesign --force --deep --sign "Developer ID" \
    dist/CheckinApp.app

# 3. Create DMG
hdiutil create -volname "Check-in App" \
    -srcfolder dist/CheckinApp.app \
    -ov -format UDZO \
    CheckinApp-1.0.0.dmg
```

## Configuration

### Environment Variables

```bash
# Custom config file
export CHECKIN_CONFIG=/path/to/config.json

# Log level
export CHECKIN_LOG_LEVEL=DEBUG

# Server URL
export CHECKIN_SERVER_URL=https://your-server.com
```

### Config File

Create `config.json`:

```json
{
  "app": {
    "name": "Check-in Desktop App",
    "log_level": "INFO"
  },
  "camera": {
    "device_id": 0,
    "width": 1280,
    "height": 720,
    "fps": 30
  },
  "server": {
    "base_url": "https://your-api.com",
    "api_endpoint": "/api/face/identify",
    "websocket_url": "wss://your-api.com/ws/checkin"
  }
}
```

## Installation

### Windows

```powershell
# Method 1: Portable EXE
# Just copy CheckinApp.exe to desired location

# Method 2: Installer
# Run setup.exe and follow wizard

# Method 3: Silent installation
setup.exe /S /D=C:\Program Files\CheckinApp
```

### Linux

```bash
# Method 1: AppImage
chmod +x CheckinApp-1.0.0-x86_64.AppImage
./CheckinApp-1.0.0-x86_64.AppImage

# Method 2: .deb package
sudo dpkg -i checkin-app_1.0.0_amd64.deb

# Method 3: Manual installation
sudo mkdir -p /opt/checkin-app
sudo cp -r dist/CheckinApp/* /opt/checkin-app/
sudo ln -s /opt/checkin-app/CheckinApp /usr/local/bin/checkin-app
```

### macOS

```bash
# Method 1: Drag to Applications
# Open DMG and drag CheckinApp.app to Applications

# Method 2: Command line
cp -r CheckinApp.app /Applications/

# Grant camera permissions
# System Preferences → Security & Privacy → Camera
```

## Running the App

### Windows

```powershell
# From command line
CheckinApp.exe

# With custom config
CheckinApp.exe --config=custom-config.json

# Debug mode
CheckinApp.exe --debug
```

### Linux

```bash
# From terminal
checkin-app

# With custom config
checkin-app --config=custom-config.json

# Background mode
nohup checkin-app &
```

### macOS

```bash
# From terminal
/Applications/CheckinApp.app/Contents/MacOS/CheckinApp

# From Finder
# Double-click CheckinApp.app

# With custom config
open -a CheckinApp --args --config=custom-config.json
```

## Auto-start

### Windows

**Method 1: Startup Folder**

```powershell
# Copy shortcut to startup folder
$startup = [Environment]::GetFolderPath('Startup')
Copy-Item "CheckinApp.lnk" "$startup\"
```

**Method 2: Registry**

```powershell
# Add registry key
$path = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
Set-ItemProperty -Path $path -Name "CheckinApp" -Value "C:\Path\To\CheckinApp.exe"
```

### Linux (systemd)

Create `/etc/systemd/system/checkin-app.service`:

```ini
[Unit]
Description=Check-in Desktop App
After=network.target

[Service]
Type=simple
User=checkin
WorkingDirectory=/opt/checkin-app
ExecStart=/opt/checkin-app/CheckinApp
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable:

```bash
sudo systemctl enable checkin-app
sudo systemctl start checkin-app
```

### macOS (LaunchAgent)

Create `~/Library/LaunchAgents/com.volcanion.checkinapp.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.volcanion.checkinapp</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Applications/CheckinApp.app/Contents/MacOS/CheckinApp</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

Load:

```bash
launchctl load ~/Library/LaunchAgents/com.volcanion.checkinapp.plist
```

## Updates

### Manual Update

1. Download new version
2. Stop current app
3. Replace executable
4. Restart app

### Auto-update (Future)

```python
# app/utils/updater.py
class AutoUpdater:
    def check_for_updates(self):
        # Check GitHub releases
        pass
    
    def download_update(self):
        # Download new version
        pass
    
    def apply_update(self):
        # Replace and restart
        pass
```

## Monitoring

### Health Check

```bash
# Check if app is running
ps aux | grep CheckinApp

# Check logs
tail -f logs/app.log

# Check network
netstat -an | grep :8080
```

### Log Rotation

```bash
# Setup logrotate (Linux)
sudo nano /etc/logrotate.d/checkin-app

/opt/checkin-app/logs/*.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
}
```

## Troubleshooting

### App won't start

```bash
# Check dependencies
ldd CheckinApp  # Linux
otool -L CheckinApp  # macOS

# Check permissions
chmod +x CheckinApp

# Check config
cat config.json | python -m json.tool
```

### Camera not detected

```bash
# List cameras (Linux)
v4l2-ctl --list-devices

# Test camera
ffplay /dev/video0

# Grant permissions (macOS)
# System Preferences → Security & Privacy → Camera
```

### Network issues

```bash
# Test API endpoint
curl -X POST https://your-api.com/api/face/identify

# Test WebSocket
wscat -c wss://your-api.com/ws/checkin

# Check firewall
sudo ufw status  # Linux
```

## Uninstallation

### Windows

```powershell
# Method 1: Control Panel
# Programs and Features → Uninstall

# Method 2: Manual
Remove-Item -Recurse "C:\Program Files\CheckinApp"
```

### Linux

```bash
# .deb package
sudo dpkg -r checkin-app

# Manual
sudo rm -rf /opt/checkin-app
sudo rm /usr/local/bin/checkin-app
```

### macOS

```bash
# Remove app
rm -rf /Applications/CheckinApp.app

# Remove launch agent
launchctl unload ~/Library/LaunchAgents/com.volcanion.checkinapp.plist
rm ~/Library/LaunchAgents/com.volcanion.checkinapp.plist
```

## Backup & Recovery

### Backup

```bash
# Backup config and data
tar -czf checkin-backup.tar.gz \
    config/ \
    data/ \
    logs/

# Backup to cloud (optional)
aws s3 cp checkin-backup.tar.gz s3://bucket/
```

### Recovery

```bash
# Restore from backup
tar -xzf checkin-backup.tar.gz

# Verify
ls -la config/ data/
```

## Security Hardening

### File Permissions

```bash
# Linux/macOS
chmod 700 CheckinApp
chmod 600 config/app_config.json
chmod 700 data/

# Restrict access
chown checkin:checkin -R /opt/checkin-app
```

### Network

```bash
# Firewall rules (Linux)
sudo ufw allow out 443/tcp  # HTTPS
sudo ufw allow out 8080/tcp  # WebSocket

# Windows Firewall
netsh advfirewall firewall add rule name="CheckinApp" dir=out action=allow program="C:\Path\To\CheckinApp.exe"
```

## Performance Tuning

### High-traffic Optimization

```json
{
  "performance": {
    "worker_threads": 4,
    "max_frame_queue_size": 20,
    "enable_gpu": true
  }
}
```

### Resource Limits (Linux)

```bash
# Increase file descriptors
ulimit -n 4096

# Increase memory limit
ulimit -m 2097152
```

## Support

For deployment issues:
- Email: support@volcanion.com
- Issues: GitHub Issues
- Docs: https://docs.volcanion.com
