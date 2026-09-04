import os


def _env_bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")

# Base Directory Calculation (Project Root)
# d:\baseera-ai\backend\app\detection_pipeline\config.py -> 4 levels up
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Dataset Paths
FF_PATH = os.path.join(BASE_DIR, "frontend", "public", "datasets", "FaceForensics++_C23")
CELEBDF_PATH = os.path.join(BASE_DIR, "frontend", "public", "datasets", "CELEB-DF")

# Output and Model Paths
DATASET_ROOT = os.path.join(BASE_DIR, "backend", "data", "deepfake_dataset")
MODEL_PATH = os.path.join(BASE_DIR, "backend", "data", "best_model.pth")
UPLOADS_DIR = os.path.join(BASE_DIR, "backend", "data", "uploads")

# Hyperparameters
IMG_SIZE = 224
BATCH_SIZE = 2
EPOCHS = 15
FRAMES_PER_VIDEO = int(os.getenv("FRAMES_PER_VIDEO", "12"))
SAMPLING_FPS = 0.5
MIN_SAMPLING_FRAMES = 12
MAX_SAMPLING_FRAMES = 30
INITIAL_FRAME_SAMPLE_SIZE = int(os.getenv("INITIAL_FRAME_SAMPLE_SIZE", "24"))
FRAME_SAMPLE_SIZES = tuple(
    int(x.strip())
    for x in os.getenv("FRAME_SAMPLE_SIZES", "24,48").split(",")
    if x.strip()
)
MIN_VALID_FACE_FRAMES = 10
MIN_REPRESENTATIVE_FRAMES = 10
MAX_REPRESENTATIVE_FRAMES = 15
REPRESENTATIVE_FRAME_BUCKETS = 10
LEARNING_RATE = 1e-4

# Augmentation Parameters
JPEG_QUALITY_RANGE = (10, 50)
BLUR_SIGMA = 1.0

# Inference thresholds
FACE_CONFIDENCE_THRESHOLD = 0.50  # Raised from 0.40 to reduce false detections
MAX_FACE_ROTATION_DEGREES = 35     # Threshold for profile view acceptance
MIN_FACE_SIZE_RATIO = 0.05         # Lowered from 0.10 to capture distant/small faces
FACE_TRACK_DISTANCE_WEIGHT = 250.0
FACE_CENTER_WEIGHT = 1.25
BLUR_THRESHOLD = 70.0
TENGRAD_THRESHOLD = 15.0
EDGE_DENSITY_THRESHOLD = 0.012
MIN_CONTRAST = 24.0
MIN_BRIGHTNESS = 30.0
MAX_BRIGHTNESS = 225.0
INCONCLUSIVE_BLUR_THRESHOLD = 30.0
INCONCLUSIVE_RES_THRESHOLD = 144
MOTION_INTENSITY_THRESHOLD = 0.18
FACE_MOTION_RATIO_THRESHOLD = 0.22
MOTION_RECOVERY_FRAME_OFFSETS = (-2, -1, 1, 2)
FACE_MATCH_IOU_THRESHOLD = 0.12
FACE_MATCH_CENTER_RATIO_THRESHOLD = 0.18
MOTION_RECOVERY_MIN_SHARPNESS_GAIN = 1.15
FAKE_FRAME_THRESHOLD = 0.50
FAKE_VIDEO_SCORE_THRESHOLD = 0.60
REAL_VIDEO_SCORE_THRESHOLD = 0.40
AVG_FAKE_DECISION_THRESHOLD = 0.68
FAKE_RATIO_DECISION_THRESHOLD = 0.65
HYBRID_FAKE_DECISION_THRESHOLD = 0.72
AVG_REAL_DECISION_THRESHOLD = 0.35
REAL_RATIO_DECISION_THRESHOLD = 0.35
TEMPORAL_INCONSISTENCY_THRESHOLD = 0.45
TEMPORAL_PENALTY_WEIGHT = 0.12
MULTI_FACE_SCORE_PENALTY = 0.03
MIN_FRAME_COVERAGE_RATIO = 0.67
MIN_TEMPORAL_FRAME_GAP = 2
CALIBRATED_FAKE_THRESHOLD = 0.68
CALIBRATED_REAL_THRESHOLD = 0.32
LOW_QUALITY_FAKE_THRESHOLD_DELTA = 0.08
LOW_QUALITY_REAL_THRESHOLD_DELTA = 0.05

# MTCNN performance tuning (inference-time)
MTCNN_FAST_MODE = _env_bool("MTCNN_FAST_MODE", True)
MTCNN_MIN_FACE_SIZE = int(os.getenv("MTCNN_MIN_FACE_SIZE", "56"))
MTCNN_FACTOR = float(os.getenv("MTCNN_FACTOR", "0.9"))
MTCNN_KEEP_ALL = _env_bool("MTCNN_KEEP_ALL", False)
MTCNN_USE_LANDMARKS = _env_bool("MTCNN_USE_LANDMARKS", False)
MTCNN_MAX_DETECT_HEIGHT = int(os.getenv("MTCNN_MAX_DETECT_HEIGHT", "300"))
MTCNN_DETECT_EVERY_N = max(1, int(os.getenv("MTCNN_DETECT_EVERY_N", "1")))
USE_SCENE_DETECT = _env_bool("USE_SCENE_DETECT", False)

# Detector routing
PRIMARY_FACE_DETECTOR = os.getenv("PRIMARY_FACE_DETECTOR", "blazeface").strip().lower()
FALLBACK_FACE_DETECTOR = os.getenv("FALLBACK_FACE_DETECTOR", "mtcnn").strip().lower()

BRIGHTNESS_OUTLIER_TOLERANCE = 55.0
MOTION_OUTLIER_TOLERANCE = 0.20
FACE_SIZE_OUTLIER_TOLERANCE = 0.25

# Training-aligned face cropping parameters
FACE_MARGIN_RATIO = 0.30
MIN_FACE_AREA_PX = 64 * 64  # 4096 px² — raised to reject tiny/hallucinated faces
MAX_TRACKS_PER_VIDEO = 3
MIN_TRACK_FRAMES = 3
TRACK_QUALITY_WEIGHT = 0.6
TRACK_TEMPORAL_WEIGHT = 0.4

# Split
TRAIN_VAL_SPLIT = 0.8
