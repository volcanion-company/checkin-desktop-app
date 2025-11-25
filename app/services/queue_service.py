"""
Queue Service - Manages offline queue and retry logic
"""
import json
import sqlite3
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from loguru import logger
import threading
from queue import Queue


@dataclass
class QueuedCheckin:
    """Represents a queued check-in"""
    id: Optional[int]
    face_image_path: str
    metadata: str  # JSON string
    timestamp: float
    retry_count: int
    last_retry: float
    status: str  # 'pending', 'processing', 'failed', 'completed'


class QueueService:
    """Manages offline check-in queue with SQLite storage"""

    def __init__(
        self,
        db_path: str,
        max_queue_size: int = 100,
        retry_interval: int = 30,
        max_retry_attempts: int = 5,
    ):
        self.db_path = Path(db_path)
        self.max_queue_size = max_queue_size
        self.retry_interval = retry_interval
        self.max_retry_attempts = max_retry_attempts
        
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
        
        self.retry_queue: Queue = Queue()
        self.retry_thread: Optional[threading.Thread] = None
        self.is_running = False

    def _initialize_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS checkin_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    face_image_path TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    retry_count INTEGER DEFAULT 0,
                    last_retry REAL DEFAULT 0,
                    status TEXT DEFAULT 'pending'
                )
            """)
            conn.commit()
        
        logger.info(f"Queue database initialized: {self.db_path}")

    def enqueue(
        self, face_image_path: str, metadata: Dict[str, Any]
    ) -> Optional[int]:
        """Add check-in to queue"""
        try:
            # Check queue size
            if self.get_queue_size() >= self.max_queue_size:
                logger.warning("Queue is full, removing oldest item")
                self._remove_oldest()
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO checkin_queue 
                    (face_image_path, metadata, timestamp, status)
                    VALUES (?, ?, ?, 'pending')
                    """,
                    (face_image_path, json.dumps(metadata), time.time()),
                )
                conn.commit()
                item_id = cursor.lastrowid
            
            logger.info(f"Enqueued check-in: {item_id}")
            return item_id
            
        except Exception as e:
            logger.error(f"Failed to enqueue check-in: {e}")
            return None

    def dequeue(self) -> Optional[QueuedCheckin]:
        """Get next pending item from queue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT id, face_image_path, metadata, timestamp, 
                           retry_count, last_retry, status
                    FROM checkin_queue
                    WHERE status = 'pending'
                    ORDER BY timestamp ASC
                    LIMIT 1
                    """
                )
                row = cursor.fetchone()
                
                if row:
                    return QueuedCheckin(*row)
                return None
                
        except Exception as e:
            logger.error(f"Failed to dequeue: {e}")
            return None

    def update_status(
        self, item_id: int, status: str, increment_retry: bool = False
    ):
        """Update item status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if increment_retry:
                    conn.execute(
                        """
                        UPDATE checkin_queue
                        SET status = ?, retry_count = retry_count + 1,
                            last_retry = ?
                        WHERE id = ?
                        """,
                        (status, time.time(), item_id),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE checkin_queue
                        SET status = ?
                        WHERE id = ?
                        """,
                        (status, item_id),
                    )
                conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to update status: {e}")

    def mark_completed(self, item_id: int):
        """Mark item as completed and remove from queue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM checkin_queue WHERE id = ?", (item_id,))
                conn.commit()
            
            logger.info(f"Completed and removed item: {item_id}")
            
        except Exception as e:
            logger.error(f"Failed to mark completed: {e}")

    def mark_failed(self, item_id: int):
        """Mark item as permanently failed"""
        self.update_status(item_id, "failed")
        logger.warning(f"Marked item as failed: {item_id}")

    def get_queue_size(self) -> int:
        """Get current queue size"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM checkin_queue WHERE status != 'completed'"
                )
                return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to get queue size: {e}")
            return 0

    def get_pending_items(self) -> List[QueuedCheckin]:
        """Get all pending items"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT id, face_image_path, metadata, timestamp,
                           retry_count, last_retry, status
                    FROM checkin_queue
                    WHERE status = 'pending'
                    ORDER BY timestamp ASC
                    """
                )
                return [QueuedCheckin(*row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get pending items: {e}")
            return []

    def get_retry_candidates(self) -> List[QueuedCheckin]:
        """Get items ready for retry"""
        try:
            current_time = time.time()
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT id, face_image_path, metadata, timestamp,
                           retry_count, last_retry, status
                    FROM checkin_queue
                    WHERE status = 'pending'
                      AND retry_count < ?
                      AND (last_retry = 0 OR ? - last_retry >= ?)
                    ORDER BY timestamp ASC
                    """,
                    (self.max_retry_attempts, current_time, self.retry_interval),
                )
                return [QueuedCheckin(*row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get retry candidates: {e}")
            return []

    def _remove_oldest(self):
        """Remove oldest completed or failed item"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    DELETE FROM checkin_queue
                    WHERE id IN (
                        SELECT id FROM checkin_queue
                        WHERE status IN ('completed', 'failed')
                        ORDER BY timestamp ASC
                        LIMIT 1
                    )
                    """
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to remove oldest: {e}")

    def cleanup_old_items(self, max_age_days: int = 7):
        """Remove items older than specified days"""
        try:
            cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "DELETE FROM checkin_queue WHERE timestamp < ?",
                    (cutoff_time,),
                )
                conn.commit()
            
            logger.info(f"Cleaned up items older than {max_age_days} days")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old items: {e}")

    def get_statistics(self) -> Dict[str, int]:
        """Get queue statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT status, COUNT(*) as count
                    FROM checkin_queue
                    GROUP BY status
                    """
                )
                stats = {row[0]: row[1] for row in cursor.fetchall()}
                stats["total"] = sum(stats.values())
                return stats
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}

    def clear_queue(self):
        """Clear all items from queue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM checkin_queue")
                conn.commit()
            
            logger.info("Queue cleared")
            
        except Exception as e:
            logger.error(f"Failed to clear queue: {e}")
