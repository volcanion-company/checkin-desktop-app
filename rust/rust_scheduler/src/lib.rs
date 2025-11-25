use pyo3::prelude::*;
use std::collections::HashMap;
use std::time::{Duration, Instant};
use parking_lot::Mutex;
use std::sync::Arc;

/// Tracks face detection events and manages cooldowns
#[pyclass]
pub struct FaceScheduler {
    // Maps face ID to last capture time
    face_cooldowns: Arc<Mutex<HashMap<String, Instant>>>,
    // Maps face ID to first detection time (for debounce)
    face_debounce: Arc<Mutex<HashMap<String, Instant>>>,
    cooldown_duration: Duration,
    debounce_duration: Duration,
}

#[pymethods]
impl FaceScheduler {
    #[new]
    #[pyo3(signature = (cooldown_seconds=5.0, debounce_ms=500))]
    fn new(cooldown_seconds: f64, debounce_ms: u64) -> Self {
        FaceScheduler {
            face_cooldowns: Arc::new(Mutex::new(HashMap::new())),
            face_debounce: Arc::new(Mutex::new(HashMap::new())),
            cooldown_duration: Duration::from_secs_f64(cooldown_seconds),
            debounce_duration: Duration::from_millis(debounce_ms),
        }
    }

    /// Check if a face can be captured (not in cooldown)
    fn can_capture(&self, face_id: String) -> bool {
        let cooldowns = self.face_cooldowns.lock();
        
        if let Some(last_capture) = cooldowns.get(&face_id) {
            last_capture.elapsed() >= self.cooldown_duration
        } else {
            true // New face, can capture
        }
    }

    /// Check if face has been stable long enough (debounce check)
    fn is_stable(&self, face_id: String) -> bool {
        let mut debounce = self.face_debounce.lock();
        
        if let Some(first_seen) = debounce.get(&face_id) {
            first_seen.elapsed() >= self.debounce_duration
        } else {
            // First time seeing this face, record it
            debounce.insert(face_id, Instant::now());
            false
        }
    }

    /// Mark a face as captured (start cooldown)
    fn mark_captured(&self, face_id: String) {
        let mut cooldowns = self.face_cooldowns.lock();
        cooldowns.insert(face_id.clone(), Instant::now());
        
        // Reset debounce
        let mut debounce = self.face_debounce.lock();
        debounce.remove(&face_id);
    }

    /// Check if should capture: stable AND not in cooldown
    fn should_capture(&self, face_id: String) -> bool {
        self.is_stable(face_id.clone()) && self.can_capture(face_id)
    }

    /// Reset debounce for a face (e.g., when face moves significantly)
    fn reset_debounce(&self, face_id: String) {
        let mut debounce = self.face_debounce.lock();
        debounce.remove(&face_id);
    }

    /// Clean up old entries (older than 2x cooldown duration)
    fn cleanup(&self) {
        let cleanup_threshold = self.cooldown_duration * 2;
        
        let mut cooldowns = self.face_cooldowns.lock();
        cooldowns.retain(|_, last_time| last_time.elapsed() < cleanup_threshold);
        
        let mut debounce = self.face_debounce.lock();
        debounce.retain(|_, first_time| first_time.elapsed() < cleanup_threshold);
    }

    /// Get time until face can be captured again (in seconds)
    fn time_until_capture(&self, face_id: String) -> Option<f64> {
        let cooldowns = self.face_cooldowns.lock();
        
        if let Some(last_capture) = cooldowns.get(&face_id) {
            let elapsed = last_capture.elapsed();
            if elapsed < self.cooldown_duration {
                let remaining = self.cooldown_duration - elapsed;
                Some(remaining.as_secs_f64())
            } else {
                Some(0.0)
            }
        } else {
            None // Never captured
        }
    }

    /// Get time face has been stable (in seconds)
    fn stability_duration(&self, face_id: String) -> Option<f64> {
        let debounce = self.face_debounce.lock();
        
        if let Some(first_seen) = debounce.get(&face_id) {
            Some(first_seen.elapsed().as_secs_f64())
        } else {
            None
        }
    }

    /// Get current statistics
    fn get_stats(&self) -> HashMap<String, usize> {
        let mut stats = HashMap::new();
        stats.insert("tracked_cooldowns".to_string(), self.face_cooldowns.lock().len());
        stats.insert("tracked_debounce".to_string(), self.face_debounce.lock().len());
        stats
    }

    /// Reset all tracking
    fn reset(&self) {
        self.face_cooldowns.lock().clear();
        self.face_debounce.lock().clear();
    }
}

/// Simple rate limiter for general purpose use
#[pyclass]
pub struct RateLimiter {
    last_action: Arc<Mutex<Instant>>,
    min_interval: Duration,
}

#[pymethods]
impl RateLimiter {
    #[new]
    #[pyo3(signature = (min_interval_ms=100))]
    fn new(min_interval_ms: u64) -> Self {
        RateLimiter {
            last_action: Arc::new(Mutex::new(Instant::now() - Duration::from_secs(10))),
            min_interval: Duration::from_millis(min_interval_ms),
        }
    }

    /// Check if action is allowed
    fn is_allowed(&self) -> bool {
        let last = self.last_action.lock();
        last.elapsed() >= self.min_interval
    }

    /// Try to perform action (returns true if allowed, updates timestamp)
    fn try_action(&self) -> bool {
        let mut last = self.last_action.lock();
        if last.elapsed() >= self.min_interval {
            *last = Instant::now();
            true
        } else {
            false
        }
    }

    /// Reset rate limiter
    fn reset(&self) {
        let mut last = self.last_action.lock();
        *last = Instant::now() - Duration::from_secs(10);
    }

    /// Get time until next action is allowed (in seconds)
    fn time_until_allowed(&self) -> f64 {
        let last = self.last_action.lock();
        let elapsed = last.elapsed();
        if elapsed < self.min_interval {
            (self.min_interval - elapsed).as_secs_f64()
        } else {
            0.0
        }
    }
}

#[pymodule]
fn rust_scheduler(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<FaceScheduler>()?;
    m.add_class::<RateLimiter>()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;

    #[test]
    fn test_face_scheduler_new_face() {
        let scheduler = FaceScheduler::new(5.0, 500);
        assert!(scheduler.can_capture("face1".to_string()));
    }

    #[test]
    fn test_face_scheduler_cooldown() {
        let scheduler = FaceScheduler::new(1.0, 100);
        scheduler.mark_captured("face1".to_string());
        assert!(!scheduler.can_capture("face1".to_string()));
        
        thread::sleep(Duration::from_millis(1100));
        assert!(scheduler.can_capture("face1".to_string()));
    }

    #[test]
    fn test_face_scheduler_debounce() {
        let scheduler = FaceScheduler::new(5.0, 100);
        assert!(!scheduler.is_stable("face1".to_string()));
        
        thread::sleep(Duration::from_millis(150));
        assert!(scheduler.is_stable("face1".to_string()));
    }

    #[test]
    fn test_rate_limiter() {
        let limiter = RateLimiter::new(100);
        assert!(limiter.try_action());
        assert!(!limiter.try_action());
        
        thread::sleep(Duration::from_millis(150));
        assert!(limiter.try_action());
    }
}
