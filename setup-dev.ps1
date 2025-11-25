# Setup development environment script for Windows
# Run this after cloning the repository

param(
    [switch]$SkipRust
)

Write-Host "=== Setting up Check-in Desktop App Development Environment ===" -ForegroundColor Green

# Check Python
Write-Host "`nChecking Python..." -ForegroundColor Cyan
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python not found! Please install Python 3.9+" -ForegroundColor Red
    exit 1
}

# Check Rust
if (-not $SkipRust) {
    Write-Host "`nChecking Rust..." -ForegroundColor Cyan
    cargo --version
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Rust not found! Installing..." -ForegroundColor Yellow
        Invoke-WebRequest -Uri "https://win.rustup.rs/x86_64" -OutFile "rustup-init.exe"
        .\rustup-init.exe -y
        Remove-Item "rustup-init.exe"
        $env:Path += ";$env:USERPROFILE\.cargo\bin"
    }
}

# Create virtual environment
Write-Host "`nCreating virtual environment..." -ForegroundColor Cyan
python -m venv venv

# Activate virtual environment
Write-Host "`nActivating virtual environment..." -ForegroundColor Cyan
.\venv\Scripts\Activate.ps1

# Install Python dependencies
Write-Host "`nInstalling Python dependencies..." -ForegroundColor Cyan
pip install --upgrade pip
pip install -r requirements.txt

# Install development dependencies
Write-Host "`nInstalling development dependencies..." -ForegroundColor Cyan
pip install pytest pytest-cov black ruff mypy maturin

# Build Rust modules
if (-not $SkipRust) {
    Write-Host "`nBuilding Rust modules..." -ForegroundColor Cyan
    
    $rustProjects = @(
        "rust/rust_face_detector",
        "rust/rust_camera_core",
        "rust/rust_scheduler"
    )
    
    foreach ($project in $rustProjects) {
        Write-Host "Building $project..." -ForegroundColor Yellow
        Push-Location $project
        maturin develop
        Pop-Location
    }
}

# Create directories
Write-Host "`nCreating directories..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "models", "data", "logs", "data/temp" | Out-Null

# Download face detection models
Write-Host "`nDownloading face detection models..." -ForegroundColor Cyan
$modelsUrl = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/"
$models = @(
    "haarcascade_frontalface_default.xml",
    "haarcascade_eye.xml"
)

foreach ($model in $models) {
    $outFile = "models/$model"
    if (-not (Test-Path $outFile)) {
        Write-Host "Downloading $model..." -ForegroundColor Yellow
        Invoke-WebRequest -Uri "$modelsUrl$model" -OutFile $outFile
    }
}

Write-Host "`n=== Setup completed successfully! ===" -ForegroundColor Green
Write-Host "`nNext steps:" -ForegroundColor Yellow
Write-Host "1. Activate virtual environment: .\venv\Scripts\Activate.ps1"
Write-Host "2. Configure app: Edit app/config/app_config.json"
Write-Host "3. Run app: python app/main.py"
Write-Host "4. Run tests: pytest"
