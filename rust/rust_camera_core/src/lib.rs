use opencv::{
    core::{self, Mat, Size},
    prelude::*,
    videoio::{self, VideoCapture, VideoCaptureAPIs, CAP_PROP_FPS, CAP_PROP_FRAME_HEIGHT, CAP_PROP_FRAME_WIDTH},
};
use pyo3::prelude::*;
use std::sync::{
    atomic::{AtomicBool, Ordering},
    Arc,
};
use parking_lot::Mutex;
use crossbeam_channel::{bounded, Receiver, Sender};

/// Represents a camera frame
#[pyclass]
#[derive(Clone)]
pub struct CameraFrame {
    #[pyo3(get)]
    pub data: Vec<u8>,
    #[pyo3(get)]
    pub width: i32,
    #[pyo3(get)]
    pub height: i32,
    #[pyo3(get)]
    pub channels: i32,
    #[pyo3(get)]
    pub timestamp: f64,
    #[pyo3(get)]
    pub frame_number: u64,
}

#[pymethods]
impl CameraFrame {
    fn __repr__(&self) -> String {
        format!(
            "CameraFrame({}x{}x{}, frame={}, ts={:.3}s)",
            self.width, self.height, self.channels, self.frame_number, self.timestamp
        )
    }
}

/// High-performance camera capture
#[pyclass]
pub struct CameraCapture {
    camera: Arc<Mutex<VideoCapture>>,
    is_running: Arc<AtomicBool>,
    frame_sender: Option<Sender<CameraFrame>>,
    frame_receiver: Option<Receiver<CameraFrame>>,
    frame_counter: Arc<Mutex<u64>>,
    target_width: i32,
    target_height: i32,
    target_fps: f64,
}

#[pymethods]
impl CameraCapture {
    #[new]
    #[pyo3(signature = (device_id=0, width=1280, height=720, fps=30.0, buffer_size=10))]
    fn new(
        device_id: i32,
        width: i32,
        height: i32,
        fps: f64,
        buffer_size: usize,
    ) -> PyResult<Self> {
        let mut camera = VideoCapture::new(device_id, VideoCaptureAPIs::CAP_ANY as i32)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to open camera {}: {:?}", device_id, e)
            ))?;

        if !camera.is_opened()
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Camera is not opened: {:?}", e)
            ))?
        {
            return Err(PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                "Camera failed to open"
            ));
        }

        // Set camera properties
        camera.set(CAP_PROP_FRAME_WIDTH, width as f64)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to set width: {:?}", e)
            ))?;
        camera.set(CAP_PROP_FRAME_HEIGHT, height as f64)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to set height: {:?}", e)
            ))?;
        camera.set(CAP_PROP_FPS, fps)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to set FPS: {:?}", e)
            ))?;

        let (sender, receiver) = bounded(buffer_size);

        Ok(CameraCapture {
            camera: Arc::new(Mutex::new(camera)),
            is_running: Arc::new(AtomicBool::new(false)),
            frame_sender: Some(sender),
            frame_receiver: Some(receiver),
            frame_counter: Arc::new(Mutex::new(0)),
            target_width: width,
            target_height: height,
            target_fps: fps,
        })
    }

    /// Start capturing frames
    fn start(&mut self) -> PyResult<()> {
        if self.is_running.load(Ordering::SeqCst) {
            return Ok(());
        }

        self.is_running.store(true, Ordering::SeqCst);
        
        let camera = Arc::clone(&self.camera);
        let is_running = Arc::clone(&self.is_running);
        let sender = self.frame_sender.clone().unwrap();
        let frame_counter = Arc::clone(&self.frame_counter);
        let target_fps = self.target_fps;

        // Spawn background thread for frame capture
        std::thread::spawn(move || {
            let frame_interval = std::time::Duration::from_secs_f64(1.0 / target_fps);
            let mut last_frame_time = std::time::Instant::now();

            while is_running.load(Ordering::SeqCst) {
                let mut mat = Mat::default();
                let mut camera_lock = camera.lock();
                
                let read_result = camera_lock.read(&mut mat);
                drop(camera_lock);

                match read_result {
                    Ok(true) if !mat.empty() => {
                        // Convert Mat to raw bytes
                        let width = mat.cols();
                        let height = mat.rows();
                        let channels = mat.channels();
                        
                        let data = mat.data_bytes()
                            .unwrap_or(&[])
                            .to_vec();

                        if !data.is_empty() {
                            let mut counter = frame_counter.lock();
                            *counter += 1;
                            let frame_num = *counter;
                            drop(counter);

                            let timestamp = std::time::SystemTime::now()
                                .duration_since(std::time::UNIX_EPOCH)
                                .unwrap()
                                .as_secs_f64();

                            let frame = CameraFrame {
                                data,
                                width,
                                height,
                                channels,
                                timestamp,
                                frame_number: frame_num,
                            };

                            // Try to send frame, skip if buffer is full
                            let _ = sender.try_send(frame);
                        }
                    }
                    Ok(false) | Err(_) => {
                        log::warn!("Failed to read frame from camera");
                        std::thread::sleep(std::time::Duration::from_millis(100));
                    }
                    _ => {}
                }

                // Maintain target FPS
                let elapsed = last_frame_time.elapsed();
                if elapsed < frame_interval {
                    std::thread::sleep(frame_interval - elapsed);
                }
                last_frame_time = std::time::Instant::now();
            }
        });

        Ok(())
    }

    /// Stop capturing frames
    fn stop(&mut self) -> PyResult<()> {
        self.is_running.store(false, Ordering::SeqCst);
        Ok(())
    }

    /// Get the next available frame (non-blocking)
    fn get_frame(&self) -> PyResult<Option<CameraFrame>> {
        if let Some(ref receiver) = self.frame_receiver {
            match receiver.try_recv() {
                Ok(frame) => Ok(Some(frame)),
                Err(_) => Ok(None),
            }
        } else {
            Ok(None)
        }
    }

    /// Check if camera is running
    fn is_running(&self) -> bool {
        self.is_running.load(Ordering::SeqCst)
    }

    /// Get current FPS
    fn get_fps(&self) -> PyResult<f64> {
        let camera = self.camera.lock();
        camera.get(CAP_PROP_FPS)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to get FPS: {:?}", e)
            ))
    }

    /// Get camera properties
    fn get_properties(&self) -> PyResult<(i32, i32, f64)> {
        let camera = self.camera.lock();
        let width = camera.get(CAP_PROP_FRAME_WIDTH)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to get width: {:?}", e)
            ))? as i32;
        let height = camera.get(CAP_PROP_FRAME_HEIGHT)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to get height: {:?}", e)
            ))? as i32;
        let fps = camera.get(CAP_PROP_FPS)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to get FPS: {:?}", e)
            ))?;
        Ok((width, height, fps))
    }

    /// Release camera resources
    fn release(&mut self) -> PyResult<()> {
        self.stop()?;
        let mut camera = self.camera.lock();
        camera.release()
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to release camera: {:?}", e)
            ))
    }
}

impl Drop for CameraCapture {
    fn drop(&mut self) {
        let _ = self.stop();
    }
}

#[pymodule]
fn rust_camera_core(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<CameraCapture>()?;
    m.add_class::<CameraFrame>()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_camera_frame_creation() {
        let frame = CameraFrame {
            data: vec![0u8; 100],
            width: 10,
            height: 10,
            channels: 3,
            timestamp: 0.0,
            frame_number: 1,
        };
        assert_eq!(frame.width, 10);
        assert_eq!(frame.height, 10);
    }
}
