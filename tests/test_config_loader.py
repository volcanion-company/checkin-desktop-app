"""
Tests for Configuration Loader
"""
import pytest
import tempfile
import json
from pathlib import Path

from app.utils.config_loader import ConfigLoader


@pytest.fixture
def temp_config_file():
    """Create temporary config file"""
    with tempfile.NamedTemporaryFile(mode='w', suffix=".json", delete=False) as f:
        config = {
            "app": {"name": "Test App"},
            "camera": {"device_id": 0},
        }
        json.dump(config, f)
        config_path = f.name
    
    yield config_path
    
    Path(config_path).unlink(missing_ok=True)


def test_load_existing_config(temp_config_file):
    """Test loading existing configuration"""
    config = ConfigLoader.load(temp_config_file)
    
    assert config is not None
    assert "app" in config
    assert config["app"]["name"] == "Test App"


def test_load_nonexistent_config():
    """Test loading non-existent configuration"""
    config = ConfigLoader.load("nonexistent.json")
    
    # Should return default config
    assert config is not None
    assert "app" in config
    assert "camera" in config


def test_save_config():
    """Test saving configuration"""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        config_path = f.name
    
    try:
        config = {
            "app": {"name": "Saved App"},
            "test": {"value": 123},
        }
        
        ConfigLoader.save(config_path, config)
        
        # Verify saved
        loaded = ConfigLoader.load(config_path)
        assert loaded["app"]["name"] == "Saved App"
        assert loaded["test"]["value"] == 123
        
    finally:
        Path(config_path).unlink(missing_ok=True)


def test_default_config():
    """Test default configuration structure"""
    default = ConfigLoader._get_default_config()
    
    assert "app" in default
    assert "camera" in default
    assert "face_detection" in default
    assert "server" in default
    assert "offline" in default
