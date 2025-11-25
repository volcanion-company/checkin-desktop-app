use opencv::{
    core::{self, Mat, Point, Rect, Scalar, Size, Vector},
    imgproc,
    objdetect::CascadeClassifier,
    prelude::*,
};
use pyo3::prelude::*;
use serde::{Deserialize, Serialize};
use std::path::Path;

/// Represents a detected face with its properties
#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FaceDetection {
    #[pyo3(get, set)]
    pub x: i32,
    #[pyo3(get, set)]
    pub y: i32,
    #[pyo3(get, set)]
    pub width: i32,
    #[pyo3(get, set)]
    pub height: i32,
    #[pyo3(get, set)]
    pub confidence: f64,
    #[pyo3(get, set)]
    pub pitch: f64,  // Rotation around X-axis
    #[pyo3(get, set)]
    pub yaw: f64,    // Rotation around Y-axis
    #[pyo3(get, set)]
    pub roll: f64,   // Rotation around Z-axis
    #[pyo3(get, set)]
    pub is_frontal: bool,
}

#[pymethods]
impl FaceDetection {
    #[new]
    fn new() -> Self {
        FaceDetection {
            x: 0,
            y: 0,
            width: 0,
            height: 0,
            confidence: 0.0,
            pitch: 0.0,
            yaw: 0.0,
            roll: 0.0,
            is_frontal: false,
        }
    }

    fn __repr__(&self) -> String {
        format!(
            "FaceDetection(x={}, y={}, w={}, h={}, conf={:.2}, yaw={:.1}°, pitch={:.1}°, frontal={})",
            self.x, self.y, self.width, self.height, self.confidence, self.yaw, self.pitch, self.is_frontal
        )
    }
}

/// Main face detector class using Haar Cascade
#[pyclass]
pub struct FaceDetector {
    face_cascade: CascadeClassifier,
    eye_cascade: Option<CascadeClassifier>,
    min_face_size: Size,
    scale_factor: f64,
    min_neighbors: i32,
    head_pose_threshold: f64,
}

#[pymethods]
impl FaceDetector {
    #[new]
    #[pyo3(signature = (model_path, eye_cascade_path=None, min_face_size=(80, 80), scale_factor=1.1, min_neighbors=5, head_pose_threshold=25.0))]
    fn new(
        model_path: String,
        eye_cascade_path: Option<String>,
        min_face_size: (i32, i32),
        scale_factor: f64,
        min_neighbors: i32,
        head_pose_threshold: f64,
    ) -> PyResult<Self> {
        let face_cascade = CascadeClassifier::new(&model_path)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to load face cascade: {:?}", e)
            ))?;

        let eye_cascade = if let Some(path) = eye_cascade_path {
            Some(CascadeClassifier::new(&path)
                .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                    format!("Failed to load eye cascade: {:?}", e)
                ))?)
        } else {
            None
        };

        Ok(FaceDetector {
            face_cascade,
            eye_cascade,
            min_face_size: Size::new(min_face_size.0, min_face_size.1),
            scale_factor,
            min_neighbors,
            head_pose_threshold,
        })
    }

    /// Detect faces in a frame (numpy array)
    #[pyo3(signature = (frame_data, width, height, channels=3))]
    fn detect_faces(
        &mut self,
        frame_data: Vec<u8>,
        width: i32,
        height: i32,
        channels: i32,
    ) -> PyResult<Vec<FaceDetection>> {
        // Convert raw bytes to OpenCV Mat
        let mat = unsafe {
            Mat::new_rows_cols_with_data(
                height,
                width,
                if channels == 3 { core::CV_8UC3 } else { core::CV_8UC1 },
                frame_data.as_ptr() as *mut std::ffi::c_void,
                core::Mat_AUTO_STEP,
            )
        }
        .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
            format!("Failed to create Mat: {:?}", e)
        ))?;

        // Convert to grayscale if needed
        let gray = if channels == 3 {
            let mut gray_mat = Mat::default();
            imgproc::cvt_color(&mat, &mut gray_mat, imgproc::COLOR_BGR2GRAY, 0)
                .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                    format!("Failed to convert to grayscale: {:?}", e)
                ))?;
            gray_mat
        } else {
            mat.clone()
        };

        // Detect faces
        let mut faces: Vector<Rect> = Vector::new();
        self.face_cascade
            .detect_multi_scale(
                &gray,
                &mut faces,
                self.scale_factor,
                self.min_neighbors,
                0,
                self.min_face_size,
                Size::default(),
            )
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Face detection failed: {:?}", e)
            ))?;

        let mut detections = Vec::new();

        for face_rect in faces.iter() {
            let mut detection = FaceDetection {
                x: face_rect.x,
                y: face_rect.y,
                width: face_rect.width,
                height: face_rect.height,
                confidence: 0.8, // Haar cascade doesn't provide confidence
                pitch: 0.0,
                yaw: 0.0,
                roll: 0.0,
                is_frontal: false,
            };

            // Estimate head pose using eye detection
            if let Some(ref mut eye_cascade) = self.eye_cascade {
                let face_roi = Mat::roi(&gray, face_rect)
                    .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                        format!("Failed to extract ROI: {:?}", e)
                    ))?;

                let mut eyes: Vector<Rect> = Vector::new();
                eye_cascade
                    .detect_multi_scale(
                        &face_roi,
                        &mut eyes,
                        1.1,
                        3,
                        0,
                        Size::new(20, 20),
                        Size::default(),
                    )
                    .ok();

                // Estimate pose based on eye positions
                if eyes.len() >= 2 {
                    let (yaw, pitch) = self.estimate_head_pose(&eyes, face_rect.width, face_rect.height);
                    detection.yaw = yaw;
                    detection.pitch = pitch;
                    detection.is_frontal = yaw.abs() < self.head_pose_threshold
                        && pitch.abs() < self.head_pose_threshold;
                } else {
                    // If we can't detect eyes, assume frontal
                    detection.is_frontal = true;
                }
            } else {
                // No eye cascade, assume frontal
                detection.is_frontal = true;
            }

            detections.push(detection);
        }

        Ok(detections)
    }

    /// Check if face quality is sufficient
    fn check_face_quality(
        &self,
        frame_data: Vec<u8>,
        width: i32,
        height: i32,
        face: &FaceDetection,
        min_brightness: f64,
        min_sharpness: f64,
    ) -> PyResult<bool> {
        let mat = unsafe {
            Mat::new_rows_cols_with_data(
                height,
                width,
                core::CV_8UC3,
                frame_data.as_ptr() as *mut std::ffi::c_void,
                core::Mat_AUTO_STEP,
            )
        }
        .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
            format!("Failed to create Mat: {:?}", e)
        ))?;

        let face_rect = Rect::new(face.x, face.y, face.width, face.height);
        let face_roi = Mat::roi(&mat, face_rect)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to extract face ROI: {:?}", e)
            ))?;

        // Check brightness
        let mean = core::mean(&face_roi, &core::no_array())
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to calculate mean: {:?}", e)
            ))?;
        let brightness = (mean[0] + mean[1] + mean[2]) / 3.0;

        // Check sharpness using Laplacian variance
        let mut gray = Mat::default();
        imgproc::cvt_color(&face_roi, &mut gray, imgproc::COLOR_BGR2GRAY, 0)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to convert to grayscale: {:?}", e)
            ))?;

        let mut laplacian = Mat::default();
        imgproc::laplacian(&gray, &mut laplacian, core::CV_64F, 1, 1.0, 0.0, core::BORDER_DEFAULT)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to calculate Laplacian: {:?}", e)
            ))?;

        let mut mean_val = core::Scalar::default();
        let mut stddev = core::Scalar::default();
        core::mean_std_dev(&laplacian, &mut mean_val, &mut stddev, &core::no_array())
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                format!("Failed to calculate stddev: {:?}", e)
            ))?;

        let sharpness = stddev[0] * stddev[0]; // Variance

        Ok(brightness >= min_brightness && sharpness >= min_sharpness)
    }
}

impl FaceDetector {
    /// Estimate head pose from eye positions
    fn estimate_head_pose(&self, eyes: &Vector<Rect>, face_width: i32, face_height: i32) -> (f64, f64) {
        if eyes.len() < 2 {
            return (0.0, 0.0);
        }

        let eye1 = eyes.get(0).unwrap();
        let eye2 = eyes.get(1).unwrap();

        let eye1_center_x = eye1.x + eye1.width / 2;
        let eye1_center_y = eye1.y + eye1.height / 2;
        let eye2_center_x = eye2.x + eye2.width / 2;
        let eye2_center_y = eye2.y + eye2.height / 2;

        // Calculate yaw (horizontal rotation)
        let eye_distance = ((eye2_center_x - eye1_center_x).pow(2) + 
                           (eye2_center_y - eye1_center_y).pow(2)) as f64;
        let eye_distance = eye_distance.sqrt();
        let expected_distance = face_width as f64 * 0.35;
        
        let yaw = if eye_distance > 0.0 {
            ((expected_distance - eye_distance) / expected_distance) * 45.0
        } else {
            0.0
        };

        // Calculate pitch (vertical rotation)
        let eyes_center_y = (eye1_center_y + eye2_center_y) / 2;
        let face_center_y = face_height / 2;
        let vertical_offset = (eyes_center_y - face_center_y) as f64 / face_height as f64;
        let pitch = vertical_offset * 30.0;

        (yaw.clamp(-45.0, 45.0), pitch.clamp(-30.0, 30.0))
    }
}

/// Python module
#[pymodule]
fn rust_face_detector(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<FaceDetector>()?;
    m.add_class::<FaceDetection>()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_face_detection_creation() {
        let detection = FaceDetection::new();
        assert_eq!(detection.x, 0);
        assert_eq!(detection.y, 0);
    }
}
