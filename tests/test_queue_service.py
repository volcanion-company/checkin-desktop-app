"""
Tests for Queue Service
"""
import pytest
import tempfile
import time
from pathlib import Path

from app.services.queue_service import QueueService, QueuedCheckin


@pytest.fixture
def temp_db():
    """Create temporary database for testing"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    
    yield db_path
    
    # Cleanup
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def queue_service(temp_db):
    """Create queue service instance"""
    return QueueService(
        db_path=temp_db,
        max_queue_size=10,
        retry_interval=1,
        max_retry_attempts=3,
    )


def test_enqueue_dequeue(queue_service):
    """Test basic enqueue and dequeue operations"""
    metadata = {"face_id": "test123", "confidence": 0.95}
    
    # Enqueue item
    item_id = queue_service.enqueue("test_image.jpg", metadata)
    assert item_id is not None
    
    # Dequeue item
    item = queue_service.dequeue()
    assert item is not None
    assert item.face_image_path == "test_image.jpg"
    assert "face_id" in item.metadata


def test_queue_size_limit(queue_service):
    """Test queue size limit enforcement"""
    # Fill queue beyond limit
    for i in range(15):
        queue_service.enqueue(f"image_{i}.jpg", {"index": i})
    
    # Check size is capped
    size = queue_service.get_queue_size()
    assert size <= 10


def test_update_status(queue_service):
    """Test status updates"""
    item_id = queue_service.enqueue("test.jpg", {"test": True})
    
    # Update to processing
    queue_service.update_status(item_id, "processing")
    
    # Should not appear in pending
    item = queue_service.dequeue()
    assert item is None


def test_mark_completed(queue_service):
    """Test marking items as completed"""
    item_id = queue_service.enqueue("test.jpg", {"test": True})
    
    queue_service.mark_completed(item_id)
    
    # Should be removed from queue
    assert queue_service.get_queue_size() == 0


def test_retry_candidates(queue_service):
    """Test retry candidate selection"""
    # Add item
    item_id = queue_service.enqueue("test.jpg", {"test": True})
    
    # Initially should be retry candidate
    candidates = queue_service.get_retry_candidates()
    assert len(candidates) == 1
    
    # Update with retry
    queue_service.update_status(item_id, "pending", increment_retry=True)
    
    # Should not be candidate immediately
    candidates = queue_service.get_retry_candidates()
    assert len(candidates) == 0
    
    # Wait for retry interval
    time.sleep(1.1)
    candidates = queue_service.get_retry_candidates()
    assert len(candidates) == 1


def test_max_retries(queue_service):
    """Test max retry limit"""
    item_id = queue_service.enqueue("test.jpg", {"test": True})
    
    # Exceed max retries
    for _ in range(5):
        queue_service.update_status(item_id, "pending", increment_retry=True)
    
    # Should not be retry candidate anymore
    time.sleep(1.1)
    candidates = queue_service.get_retry_candidates()
    assert len(candidates) == 0


def test_statistics(queue_service):
    """Test queue statistics"""
    # Add various items
    queue_service.enqueue("test1.jpg", {})
    id2 = queue_service.enqueue("test2.jpg", {})
    queue_service.mark_completed(id2)
    
    stats = queue_service.get_statistics()
    assert "pending" in stats
    assert stats.get("pending", 0) >= 1
