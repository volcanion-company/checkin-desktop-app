"""
Main Entry Point - Check-in Desktop App
"""
import sys
import os
from pathlib import Path
from loguru import logger
from PySide6.QtWidgets import QApplication

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.controller import AppController
from app.ui import MainWindow


def setup_logging(config: dict):
    """Setup logging configuration"""
    app_config = config.get("app", {})
    log_level = app_config.get("log_level", "INFO")
    log_file = app_config.get("log_file", "logs/app.log")
    
    # Create logs directory
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    
    # Configure loguru
    logger.remove()  # Remove default handler
    
    # Console handler
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    )
    
    # File handler
    logger.add(
        log_file,
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
        rotation=f"{app_config.get('max_log_size_mb', 10)} MB",
        retention=app_config.get('max_log_files', 5),
        compression="zip",
    )
    
    logger.info("Logging initialized")


def main():
    """Main application entry point"""
    # Configuration path
    config_path = os.getenv("CHECKIN_CONFIG", "app/config/app_config.json")
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Check-in Desktop App")
    app.setApplicationVersion("1.0.0")
    
    # Initialize controller
    controller = AppController(config_path)
    
    # Setup logging
    setup_logging(controller.config)
    
    logger.info("=" * 60)
    logger.info("Check-in Desktop App v1.0.0")
    logger.info("=" * 60)
    
    # Create and show main window
    window = MainWindow(controller)
    
    # Apply window size from config
    ui_config = controller.config.get("ui", {})
    window.resize(
        ui_config.get("window_width", 1200),
        ui_config.get("window_height", 800),
    )
    
    window.show()
    
    logger.info("Application started successfully")
    
    # Start event loop
    exit_code = app.exec()
    
    logger.info("Application exited")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
