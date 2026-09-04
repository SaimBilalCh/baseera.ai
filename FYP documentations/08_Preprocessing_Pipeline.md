# Preprocessing Pipeline

## 1. Overview
Complete pipeline from raw video to model-ready input:
**Raw Video → Video Decoding → Adaptive Frame Sampling → Face Detection → Face Tracking/Cropping → Quality Scoring → Representative Frame Selection → Model Input**

## 2. Pipeline Stages

### Stage 1: Video Decoding
- OpenCV `VideoCapture` for frame extraction
- FFmpeg fallback for corrupted regions
- Resumable per-video caching (`outputs/deepfake_detector/preprocessing/`)

### Stage 2: Adaptive Frame Sampling
- **AdaptiveFrameSampler** class
- Sampling rate based on video duration:
  - <10s: 1.5 fps
  - <30s: 1.0 fps
  - ≥30s: 0.5 fps
- Target: 12-30 valid face-containing frames per video
- Optional SceneDetect integration (`USE_SCENE_DETECT` env var)
- Frames spread uniformly across video duration (not consecutive)

### Stage 3: Face Detection
- **Primary**: BlazeFace (MediaPipe FaceDetection)
  - Short-range model (`model_selection=0`, conf ≥ 0.50)
  - Full-range fallback (`model_selection=1`, conf ≥ 0.50) for small/far faces
- **Fallback**: MTCNN (facenet-pytorch)
  - `keep_all=False`, `min_face_size=56`, `factor=0.9`
  - Thresholds: [0.5, 0.6, 0.6]
  - `fast_mode=True`, `max_detect_height=300`
- **Last resort**: Haar Cascade (OpenCV)
  - `scaleFactor=1.05`, `minNeighbors=3`, `minSize=(20,20)`

### Stage 4: Face Tracking (Hungarian Matching)
- **FaceTracker** class with IOU + center-distance cost matrix
- Matching threshold: 500
- `max_disappeared=5`
- Up to 3 tracks per video, each with ≥ 3 frames
- Track ranking: `0.6 × quality + 0.4 × temporal_presence`
- Prevents identity mixing across frames

### Stage 5: Face Cropping
- **Face margin ratio**: 0.30 (30% of box width/height added around face)
- Keeps: jawline, cheeks, ears, hairline, neck, face/background boundary
- Crops clamped to image boundaries
- Minimum face area: 4096 px² (64×64)

### Stage 6: Quality Scoring
Every detection gets a quality score in [0,1]:

| Component | Weight | Description |
|-----------|--------|-------------|
| Confidence | 0.3 | BlazeFace detection confidence |
| Area | 0.2 | Face area relative to frame |
| Position | 0.2 | Distance from frame center |
| Sharpness | 0.3 | Laplacian variance of crop |

- Visibility penalty (0.7) if box clipped at frame edge

### Stage 7: Forensic Metrics
Per-frame analysis:
- Laplacian blur score
- Tenengrad gradient score
- Edge density
- Brightness and contrast
- Edge sharpness ratio (face vs background "halo" detection)
- Environmental consistency (Bhattacharyya distance in Lab color space)
- Face focus score
- Motion metrics (frame differencing, face motion ratio)
- Pose penalty (yaw/pitch estimation from landmarks)

### Stage 8: Representative Frame Selection
- Bucket-based diversity with outlier filtering
- 10-15 representative frames selected from temporal buckets
- Ensures temporal diversity in the selected frames

## 3. AI-Only Fallback (No Face Detection)
- When < 10 valid face frames detected
- Falls back to full-frame analysis
- Content-aware sampling: `interest_score = std * log1p(lap_var) * exposure_penalty`
- 15 informative frames selected
- Optionally resized to 720p
- Only AI detector runs (deepfake module reported as unavailable)

## 4. Image Preprocessing for Model Input
- Resize to 224×224
- RGB conversion (OpenCV BGR → RGB)
- ImageNet normalization: mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
- JPEG quality for stored crops: 92 (v1) / 95 (v2)

## 5. Configuration Parameters

### Frame Sampling
| Parameter | Value |
|-----------|-------|
| INITIAL_FRAME_SAMPLE_SIZE | 24 |
| FRAME_SAMPLE_SIZES | (24, 48) |
| MIN_VALID_FACE_FRAMES | 10 |
| MIN_REPRESENTATIVE_FRAMES | 10 |
| MAX_REPRESENTATIVE_FRAMES | 15 |
| REPRESENTATIVE_FRAME_BUCKETS | 10 |

### Face Detection
| Parameter | Value |
|-----------|-------|
| FACE_CONFIDENCE_THRESHOLD | 0.50 |
| MIN_FACE_SIZE_RATIO | 0.05 |
| MTCNN_MIN_FACE_SIZE | 56 |
| MTCNN_MAX_DETECT_HEIGHT | 300 |
| PRIMARY_FACE_DETECTOR | blazeface |
| FALLBACK_FACE_DETECTOR | mtcnn |

### Quality Thresholds
| Parameter | Value |
|-----------|-------|
| BLUR_THRESHOLD | 70.0 |
| TENGRAD_THRESHOLD | 15.0 |
| EDGE_DENSITY_THRESHOLD | 0.012 |
| MIN_CONTRAST | 24.0 |
| MIN_BRIGHTNESS | 30.0 |
| MAX_BRIGHTNESS | 225.0 |
| INCONCLUSIVE_BLUR_THRESHOLD | 30.0 |
| INCONCLUSIVE_RES_THRESHOLD | 144 |

### Face Tracking
| Parameter | Value |
|-----------|-------|
| FACE_MARGIN_RATIO | 0.30 |
| MIN_FACE_AREA_PX | 4096 |
| MAX_TRACKS_PER_VIDEO | 3 |
| MIN_TRACK_FRAMES | 3 |
| TRACK_QUALITY_WEIGHT | 0.6 |
| TRACK_TEMPORAL_WEIGHT | 0.4 |

## 6. Handling Edge Cases

### Missing Faces
- Falls back to full-frame analysis
- Deepfake module marked as unavailable

### Multiple Faces
- Up to 3 tracks maintained
- Each track represents a different person
- Identity never mixed across tracks

### Failed Videos
- Videos that fail decoding logged in preprocessing_report.csv
- Excluded from all splits

### Invalid Frames
- Frames with no face detection skipped
- Frames below quality thresholds filtered
- Count tracked in metadata.json

## 7. Preprocessing Statistics
- v1: 848/850 videos processed successfully
- v2: 998/1000 videos processed successfully
- 2 consistent failures: sdf02.mp4, sdf03.mp4 (HTML pages, not videos)
- Average frames per video: 12-28 (pipeline version dependent)
- Average face tracks per video: 1-3
- Cached as JPEG crops + metadata.json per video
