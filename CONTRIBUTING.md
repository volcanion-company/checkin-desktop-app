# Contributing to Check-in Desktop App

Thank you for considering contributing! 🎉

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Help others learn and grow

## How to Contribute

### Reporting Bugs

1. Check existing issues first
2. Create detailed bug report with:
   - OS and version
   - Steps to reproduce
   - Expected vs actual behavior
   - Screenshots/logs if applicable

### Suggesting Features

1. Open an issue with `[Feature Request]` prefix
2. Describe the feature and use case
3. Explain why it would be useful

### Pull Requests

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Make changes following code style
4. Add tests if applicable
5. Update documentation
6. Commit: `git commit -m 'Add amazing feature'`
7. Push: `git push origin feature/amazing-feature`
8. Open Pull Request

## Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/checkin-desktop-app.git
cd checkin-desktop-app

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run tests
pytest
```

## Code Style

### Python
- Follow PEP 8
- Use Black for formatting
- Use type hints where possible
- Write docstrings for public functions

```python
def process_face(face: FaceInfo, config: Dict[str, Any]) -> bool:
    """Process detected face for check-in.
    
    Args:
        face: Detected face information
        config: Application configuration
        
    Returns:
        True if processing successful, False otherwise
    """
    pass
```

### Rust
- Follow Rust style guide
- Use `cargo fmt` and `cargo clippy`
- Write tests for public APIs
- Document public functions

```rust
/// Detect faces in a video frame.
///
/// # Arguments
/// * `frame_data` - Raw frame bytes
/// * `width` - Frame width
/// * `height` - Frame height
///
/// # Returns
/// Vector of detected faces
pub fn detect_faces(&self, frame_data: Vec<u8>, width: i32, height: i32) -> Vec<FaceDetection> {
    // Implementation
}
```

## Testing

### Python Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test
pytest tests/test_queue_service.py::test_enqueue_dequeue
```

### Rust Tests

```bash
# Test all Rust modules
cd rust/rust_face_detector && cargo test
cd rust/rust_camera_core && cargo test
cd rust/rust_scheduler && cargo test
```

## Documentation

- Update README.md for user-facing changes
- Update ARCHITECTURE.md for design changes
- Add docstrings to new functions/classes
- Include examples in documentation

## Commit Messages

Use conventional commits:

```
feat: add GPU acceleration support
fix: resolve camera freeze issue
docs: update installation guide
test: add tests for queue service
refactor: simplify face detection logic
```

## Review Process

1. Maintainer reviews PR
2. Address feedback if any
3. Tests must pass
4. Documentation must be updated
5. PR merged by maintainer

## Questions?

Feel free to:
- Open a discussion on GitHub
- Email: dev@volcanion.com
- Join our Discord (coming soon)

Thank you for contributing! 🙏
