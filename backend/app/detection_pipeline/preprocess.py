import cv2
import os
import random
import numpy as np
from PIL import Image, ImageFilter
import torch
from facenet_pytorch import MTCNN
from scenedetect import ContentDetector, SceneManager, open_video
from scipy.optimize import linear_sum_assignment
try:
    import mediapipe as mp
except Exception:
    mp = None

from .config import (
    BLUR_SIGMA,
    BLUR_THRESHOLD,
    EDGE_DENSITY_THRESHOLD,
    FACE_CENTER_WEIGHT,
    FACE_MATCH_CENTER_RATIO_THRESHOLD,
    FACE_MATCH_IOU_THRESHOLD,
    FACE_MOTION_RATIO_THRESHOLD,
    FACE_TRACK_DISTANCE_WEIGHT,
    FACE_CONFIDENCE_THRESHOLD,
    FACE_MARGIN_RATIO,
    MIN_FACE_AREA_PX,
    MAX_TRACKS_PER_VIDEO,
    MIN_TRACK_FRAMES,
    TRACK_QUALITY_WEIGHT,
    TRACK_TEMPORAL_WEIGHT,
    IMG_SIZE,
    INITIAL_FRAME_SAMPLE_SIZE,
    INCONCLUSIVE_BLUR_THRESHOLD,
    INCONCLUSIVE_RES_THRESHOLD,
    JPEG_QUALITY_RANGE,
    MAX_BRIGHTNESS,
    MAX_SAMPLING_FRAMES,
    MIN_SAMPLING_FRAMES,
    MIN_TEMPORAL_FRAME_GAP,
    MIN_BRIGHTNESS,
    MIN_CONTRAST,
    MIN_FACE_SIZE_RATIO,
    MOTION_INTENSITY_THRESHOLD,
    MOTION_RECOVERY_FRAME_OFFSETS,
    MOTION_RECOVERY_MIN_SHARPNESS_GAIN,
    SAMPLING_FPS,
    TENGRAD_THRESHOLD,
    MIN_VALID_FACE_FRAMES,
    MAX_REPRESENTATIVE_FRAMES,
    MTCNN_FAST_MODE,
    MTCNN_MIN_FACE_SIZE,
    MTCNN_FACTOR,
    MTCNN_KEEP_ALL,
    MTCNN_USE_LANDMARKS,
    MTCNN_MAX_DETECT_HEIGHT,
    MTCNN_DETECT_EVERY_N,
    USE_SCENE_DETECT,
    PRIMARY_FACE_DETECTOR,
    FALLBACK_FACE_DETECTOR,
)
device = 'cuda' if torch.cuda.is_available() else 'cpu'
# Tunable MTCNN profile; defaults are biased toward speed for inference.
mtcnn = MTCNN(
    keep_all=MTCNN_KEEP_ALL,
    device=device, 
    min_face_size=MTCNN_MIN_FACE_SIZE,
    factor=MTCNN_FACTOR,
    thresholds=[0.5, 0.6, 0.6], 
    post_process=False
)
haar_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
blazeface_detector = None
blazeface_detector_full = None
if mp is not None:
    try:
        blazeface_detector = mp.solutions.face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=0.50,
        )
    except Exception:
        blazeface_detector = None
    try:
        blazeface_detector_full = mp.solutions.face_detection.FaceDetection(
            model_selection=1,
            min_detection_confidence=0.50,
        )
    except Exception:
        blazeface_detector_full = None

def normalize_lighting(face_crop):
    """
    Applies CLAHE (Contrast Limited Adaptive Histogram Equalization) 
    to the L-channel in LAB color space to normalize shadows and irregular lighting.
    """
    if face_crop is None or face_crop.size == 0:
        return face_crop
    lab = cv2.cvtColor(face_crop, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl, a, b))
    return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

def estimate_pose(landmarks):
    """
    Estimates yaw and pitch penalties from 5 facial landmarks.
    """
    if landmarks is None or len(landmarks) < 5:
        return 0.0
    left_eye, right_eye, nose, left_mouth, right_mouth = landmarks
    # Yaw estimation: compare distance from left eye to nose vs right eye to nose
    dist_left = np.linalg.norm(left_eye - nose)
    dist_right = np.linalg.norm(right_eye - nose)
    yaw_ratio = min(dist_left, dist_right) / max(dist_left, dist_right, 1e-6)
    
    # Pitch estimation: vertical distance from eyes to nose vs nose to mouth
    eye_center = (left_eye + right_eye) / 2.0
    mouth_center = (left_mouth + right_mouth) / 2.0
    dist_upper = np.linalg.norm(eye_center - nose)
    dist_lower = np.linalg.norm(mouth_center - nose)
    pitch_ratio = min(dist_upper, dist_lower) / max(dist_upper, dist_lower, 1e-6)
    
    yaw_penalty = max(0.0, 1.0 - yaw_ratio)
    pitch_penalty = max(0.0, 1.0 - pitch_ratio)
    return float(yaw_penalty * 0.7 + pitch_penalty * 0.3)

class FaceTracker:
    """
    Lightweight Hungarian matching tracker using IOU and center distance.
    """
    def __init__(self, max_disappeared=5):
        self.next_object_id = 0
        self.objects = {} # object_id -> {"box": box, "disappeared": 0, "detections": []}
        self.max_disappeared = max_disappeared

    def register(self, box, detection):
        self.objects[self.next_object_id] = {"box": box, "disappeared": 0, "detections": [detection]}
        self.next_object_id += 1

    def deregister(self, object_id):
        del self.objects[object_id]

    def update(self, detections):
        if len(detections) == 0:
            for object_id in list(self.objects.keys()):
                self.objects[object_id]["disappeared"] += 1
                if self.objects[object_id]["disappeared"] > self.max_disappeared:
                    self.deregister(object_id)
            return

        input_boxes = [det["box"] for det in detections]
        if len(self.objects) == 0:
            for det in detections:
                self.register(det["box"], det)
            return

        object_ids = list(self.objects.keys())
        object_boxes = [self.objects[obj_id]["box"] for obj_id in object_ids]

        cost_matrix = np.zeros((len(object_boxes), len(input_boxes)))
        for i, obj_box in enumerate(object_boxes):
            for j, inp_box in enumerate(input_boxes):
                iou = _compute_iou(obj_box, inp_box)
                dist = _center_distance(obj_box, inp_box)
                cost_matrix[i, j] = dist - (iou * 1000)

        row_ind, col_ind = linear_sum_assignment(cost_matrix)

        used_rows = set()
        used_cols = set()

        for row, col in zip(row_ind, col_ind):
            if cost_matrix[row, col] > 500: # Threshold for matching
                continue
            
            object_id = object_ids[row]
            self.objects[object_id]["box"] = input_boxes[col]
            self.objects[object_id]["disappeared"] = 0
            self.objects[object_id]["detections"].append(detections[col])
            
            used_rows.add(row)
            used_cols.add(col)

        unused_rows = set(range(cost_matrix.shape[0])).difference(used_rows)
        unused_cols = set(range(cost_matrix.shape[1])).difference(used_cols)

        for row in unused_rows:
            object_id = object_ids[row]
            self.objects[object_id]["disappeared"] += 1
            if self.objects[object_id]["disappeared"] > self.max_disappeared:
                self.deregister(object_id)

        for col in unused_cols:
            self.register(input_boxes[col], detections[col])

    def get_top_tracks(self, max_tracks=MAX_TRACKS_PER_VIDEO, min_frames=MIN_TRACK_FRAMES):
        if not self.objects:
            return []
        eligible = [
            (oid, obj) for oid, obj in self.objects.items()
            if len(obj["detections"]) >= min_frames
        ]
        if not eligible:
            return []

        total_detections = sum(len(obj["detections"]) for _, obj in eligible)

        def track_rank(item):
            _, obj = item
            dets = obj["detections"]
            avg_quality = np.mean([d.get("confidence", 0.5) for d in dets])
            temporal_presence = len(dets) / max(total_detections, 1)
            return TRACK_QUALITY_WEIGHT * avg_quality + TRACK_TEMPORAL_WEIGHT * temporal_presence

        eligible.sort(key=track_rank, reverse=True)
        return [obj["detections"] for _, obj in eligible[:max_tracks]]

def get_face_crop(frame, margin_factor=FACE_MARGIN_RATIO):
    """
    Given a BGR opencv frame, detects a face and returns the cropped bounding box with margin.
    """
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(frame_rgb)
    
    try:
        boxes, probs = mtcnn.detect(img_pil)
    except Exception:
        return frame
    
    if boxes is not None and len(boxes) > 0:
        box = boxes[0]
        x1, y1, x2, y2 = box
        
        w = x2 - x1
        h = y2 - y1
        x1 = max(0, x1 - margin_factor * w)
        y1 = max(0, y1 - margin_factor * h)
        x2 = min(frame.shape[1], x2 + margin_factor * w)
        y2 = min(frame.shape[0], y2 + margin_factor * h)
        
        cropped_frame = frame[int(y1):int(y2), int(x1):int(x2)]
        if cropped_frame.size > 0:
            return cropped_frame
    return frame

def _sample_frame_indices(total_frames, n_frames):
    if total_frames <= 0 or n_frames <= 0:
        return []
    if total_frames <= n_frames:
        return list(range(total_frames))
    if n_frames == 1:
        return [total_frames // 2]
    return sorted({int(round(i * (total_frames - 1) / (n_frames - 1))) for i in range(n_frames)})

def detect_faces(frame, detector_type='mtcnn', confidence_threshold=FACE_CONFIDENCE_THRESHOLD, scale=1.0):
    detections = []
    
    # Optimization: Downscale large frames before running detector.
    h_orig, w_orig = frame.shape[:2]
    internal_scale = 1.0
    detect_height = MTCNN_MAX_DETECT_HEIGHT if MTCNN_FAST_MODE else 360
    detect_width = int(detect_height * (16.0 / 9.0))
    if h_orig > detect_height or w_orig > detect_width:
        internal_scale = float(detect_height) / float(h_orig)
        frame = cv2.resize(frame, (int(w_orig * internal_scale), detect_height), interpolation=cv2.INTER_AREA)

    if scale > 1.0:
        h, w = frame.shape[:2]
        frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_LINEAR)
        internal_scale *= scale
    
    if detector_type == 'mtcnn':
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(frame_rgb)
        try:
            if MTCNN_USE_LANDMARKS:
                boxes, probs, landmarks_list = mtcnn.detect(img_pil, landmarks=True)
            else:
                boxes, probs = mtcnn.detect(img_pil)
                landmarks_list = None
        except Exception:
            return []

        if boxes is None or probs is None:
            return detections

        frame_h, frame_w = frame.shape[:2]
        # [ADAPTIVE] Strict minimum face size to prevent tiny/distant face hallucination artifacts
        min_face_size = max(96.0, min(frame_h, frame_w) * (MIN_FACE_SIZE_RATIO * 0.6))

        if np.isscalar(probs):
            probs = [probs]
        if boxes is not None and np.array(boxes).ndim == 1:
            boxes = [boxes]
        if landmarks_list is not None and np.array(landmarks_list).ndim == 2:
            landmarks_list = [landmarks_list]

        for idx, (box, prob) in enumerate(zip(boxes, probs)):
            if box is None or prob is None:
                continue
            
            if internal_scale != 1.0:
                box = [b / internal_scale for b in box]
                
            x1, y1, x2, y2 = box
            width = max(float(x2 - x1), 0.0)
            height = max(float(y2 - y1), 0.0)
            
            # [ADAPTIVE] Tiered validity
            is_valid = float(prob) >= confidence_threshold and min(width, height) >= min_face_size
            is_usable = float(prob) >= 0.55 and min(width, height) >= (min_face_size * 0.4)

            landmarks = landmarks_list[idx] if landmarks_list is not None and idx < len(landmarks_list) else None
            pose_penalty = estimate_pose(landmarks) if (MTCNN_USE_LANDMARKS and landmarks is not None) else 0.0

            detections.append({
                "box": [float(x1), float(y1), float(x2), float(y2)],
                "confidence": float(prob),
                "width": width,
                "height": height,
                "area": width * height,
                "valid": is_valid,
                "usable": is_usable,
                "pose_penalty": pose_penalty
            })
            
    elif detector_type == 'blazeface':
        if blazeface_detector is None:
            return detections

        frame_h, frame_w = frame.shape[:2]
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = blazeface_detector.process(frame_rgb)

        def _parse_blazeface_dets(raw_result, scale_for_output=True):
            parsed = []
            if raw_result is None or not raw_result.detections:
                return parsed
            for det in raw_result.detections:
                score = float(det.score[0]) if det.score else 0.0
                rel = det.location_data.relative_bounding_box
                x = rel.xmin * frame_w
                y = rel.ymin * frame_h
                w = rel.width * frame_w
                h = rel.height * frame_h
                x1 = max(0.0, x)
                y1 = max(0.0, y)
                x2 = min(float(frame_w), x + w)
                y2 = min(float(frame_h), y + h)

                if scale_for_output and internal_scale != 1.0:
                    x1, y1, x2, y2 = (
                        x1 / internal_scale,
                        y1 / internal_scale,
                        x2 / internal_scale,
                        y2 / internal_scale,
                    )

                width = max(float(x2 - x1), 0.0)
                height = max(float(y2 - y1), 0.0)
                parsed.append({
                    "box": [float(x1), float(y1), float(x2), float(y2)],
                    "confidence": score,
                    "width": width,
                    "height": height,
                    "area": width * height,
                    "valid": score >= confidence_threshold and (width * height) >= MIN_FACE_AREA_PX,
                    "usable": score >= 0.45,
                    "pose_penalty": 0.0,
                })
            return parsed

        detections = _parse_blazeface_dets(result)

        if not detections and blazeface_detector_full is not None:
            result_full = blazeface_detector_full.process(frame_rgb)
            detections = _parse_blazeface_dets(result_full)

    elif detector_type == 'haar':
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = haar_cascade.detectMultiScale(gray, scaleFactor=1.05, minNeighbors=3, minSize=(20, 20))
        
        frame_h, frame_w = frame.shape[:2]
        min_face_size = max(96.0, min(frame_h, frame_w) * (MIN_FACE_SIZE_RATIO * 0.4))
        
        for (x, y, w, h) in faces:
            if internal_scale != 1.0:
                x, y, w, h = x/internal_scale, y/internal_scale, w/internal_scale, h/internal_scale
                
            detections.append({
                "box": [float(x), float(y), float(x+w), float(y+h)],
                "confidence": 0.5, 
                "width": float(w),
                "height": float(h),
                "area": float(w * h),
                "valid": min(w, h) >= min_face_size,
                "usable": True,
                "pose_penalty": 0.0
            })
            
    return detections

def _compute_iou(box_a, box_b):
    if box_a is None or box_b is None:
        return 0.0
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    if inter_area <= 0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0 else 0.0

def _box_center(box):
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

def _center_distance(box_a, box_b):
    if box_a is None or box_b is None:
        return 0.0
    ax, ay = _box_center(box_a)
    bx, by = _box_center(box_b)
    return float(np.sqrt(((ax - bx) ** 2) + ((ay - by) ** 2)))

def _compute_face_focus_score(box, frame_shape):
    frame_h, frame_w = frame_shape[:2]
    frame_diag = max(np.sqrt((frame_w ** 2) + (frame_h ** 2)), 1.0)
    center_x, center_y = _box_center(box)
    frame_center = (frame_w / 2.0, frame_h / 2.0)
    center_distance = np.sqrt(((center_x - frame_center[0]) ** 2) + ((center_y - frame_center[1]) ** 2))
    center_score = max(0.0, 1.0 - (center_distance / frame_diag))
    x1, y1, x2, y2 = box
    face_area_ratio = max((x2 - x1) * (y2 - y1), 0.0) / max(frame_h * frame_w, 1.0)
    return float((center_score * FACE_CENTER_WEIGHT) + face_area_ratio)

def _compute_motion_metrics(previous_gray_small, current_gray, previous_box, current_box, frame_shape):
    # current_gray is now pre-resized in the main loop to save memory
    h, w = current_gray.shape[:2]
    if h > 128 or w > 128:
        current_gray_small = cv2.resize(current_gray, (96, 96), interpolation=cv2.INTER_NEAREST)
    else:
        current_gray_small = current_gray
    if previous_gray_small is None:
        return {
            "motion_intensity": 0.0,
            "face_motion_ratio": 0.0,
            "rapid_motion": False,
            "current_gray_small": current_gray_small,
        }

    diff = cv2.absdiff(previous_gray_small, current_gray_small)
    motion_intensity = float(np.mean(diff) / 255.0)
    frame_h, frame_w = frame_shape[:2]
    frame_diag = max(np.sqrt((frame_w ** 2) + (frame_h ** 2)), 1.0)
    face_motion_ratio = _center_distance(previous_box, current_box) / frame_diag if previous_box and current_box else 0.0
    rapid_motion = motion_intensity > MOTION_INTENSITY_THRESHOLD or face_motion_ratio > FACE_MOTION_RATIO_THRESHOLD

    return {
        "motion_intensity": motion_intensity,
        "face_motion_ratio": float(face_motion_ratio),
        "rapid_motion": rapid_motion,
        "current_gray_small": current_gray_small,
    }

def _read_frame_at(cap, frame_index):
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ret, frame = cap.read()
    return frame if ret else None

def _is_matching_face(candidate_box, reference_box, frame_shape):
    if candidate_box is None or reference_box is None:
        return False
    frame_h, frame_w = frame_shape[:2]
    frame_diag = max(np.sqrt((frame_w ** 2) + (frame_h ** 2)), 1.0)
    center_ratio = _center_distance(candidate_box, reference_box) / frame_diag
    iou_score = _compute_iou(candidate_box, reference_box)
    return iou_score >= FACE_MATCH_IOU_THRESHOLD or center_ratio <= FACE_MATCH_CENTER_RATIO_THRESHOLD

def select_primary_face(detections, previous_box=None):
    # [ADAPTIVE] Try valid ones first, fallback to usable ones if necessary
    candidates = [det for det in detections if det.get("valid")]
    if not candidates:
        candidates = [det for det in detections if det.get("usable")]
    
    if not candidates:
        return None

    def score(det):
        area_score = det["area"]
        conf_score = det["confidence"] * 3000.0 
        # [SOFTER TRACKING] Allow for more movement while still prioritizing the same subject
        track_score = _compute_iou(det["box"], previous_box) * 15000.0 if previous_box else 0.0
        distance_penalty = _center_distance(det["box"], previous_box) * (FACE_TRACK_DISTANCE_WEIGHT * 0.3) if previous_box else 0.0
        return area_score + conf_score + track_score - distance_penalty

    return max(candidates, key=score)

def _select_temporally_diverse_candidates(candidates, max_frames):
    if not candidates: return []
    if len(candidates) <= max_frames:
        return sorted(candidates, key=lambda item: item["frame_index"])

    sorted_by_time = sorted(candidates, key=lambda item: item["frame_index"])
    selected = []
    used_indices = set()
    total_candidates = len(sorted_by_time)

    for bucket_idx in range(max_frames):
        start = int(bucket_idx * total_candidates / max_frames)
        end = int((bucket_idx + 1) * total_candidates / max_frames)
        bucket = sorted_by_time[start:end] or [sorted_by_time[min(start, total_candidates - 1)]]
        # Prefer higher score, then higher face confidence
        bucket_sorted = sorted(bucket, key=lambda item: (item.get("score", 0), item.get("face_confidence", 0)), reverse=True)

        for candidate in bucket_sorted:
            if any(abs(candidate["frame_index"] - picked["frame_index"]) < MIN_TEMPORAL_FRAME_GAP for picked in selected):
                continue
            selected.append(candidate)
            used_indices.add(candidate["frame_index"])
            break

    # Fill remaining slots with the best overall candidates regardless of buckets
    if len(selected) < max_frames:
        remaining = sorted(
            [item for item in candidates if item["frame_index"] not in used_indices],
            key=lambda item: (item.get("score", 0), item.get("face_confidence", 0)),
            reverse=True,
        )
        for candidate in remaining:
            if any(abs(candidate["frame_index"] - picked["frame_index"]) < MIN_TEMPORAL_FRAME_GAP for picked in selected):
                continue
            selected.append(candidate)
            used_indices.add(candidate["frame_index"])
            if len(selected) == max_frames:
                break

    return sorted(selected[:max_frames], key=lambda item: item["frame_index"])

def crop_face_from_box(frame, box, margin_factor=FACE_MARGIN_RATIO):
    x1, y1, x2, y2 = box
    w = x2 - x1
    h = y2 - y1
    x1 = max(0, x1 - margin_factor * w)
    y1 = max(0, y1 - margin_factor * h)
    x2 = min(frame.shape[1], x2 + margin_factor * w)
    y2 = min(frame.shape[0], y2 + margin_factor * h)
    cropped_frame = frame[int(y1):int(y2), int(x1):int(x2)]
    return cropped_frame if cropped_frame.size > 0 else None

def analyze_frame_quality(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    gradient_magnitude = np.sqrt((sobel_x ** 2) + (sobel_y ** 2))
    tenengrad_score = float(np.mean(gradient_magnitude))
    edge_density = float(np.count_nonzero(cv2.Canny(gray, 80, 160))) / float(gray.size)
    brightness = float(gray.mean())
    contrast = float(gray.std())
    
    # [RESTORED QUALITY] Tightened thresholds to ensure high-accuracy deepfake detection.
    # We allow slightly more than baseline but reject blurry/dark frames that confuse models.
    is_blurry = (
        blur_score < (BLUR_THRESHOLD * 0.85)
        or tenengrad_score < (TENGRAD_THRESHOLD * 0.85)
        or edge_density < (EDGE_DENSITY_THRESHOLD * 0.75)
        or contrast < (MIN_CONTRAST * 0.80)
    )
    is_too_dark = brightness < (MIN_BRIGHTNESS * 0.80)
    is_overexposed = brightness > (MAX_BRIGHTNESS * 1.10)

    quality_score = 0.0
    quality_score += min(blur_score / max(BLUR_THRESHOLD * 1.5, 1.0), 1.5)
    quality_score += min(tenengrad_score / max(TENGRAD_THRESHOLD * 1.5, 1.0), 1.5)
    quality_score += min(edge_density / max(EDGE_DENSITY_THRESHOLD * 1.5, 1.0), 1.0)
    quality_score += min(contrast / max(MIN_CONTRAST * 1.5, 1.0), 1.0)
    mid_brightness = (MIN_BRIGHTNESS + MAX_BRIGHTNESS) / 2.0
    brightness_span = max((MAX_BRIGHTNESS - MIN_BRIGHTNESS) / 2.0, 1.0)
    quality_score += max(0.0, 1.0 - abs(brightness - mid_brightness) / brightness_span)

    return {
        "blur_score": blur_score,
        "tenengrad_score": tenengrad_score,
        "edge_density": edge_density,
        "brightness": brightness,
        "contrast": contrast,
        "is_blurry": is_blurry,
        "is_too_dark": is_too_dark,
        "is_overexposed": is_overexposed,
        "is_valid": not (is_blurry or is_too_dark or is_overexposed),
        "quality_score": quality_score,
    }

def _compute_edge_sharpness_ratio(frame, face_box):
    """
    [PLUS POINT] Detects unnatural sharpness differences between face and background.
    Deepfakes often have a 'halo' or mismatched sharpness at the edges.
    """
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = [int(b) for b in face_box]
    
    # Extract face edge region
    face_edge = frame[max(0, y1-5):min(h, y1+5), x1:x2]
    # Extract nearby background/neck region
    bg_edge = frame[max(0, y1-15):max(0, y1-5), x1:x2]
    
    if face_edge.size == 0 or bg_edge.size == 0:
        return 1.0 # Neutral
        
    f_blur = cv2.Laplacian(cv2.cvtColor(face_edge, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    b_blur = cv2.Laplacian(cv2.cvtColor(bg_edge, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    
    return float(f_blur / max(b_blur, 1.0))

def _compute_environmental_consistency(frame, face_box):
    """
    [PLUS POINT] Detects lighting/color mismatches (Face-swaps).
    Compares the color distribution of the face vs the neck/shoulders.
    """
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = [int(b) for b in face_box]
    
    # Face region
    face = frame[y1:y2, x1:x2]
    # 'Environment' region (below face - neck/shoulders)
    env_h = int((y2 - y1) * 0.4)
    env = frame[y2:min(h, y2+env_h), x1:x2]
    
    if face.size == 0 or env.size == 0:
        return 1.0 # Neutral
        
    # [CALIBRATION] Use Lab color space (a and b channels) to focus on skin-tone similarity
    # ignoring L (Lightness) which causes false positives in dynamic lighting.
    f_lab = cv2.cvtColor(face, cv2.COLOR_BGR2Lab)
    e_lab = cv2.cvtColor(env, cv2.COLOR_BGR2Lab)
    
    # Histogram for 'a' and 'b' channels
    f_hist = cv2.calcHist([f_lab], [1, 2], None, [16, 16], [0, 256, 0, 256])
    e_hist = cv2.calcHist([e_lab], [1, 2], None, [16, 16], [0, 256, 0, 256])
    
    cv2.normalize(f_hist, f_hist, 0, 1, cv2.NORM_MINMAX)
    cv2.normalize(e_hist, e_hist, 0, 1, cv2.NORM_MINMAX)
    
    # Bhattacharyya distance: 0 = perfect match, 1 = no match. 
    # Convert to similarity: 1.0 = perfect match.
    dist = cv2.compareHist(f_hist, e_hist, cv2.HISTCMP_BHATTACHARYYA)
    return float(max(0.0, 1.0 - dist))



def _build_face_candidate(frame, frame_index, primary_face, motion_metrics,
                          low_res_input=False):
    """
    Builds a face candidate dict from a detected face, including forensic metrics.
    """
    face_crop = crop_face_from_box(frame, primary_face["box"])
    if face_crop is None:
        return None, "small_face"

    # Apply CLAHE to normalize lighting
    face_crop = normalize_lighting(face_crop)

    quality = analyze_frame_quality(face_crop)
    face_size_ratio = min(primary_face["width"], primary_face["height"]) / max(min(frame.shape[:2]), 1)
    face_focus_score = _compute_face_focus_score(primary_face["box"], frame.shape)

    # Existing forensic consistency metrics
    edge_ratio = _compute_edge_sharpness_ratio(frame, primary_face["box"])
    env_consistency = _compute_environmental_consistency(frame, primary_face["box"])

    candidate = {
        "frame_index": int(frame_index),
        "frame": cv2.resize(face_crop, (IMG_SIZE, IMG_SIZE)),
        "full_frame": frame.copy(),
        "box": primary_face["box"],
        "quality": quality,
        "face_confidence": primary_face["confidence"],
        "face_size_ratio": float(face_size_ratio),
        "face_focus_score": float(face_focus_score),
        "motion_intensity": float(motion_metrics["motion_intensity"]),
        "face_motion_ratio": float(motion_metrics["face_motion_ratio"]),
        "edge_sharpness_ratio": float(edge_ratio),
        "env_consistency": float(env_consistency),
        "pose_penalty": primary_face.get("pose_penalty", 0.0),
    }

    candidate["marginal"] = False

    if primary_face.get("pose_penalty", 0.0) > 0.4:
        candidate["marginal"] = True

    if not quality["is_valid"]:
        candidate["marginal"] = True

    if motion_metrics["rapid_motion"] and quality["blur_score"] < (BLUR_THRESHOLD * 0.9):
        candidate["marginal"] = True

    if edge_ratio > 3.0 or edge_ratio < 0.3:
        candidate["marginal"] = True

    candidate_score = (
        (quality["quality_score"] * 1.5)
        + (primary_face["confidence"] * 1.2)
        + face_size_ratio
        + face_focus_score
        + max(0.0, 1.0 - (motion_metrics["motion_intensity"] * 1.5))
        + (env_consistency * 1.0)
    )

    if candidate.get("marginal"):
        candidate_score *= 0.2

    candidate["score"] = float(candidate_score)
    return candidate, None

class AdaptiveFrameSampler:
    def __init__(self, video_path):
        self.video_path = video_path
        self.cap = cv2.VideoCapture(video_path)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.duration = self.total_frames / self.fps if self.fps > 0 else 0
        
    def get_sample_indices(self):
        # [ADAPTIVE] Denser sampling for short videos
        sampling_rate = SAMPLING_FPS
        if self.duration < 10: sampling_rate = 1.5
        elif self.duration < 30: sampling_rate = 1.0

        n_frames = int(self.duration * sampling_rate)
        n_frames = max(MIN_SAMPLING_FRAMES, min(MAX_SAMPLING_FRAMES, n_frames))
        if not USE_SCENE_DETECT:
            return _sample_frame_indices(self.total_frames, n_frames)
        # Diversity-aware sampling using SceneDetect
        # Optimization: Limit scene detection to the first 120 seconds for speed.
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector())
        try:
            video = open_video(self.video_path)
            # Detect scenes only in the first 120 seconds (enough for diversity)
            scene_manager.detect_scenes(video=video, end_time="00:02:00")
            scene_list = scene_manager.get_scene_list()
        except Exception:
            scene_list = []
        
        if not scene_list:
            return _sample_frame_indices(self.total_frames, n_frames)
        
        indices = []
        frames_per_scene = max(1, n_frames // len(scene_list))
        for scene in scene_list:
            start_frame = scene[0].get_frames()
            end_frame = scene[1].get_frames()
            scene_indices = _sample_frame_indices(end_frame - start_frame, frames_per_scene)
            indices.extend([idx + start_frame for idx in scene_indices])
            
        if len(indices) < n_frames:
            scene_list.sort(key=lambda x: x[1].get_frames() - x[0].get_frames(), reverse=True)
            for scene in scene_list:
                if len(indices) >= n_frames: break
                start_frame = scene[0].get_frames()
                end_frame = scene[1].get_frames()
                mid = (start_frame + end_frame) // 2
                if mid not in indices:
                    indices.append(mid)
                    
        return sorted(list(set(indices)))[:n_frames]
    
    def close(self):
        self.cap.release()

def extract_face_frames_for_inference(video_path, output_dir, sample_size=None, max_frames=None):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    sampler = AdaptiveFrameSampler(video_path)
    frame_indices = sampler.get_sample_indices()
    
    cap_temp = cv2.VideoCapture(video_path)
    vw = int(cap_temp.get(cv2.CAP_PROP_FRAME_WIDTH))
    vh = int(cap_temp.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap_temp.release()
    
    low_resolution_input = min(vw, vh) < 224
    
    previous_box = None
    previous_gray_small = None
    candidates = []
    
    filtered_out = {
        "no_face": 0, "small_face": 0, "blurry": 0, "low_threshold_fallback_used": 0,
        "interpolation_fallback_used": 0, "haar_fallback_used": 0
    }
    
    multi_face_frames = 0
    high_motion_frames = 0
    motion_scores = []

    tracker = FaceTracker(max_disappeared=5)

    cap = sampler.cap
    sampled_frame_map = {}
    frame_indices_sorted = sorted(set(frame_indices))
    wanted = set(frame_indices_sorted)
    current_pos = 0
    target_ptr = 0

    while target_ptr < len(frame_indices_sorted):
        target_idx = frame_indices_sorted[target_ptr]
        ret, frame = cap.read()
        if not ret:
            break
        if current_pos in wanted:
            sampled_frame_map[current_pos] = frame.copy()
            target_ptr += 1
        current_pos += 1

    for frame_pos, idx in enumerate(frame_indices):
        frame = sampled_frame_map.get(idx)
        if frame is None:
            continue

        is_interpolated = False
        if MTCNN_DETECT_EVERY_N > 1 and (frame_pos % MTCNN_DETECT_EVERY_N) != 0:
            tracker.update([])
            continue

        primary_detector = PRIMARY_FACE_DETECTOR if PRIMARY_FACE_DETECTOR in ("haar", "mtcnn", "blazeface") else "mtcnn"
        fallback_detector = FALLBACK_FACE_DETECTOR if FALLBACK_FACE_DETECTOR in ("haar", "mtcnn", "blazeface") else "haar"

        if primary_detector == "mtcnn":
            detections = detect_faces(frame, 'mtcnn', confidence_threshold=0.50)
        elif primary_detector == "blazeface":
            detections = detect_faces(frame, 'blazeface', confidence_threshold=0.55)
        else:
            detections = detect_faces(frame, 'haar')

        if not detections and fallback_detector != primary_detector:
            if fallback_detector == "mtcnn":
                detections = detect_faces(frame, 'mtcnn', confidence_threshold=0.50)
            elif fallback_detector == "blazeface":
                detections = detect_faces(frame, 'blazeface', confidence_threshold=0.55)
            else:
                detections = detect_faces(frame, 'haar')
            if detections:
                filtered_out["haar_fallback_used"] += 1
                is_interpolated = True

        if not detections:
            filtered_out["no_face"] += 1
            tracker.update([])
            continue

        if len(detections) > 1:
            multi_face_frames += 1

        valid_detections = [d for d in detections if d.get("usable") or d.get("valid")]
        for d in valid_detections:
            d["frame_index"] = idx
            d["is_interpolated"] = is_interpolated
            
        tracker.update(valid_detections)

    sampler.close()

    top_tracks = tracker.get_top_tracks()
    if not top_tracks:
        filtered_out["small_face"] += len(frame_indices)

    candidates = []

    for track_dets in top_tracks:
        previous_box = None
        previous_gray_small = None

        for det in track_dets:
            idx = det["frame_index"]
            frame = sampled_frame_map.get(idx)
            if frame is None:
                continue

            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            motion_metrics = _compute_motion_metrics(
                previous_gray_small, frame_gray, previous_box, det["box"], frame.shape
            )
            previous_gray_small = motion_metrics["current_gray_small"]
            if motion_metrics["rapid_motion"]:
                high_motion_frames += 1
            motion_scores.append(motion_metrics["motion_intensity"])

            previous_box = det["box"]
            candidate, _ = _build_face_candidate(
                frame, idx, det, motion_metrics,
                low_res_input=low_resolution_input,
            )

            if candidate and det.get("is_interpolated"):
                candidate["marginal"] = True
                candidate["score"] *= 0.8

            if candidate:
                candidates.append(candidate)
            
    # Final selection: Sort by score (quality + confidence) and pick top-K
    candidates.sort(key=lambda x: x.get("score", 0), reverse=True)
    
    final_count = max(MIN_VALID_FACE_FRAMES, min(len(frame_indices), MAX_REPRESENTATIVE_FRAMES))
    selected = _select_temporally_diverse_candidates(candidates, final_count)
    
    # [PLUS POINT] Aggregate Forensic Metrics
    avg_env_consistency = np.mean([c["env_consistency"] for c in selected]) if selected else 1.0
    avg_edge_ratio = np.mean([c["edge_sharpness_ratio"] for c in selected]) if selected else 1.0
    # Temporal Jitter calculation
    jitter_score = 0.0
    if len(selected) > 1:
        centers = np.array([( (c["box"][0] + c["box"][2]) / 2, (c["box"][1] + c["box"][3]) / 2 ) for c in selected])
        shifts = np.sqrt(np.sum(np.diff(centers, axis=0)**2, axis=1))
        # [CALIBRATION] Normalize jitter by mean shift (Coefficient of Variation)
        # Low ratio (<0.3) = smooth movement. High ratio (>0.5) = erratic jitter.
        mean_shift = np.mean(shifts)
        jitter_score = (np.std(shifts) / (mean_shift + 1.0)) if mean_shift > 0 else 0

    face_detection_failed = len(selected) < 5
    avg_blur = np.mean([c["quality"]["blur_score"] for c in selected]) if selected else 0
    high_blur_input = avg_blur < INCONCLUSIVE_BLUR_THRESHOLD

    selected_frames = []
    for i, item in enumerate(selected):
        face_filename = f"frame_{i:03d}.jpg"
        face_path = os.path.join(output_dir, face_filename)
        cv2.imwrite(face_path, item["frame"])
        full_frame_filename = f"full_frame_{i:03d}.jpg"
        full_frame_path = os.path.join(output_dir, full_frame_filename)
        if "full_frame" in item:
            cv2.imwrite(full_frame_path, item["full_frame"])
        selected_frames.append({
            "frame_index": item["frame_index"],
            "frame_path": face_path,
            "full_frame_path": full_frame_path if "full_frame" in item else face_path,
            "quality_score": round(item["quality"]["quality_score"], 4),
        })

    return {
        "selected_frames": selected_frames,
        "sampled_frames": len(frame_indices),
        "valid_face_frames": len(candidates),
        "filtered_out": filtered_out,
        "face_detection_failed": face_detection_failed,
        "low_resolution_input": low_resolution_input,
        "high_blur_input": high_blur_input,
        "avg_blur_score": round(float(avg_blur), 2),
        "selective_enhancement_count": 0,
        "forensics": {
            "temporal_jitter": float(jitter_score),
            "env_consistency": float(avg_env_consistency),
            "edge_sharpness_ratio": float(avg_edge_ratio),
        }
    }

def extract_full_frames(video_path, output_dir, n_frames=15):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        return []

    # Step 1: Fast Scoring Pass (Low-res, no memory copies)
    candidate_size = min(total_frames, n_frames * 4)
    frame_indices = _sample_frame_indices(total_frames, candidate_size)
    
    scored_indices = []
    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret: continue
        
        # Micro-resize for ultra-fast scoring
        small = cv2.resize(frame, (128, 128), interpolation=cv2.INTER_NEAREST)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        
        # Calculate Interest (Complexity + Information)
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        std = np.std(gray)
        mean = np.mean(gray)
        
        # Penalty for extreme exposure (too dark/bright)
        exposure_penalty = 1.0
        if mean < 20 or mean > 235: exposure_penalty = 0.15
            
        score = (std * np.log1p(lap_var)) * exposure_penalty
        scored_indices.append({"idx": idx, "score": score})

    # Pick top N
    scored_indices.sort(key=lambda x: x["score"], reverse=True)
    winners = sorted(scored_indices[:n_frames], key=lambda x: x["idx"])
    
    # Step 2: Targeted Extraction Pass
    extracted_paths = []
    for i, item in enumerate(winners):
        cap.set(cv2.CAP_PROP_POS_FRAMES, item["idx"])
        ret, frame = cap.read()
        if not ret: continue
        
        # Resize to intermediate 720p if needed to save disk space/memory
        if frame.shape[0] > 720:
            frame = cv2.resize(frame, (int(frame.shape[1] * (720/frame.shape[0])), 720), interpolation=cv2.INTER_AREA)

        frame_resized = cv2.resize(frame, (IMG_SIZE, IMG_SIZE))
        frame_name = f"full_frame_{i:03d}.jpg"
        frame_path = os.path.join(output_dir, frame_name)
        cv2.imwrite(frame_path, frame_resized)
        extracted_paths.append(frame_path)

    cap.release()
    return extracted_paths
