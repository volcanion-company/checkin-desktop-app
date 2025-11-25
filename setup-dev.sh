#!/bin/bash
# Setup development environment script for Linux/macOS
# Run this after cloning the repository

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}=== Setting up Check-in Desktop App Development Environment ===${NC}"

# Check Python
echo -e "\n${CYAN}Checking Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python3 not found! Please install Python 3.9+${NC}"
    exit 1
fi
python3 --version

# Check Rust
echo -e "\n${CYAN}Checking Rust...${NC}"
if ! command -v cargo &> /dev/null; then
    echo -e "${YELLOW}Rust not found! Installing...${NC}"
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    source "$HOME/.cargo/env"
fi
cargo --version

# Create virtual environment
echo -e "\n${CYAN}Creating virtual environment...${NC}"
python3 -m venv venv

# Activate virtual environment
echo -e "\n${CYAN}Activating virtual environment...${NC}"
source venv/bin/activate

# Install Python dependencies
echo -e "\n${CYAN}Installing Python dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# Install development dependencies
echo -e "\n${CYAN}Installing development dependencies...${NC}"
pip install pytest pytest-cov black ruff mypy maturin

# Build Rust modules
echo -e "\n${CYAN}Building Rust modules...${NC}"

RUST_PROJECTS=(
    "rust/rust_face_detector"
    "rust/rust_camera_core"
    "rust/rust_scheduler"
)

for project in "${RUST_PROJECTS[@]}"; do
    echo -e "${YELLOW}Building $project...${NC}"
    cd "$project"
    maturin develop
    cd - > /dev/null
done

# Create directories
echo -e "\n${CYAN}Creating directories...${NC}"
mkdir -p models data logs data/temp

# Download face detection models
echo -e "\n${CYAN}Downloading face detection models...${NC}"
MODELS_URL="https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/"
MODELS=(
    "haarcascade_frontalface_default.xml"
    "haarcascade_eye.xml"
)

for model in "${MODELS[@]}"; do
    if [ ! -f "models/$model" ]; then
        echo -e "${YELLOW}Downloading $model...${NC}"
        curl -L "$MODELS_URL$model" -o "models/$model"
    fi
done

# Set execute permissions for build scripts
echo -e "\n${CYAN}Setting execute permissions...${NC}"
chmod +x build/scripts/*.sh

echo -e "\n${GREEN}=== Setup completed successfully! ===${NC}"
echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Configure app: Edit app/config/app_config.json"
echo "3. Run app: python app/main.py"
echo "4. Run tests: pytest"
