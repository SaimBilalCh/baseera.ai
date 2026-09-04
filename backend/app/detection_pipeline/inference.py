"""
Modular inference orchestrator for Baseera AI detection pipeline.
Runs registered detection modules against sampled video frames and
aggregates results into a unified verdict.
"""
import os
import asyncio
import tempfile
import time
import shutil
import math
from typing import Optional

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms

from .config import (
    IMG_SIZE,
    FRAME_SAMPLE_SIZES,
    FRAMES_PER_VIDEO,
    MIN_VALID_FACE_FRAMES,
    MAX_REPRESENTATIVE_FRAMES,
    REPRESENTATIVE_FRAME_BUCKETS,
    INCONCLUSIVE_BLUR_THRESHOLD,
    INCONCLUSIVE_RES_THRESHOLD,
    BRIGHTNESS_OUTLIER_TOLERANCE,
    MOTION_OUTLIER_TOLERANCE,
    FACE_SIZE_OUTLIER_TOLERANCE,
)
from .preprocess import extract_face_frames_for_inference, extract_full_frames
from ..core.config import settings

# ---------------------------------------------------------------------------
# Plugin registry
# ---------------------------------------------------------------------------
_DETECTORS: dict[str, "BaseDetector"] = {}


def register_detector(detector):
    _DETECTORS[detector.name] = detector


def get_all_detectors() -> dict:
    return dict(_DETECTORS)


def _cleanup_temp_dirs(dirs):
    for td in dirs:
        try:
            shutil.rmtree(td, ignore_errors=True)
        except Exception:
            pass


# Auto-register built-in modules
from ..services.deepfake_detector import DeepfakeEfficientNetDetector
from ..services.ai_generated_detector import AIDinoDetector
from ..services.audio_detector import SpectraAASIST3AudioDetector

register_detector(DeepfakeEfficientNetDetector())
register_detector(AIDinoDetector())
register_detector(SpectraAASIST3AudioDetector())



# ---------------------------------------------------------------------------
# Utility functions (kept from original pipeline)
# ---------------------------------------------------------------------------

def _safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _moving_average(values, window=3):
    if len(values) < window:
        return float(np.mean(values)) if values else 0.0
    arr = np.array(values, dtype=float)
    kernel = np.ones(window) / window
    smoothed = np.convolve(arr, kernel, mode="valid")
    return float(smoothed[-1]) if len(smoothed) > 0 else float(arr[-1])


def _evenly_sample_paths(frame_paths, max_frames):
    if len(frame_paths) <= max_frames:
        return frame_paths
    indices = np.linspace(0, len(frame_paths) - 1, max_frames, dtype=int)
    return [frame_paths[i] for i in indices]


def _split_frame_confidence_ranges(frame_scores):
    confident, uncertain = [], []
    for i, s in enumerate(frame_scores):
        if s <= 0.2 or s >= 0.8:
            confident.append(i)
        else:
            uncertain.append(i)
    return confident, uncertain


def _confidence_bucket(score):
    if score >= 0.8:
        return "High"
    if score >= 0.5:
        return "Medium"
    return "Low"


def _compute_coverage_ratio(total_frames_analyzed):
    return min(total_frames_analyzed / FRAMES_PER_VIDEO, 1.0)


def _compute_temporal_inconsistency(frame_probs):
    if len(frame_probs) < 2:
        return 0.0
    diffs = np.abs(np.diff(frame_probs))
    return float(np.median(diffs))


def _median_abs_dev(values):
    arr = np.array(values, dtype=float)
    med = np.median(arr)
    return float(np.median(np.abs(arr - med)))


def _select_best_preprocess_result(candidate_results):
    if not candidate_results:
        return None
    return max(
        candidate_results,
        key=lambda r: (
            len(r.get("selected_frames", [])),
            r.get("preprocess_meta", {}).get("valid_face_frames", 0),
        ),
    )


def _assess_input_quality(video_path, preprocess_meta):
    result = {
        "is_low_quality": False,
        "is_inconclusive": False,
        "blur_assessment": {"status": "ok"},
        "resolution_assessment": {"status": "ok"},
    }
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            result["is_inconclusive"] = True
            result["is_low_quality"] = True
            return result
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
    except Exception:
        result["is_inconclusive"] = True
        return result

    if w < INCONCLUSIVE_RES_THRESHOLD or h < INCONCLUSIVE_RES_THRESHOLD:
        result["resolution_assessment"]["status"] = "too_low"
        result["is_inconclusive"] = True
        result["is_low_quality"] = True

    return result


def _check_environmental_integrity(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    saturation = float(np.mean(hsv[:, :, 1]))
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    extreme_lighting = brightness < 30 or brightness > 225
    harsh_contrast = contrast > 80

    return {
        "is_unreliable": extreme_lighting or harsh_contrast,
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "saturation": round(saturation, 2),
        "blur_score": round(blur_score, 2),
        "extreme_lighting": extreme_lighting,
        "harsh_contrast": harsh_contrast,
    }


def _check_facial_pose_blazeface(blazeface_detector, frame):
    """Detect profile/side-view faces using BlazeFace (MediaPipe) keypoints.

    BlazeFace keypoints order: right_eye, left_eye, nose_tip, mouth, right_ear.
    Returns average pose_score across detected faces (1.0 = frontal, lower = side).
    """
    if blazeface_detector is None:
        return 1.0

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = blazeface_detector.process(frame_rgb)
    if result is None or not result.detections:
        return 1.0

    pose_scores = []
    for det in result.detections:
        kps = det.location_data.relative_keypoints
        if len(kps) < 3:
            continue
        right_eye = np.array([kps[0].x, kps[0].y])
        left_eye = np.array([kps[1].x, kps[1].y])
        nose = np.array([kps[2].x, kps[2].y])

        dist_l = np.linalg.norm(nose - left_eye)
        dist_r = np.linalg.norm(nose - right_eye)
        asymmetry = max(dist_l, dist_r) / (min(dist_l, dist_r) + 1e-5)
        pose_score = max(0.0, min(1.0, 3.0 - asymmetry))
        pose_scores.append(pose_score)

    return float(np.mean(pose_scores)) if pose_scores else 1.0


def _select_representative_frames(selected_frames):
    if not selected_frames:
        return [], 0

    brightnesses = []
    motions = []
    face_sizes = []
    for item in selected_frames:
        fp = item.get("frame_path")
        if fp and os.path.exists(fp):
            img = cv2.imread(fp)
            if img is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                brightnesses.append(float(np.mean(gray)))
                motions.append(item.get("motion_score", 0.0))
                face_sizes.append(item.get("face_area", 0.0))
            else:
                brightnesses.append(0)
                motions.append(0)
                face_sizes.append(0)
        else:
            brightnesses.append(0)
            motions.append(0)
            face_sizes.append(0)

    n = len(selected_frames)
    outlier_count = 0

    if n > 3:
        b_mad = _median_abs_dev(brightnesses) if brightnesses else 0
        m_mad = _median_abs_dev(motions) if motions else 0
        f_mad = _median_abs_dev(face_sizes) if face_sizes else 0
        b_med = np.median(brightnesses) if brightnesses else 0
        m_med = np.median(motions) if motions else 0
        f_med = np.median(face_sizes) if face_sizes else 0

        for i, item in enumerate(selected_frames):
            is_outlier = False
            if b_mad > 0 and abs(brightnesses[i] - b_med) > BRIGHTNESS_OUTLIER_TOLERANCE:
                is_outlier = True
            if m_mad > 0 and abs(motions[i] - m_med) > MOTION_OUTLIER_TOLERANCE:
                is_outlier = True
            if f_mad > 0 and f_med > 0 and abs(face_sizes[i] - f_med) / f_med > FACE_SIZE_OUTLIER_TOLERANCE:
                is_outlier = True
            item["_outlier"] = is_outlier
            if is_outlier:
                outlier_count += 1

    max_rep = min(MAX_REPRESENTATIVE_FRAMES, n)
    buckets = [[] for _ in range(REPRESENTATIVE_FRAME_BUCKETS)]
    for i, item in enumerate(selected_frames):
        bucket_idx = min(i * REPRESENTATIVE_FRAME_BUCKETS // n, REPRESENTATIVE_FRAME_BUCKETS - 1)
        buckets[bucket_idx].append((i, item))

    representatives = []
    for bucket in buckets:
        if not bucket:
            continue
        non_outliers = [(i, it) for i, it in bucket if not it.get("_outlier")]
        pool = non_outliers if non_outliers else bucket
        best = max(pool, key=lambda x: x[1].get("quality_score", 0.0))
        representatives.append(best[1])

    return representatives[:max_rep], outlier_count


def _save_all_representative_artifacts(job_dir, frame_paths, frame_tensor, model):
    """Generate Grad-CAM heatmaps for representative frames."""
    artifacts = []
    if frame_tensor is None or len(frame_paths) == 0:
        return artifacts

    try:
        from ..detection_pipeline.explainability import ExplainabilityModule

        target_layer = model.backbone if hasattr(model.backbone, "dino") else model.backbone[-1]
        explainer = ExplainabilityModule(model, target_layer)
    except Exception as e:
        print(f"[Inference] Grad-CAM explainability init failed: {e}")
        return artifacts

    artifacts_dir = os.path.join(job_dir, "artifacts")
    os.makedirs(artifacts_dir, exist_ok=True)

    device = frame_tensor.device
    transform_inv = transforms.Compose([
        transforms.Normalize([-0.485 / 0.229, -0.456 / 0.224, -0.406 / 0.225],
                             [1.0 / 0.229, 1.0 / 0.224, 1.0 / 0.225]),
    ])

    for i, fp in enumerate(frame_paths):
        if i >= frame_tensor.shape[0]:
            break
        try:
            single = frame_tensor[i].unsqueeze(0)
            original_bgr = cv2.imread(fp)
            if original_bgr is None:
                continue

            with torch.enable_grad():
                model.zero_grad()
                logits, _ = model.forward_frame_logits(single.to(device))
                logits[0, 0].backward(retain_graph=True)

            cam_frame = single.squeeze(0).cpu().clone()
            cam_frame = transform_inv(cam_frame)
            cam_frame = cam_frame.clamp(0, 1).permute(1, 2, 0).numpy()
            cam_frame_bgr = (cam_frame * 255).astype(np.uint8)
            cam_frame_bgr = cv2.cvtColor(cam_frame_bgr, cv2.COLOR_RGB2BGR)

            heatmap = explainer.generate_heatmap(
                single.squeeze(0), original_bgr, target_class=0
            )
            cam_path = os.path.join(artifacts_dir, f"gradcam_{i}.jpg")
            orig_path = os.path.join(artifacts_dir, f"original_{i}.jpg")
            cv2.imwrite(cam_path, heatmap)
            cv2.imwrite(orig_path, original_bgr)

            artifacts.append({
                "frame_idx": i + 1,
                "cam_path": cam_path,
                "original_path": orig_path,
            })
        except Exception as e:
            print(f"[Inference] Grad-CAM failed for frame {i}: {e}")
            continue

    return artifacts


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def _schedule_background_audio(*, video_path, audio_callback, all_detectors, device,
                               should_cancel, frame_paths, face_frame_paths, metadata):
    """Schedule the (slow) Spectra-AASIST3 audio detector as a background task.

    Returns the asyncio task (or None when audio is not requested / no callback
    or detector is unavailable). The formatted audio module dict is pushed
    through ``audio_callback`` when done so the WebSocket layer can stream it.
    The audio detector only needs ``video_path``; the frame/metadata args are
    accepted for interface compatibility and are not used by the audio model.
    """
    if audio_callback is None:
        return None
    audio_det = all_detectors.get("audio_spectra")
    if audio_det is None:
        print("[Inference] audio_spectra detector not registered; skipping background audio")
        return None
    if not audio_det.is_loaded:
        try:
            audio_det.load(device)
        except Exception as e:
            print(f"[Inference] Failed to load audio_spectra: {e}")
            return None

    async def _run_background_audio():
        try:
            audio_callback({"state": "running"})
            ar = await asyncio.to_thread(
                audio_det.predict, video_path, frame_paths, face_frame_paths, metadata, should_cancel
            )
            result = {
                "module_name": ar.module_name,
                "prediction": ar.prediction,
                "confidence": ar.confidence,
                "score": ar.score,
                "per_frame_scores": ar.per_frame_scores,
                "metadata": ar.metadata,
                "flags": ar.flags,
                "available": ar.available,
            }
        except Exception as e:
            print(f"[Inference] Background audio failed: {e}")
            result = {
                "module_name": "audio_spectra",
                "prediction": "Uncertain",
                "confidence": 0.0,
                "score": 0.5,
                "available": False,
                "metadata": {"reason": str(e)},
                "flags": ["audio_error"],
            }
        try:
            cancelled = bool(should_cancel())
        except Exception:
            cancelled = False
        if cancelled:
            audio_callback({"state": "error", "reason": "cancelled"})
        else:
            audio_callback({"state": "done", "module": result})

    return asyncio.create_task(_run_background_audio())


async def predict_video(video_path, requested_analyses: list[str] = None, should_cancel=lambda: False, job_dir=None,
                        audio_callback=None):
    device = settings.DEVICE
    start_time = time.time()

    if requested_analyses is None:
        requested_analyses = ["overall"]

    run_audio = "audio" in requested_analyses or "audio_deepfake" in requested_analyses or "overall" in requested_analyses
    run_visual = "visual" in requested_analyses or "visual_deepfake" in requested_analyses or "overall" in requested_analyses

    # Track temp preprocessing dirs for cleanup
    _temp_dirs = []

    # Load only requested detectors
    all_detectors = get_all_detectors()
    detectors_to_run = {}

    if run_visual:
        if "deepfake" in all_detectors:
            detectors_to_run["deepfake"] = all_detectors["deepfake"]
        if "ai_generated" in all_detectors:
            detectors_to_run["ai_generated"] = all_detectors["ai_generated"]

    # When audio_callback is provided, the (slow) audio detector is decoupled:
    # it runs as a background task and streams its result via the callback, so
    # the visual analysis can return immediately. Otherwise it is part of the
    # synchronous gather below (legacy/blocking behaviour).
    decoupled_audio = run_audio and audio_callback is not None
    if run_audio and not decoupled_audio:
        if "audio_spectra" in all_detectors:
            detectors_to_run["audio_spectra"] = all_detectors["audio_spectra"]

    for name, detector in detectors_to_run.items():
        if not detector.is_loaded:
            try:
                detector.load(device)
            except Exception as e:
                print(f"[Inference] Failed to load {name}: {e}")


    # --- Preprocessing (Only required if visual analysis is enabled) ---
    representatives = []
    selected_frames = []
    preprocess_meta = {}
    full_frame_paths = []
    frame_paths = []
    face_frame_paths = []
    input_quality = {}
    avg_pose_score = 1.0
    integrity_signals = []

    if run_visual:
        candidate_results = []
        for sample_size in FRAME_SAMPLE_SIZES:
            if should_cancel():
                raise RuntimeError("Analysis cancelled by user")
            try:
                out_dir = tempfile.mkdtemp(prefix=f"baseera_preprocess_{sample_size}_")
                _temp_dirs.append(out_dir)
                raw = extract_face_frames_for_inference(
                    video_path,
                    output_dir=out_dir,
                    sample_size=sample_size,
                )
                candidate_results.append({
                    "selected_frames": raw.get("selected_frames", []),
                    "preprocess_meta": {
                        "sampled_frames": raw.get("sampled_frames", 0),
                        "valid_face_frames": raw.get("valid_face_frames", 0),
                        "filtered_out": raw.get("filtered_out", {}),
                        "face_detection_failed": raw.get("face_detection_failed", False),
                        "low_resolution_input": raw.get("low_resolution_input", False),
                        "high_blur_input": raw.get("high_blur_input", False),
                        "avg_blur_score": raw.get("avg_blur_score", 0),
                        "forensics": raw.get("forensics", {}),
                        "output_dir": out_dir,
                    },
                })
            except Exception as e:
                print(f"[Inference] Preprocessing failed for sample_size={sample_size}: {e}")
                continue

        preprocess_result = _select_best_preprocess_result(candidate_results)
        if preprocess_result is None:
            _cleanup_temp_dirs(_temp_dirs)
            return _build_empty_result("Preprocessing failed: could not extract frames from video")

        selected_frames = preprocess_result.get("selected_frames", [])
        preprocess_meta = preprocess_result.get("preprocess_meta", {})

        if len(selected_frames) < MIN_VALID_FACE_FRAMES:
            print(
                f"[Inference] Insufficient face frames ({len(selected_frames)} < {MIN_VALID_FACE_FRAMES}). "
                "Falling back to AI-only full-frame analysis."
            )
            full_frames_dir = tempfile.mkdtemp(prefix="baseera_aionly_")
            _temp_dirs.append(full_frames_dir)
            return await _run_ai_only_fallback(
                video_path,
                job_dir=job_dir,
                preprocess_meta=preprocess_meta,
                full_frames_dir=full_frames_dir,
                reason=(
                    f"Insufficient face frames: found {len(selected_frames)}, "
                    f"need {MIN_VALID_FACE_FRAMES}"
                ),
                should_cancel=should_cancel,
                elapsed=time.time() - start_time,
                temp_dirs=_temp_dirs,
                requested_analyses=requested_analyses,
                audio_callback=audio_callback,
            )

        # Quality gate
        input_quality = _assess_input_quality(video_path, preprocess_meta)

        # Select representative frames
        representatives, outlier_count = _select_representative_frames(selected_frames)
        if not representatives:
            _cleanup_temp_dirs(_temp_dirs)
            return _build_empty_result("No representative frames could be selected")

        frame_paths = [item["frame_path"] for item in representatives]
        face_frame_paths = [item.get("face_path", item["frame_path"]) for item in representatives]
        full_frame_paths = [item.get("full_frame_path", item["frame_path"]) for item in representatives]



    # Save representative frames to job folder for inspection
    if job_dir:
        frames_out = os.path.join(job_dir, "frames")
        os.makedirs(frames_out, exist_ok=True)
        for i, fp in enumerate(frame_paths):
            dst = os.path.join(frames_out, f"frame_{i:03d}.jpg")
            shutil.copy2(fp, dst)
        for i, fp in enumerate(full_frame_paths):
            dst = os.path.join(frames_out, f"full_frame_{i:03d}.jpg")
            if os.path.exists(fp):
                shutil.copy2(fp, dst)
        print(f"[Inference] AI detector will receive {len(full_frame_paths)} full frames, deepfake receives {len(frame_paths)} face crops")

    # Environmental integrity + BlazeFace pose check
    integrity_signals = []
    pose_scores = []
    try:
        import mediapipe as mp
        bf_detector = mp.solutions.face_detection.FaceDetection(
            model_selection=0, min_detection_confidence=0.50
        )
    except Exception:
        bf_detector = None

    for path in frame_paths:
        img = cv2.imread(path)
        if img is None:
            continue
        integrity_signals.append(_check_environmental_integrity(img))
        pose_scores.append(_check_facial_pose_blazeface(bf_detector, img))

    avg_pose_score = float(np.mean(pose_scores)) if pose_scores else 1.0
    avg_integrity = np.mean([s["is_unreliable"] for s in integrity_signals]) if integrity_signals else 0.0

    # --- Run all registered detectors ---
    metadata = {
        "video_path": video_path,
        "preprocess_meta": preprocess_meta,
        "input_quality": input_quality,
    }

    # --- Decoupled background audio analysis (progressive streaming) ---
    # The audio detector can take tens of seconds on CPU, so when the caller
    # provides an audio_callback we kick it off in a background task and return
    # the visual result immediately. The formatted audio module dict is pushed
    # through the callback when done so the WebSocket layer can stream it.
    audio_task = _schedule_background_audio(
        video_path=video_path,
        audio_callback=audio_callback if decoupled_audio else None,
        all_detectors=all_detectors,
        device=device,
        should_cancel=should_cancel,
        frame_paths=frame_paths,
        face_frame_paths=face_frame_paths,
        metadata=metadata,
    )

    detector_tasks = []
    detector_names = []
    for name, detector in detectors_to_run.items():
        if detector.is_loaded:
            detector_frame_paths = full_frame_paths if name == "ai_generated" else frame_paths
            detector_tasks.append(
                asyncio.to_thread(
                    detector.predict, video_path, detector_frame_paths, face_frame_paths, metadata, should_cancel
                )
            )
            detector_names.append(name)


    try:
        results = await asyncio.gather(*detector_tasks, return_exceptions=True)
    except Exception as e:
        return _build_empty_result(f"Detector execution failed: {e}")

    module_results = {}
    for name, result in zip(detector_names, results):
        if isinstance(result, Exception) or result is None:
            print(f"[Inference] {name} failed or returned None: {result}")
            module_results[name] = {
                "module_name": name,
                "prediction": "UNCERTAIN",
                "confidence": 0.0,
                "score": 0.0,
                "available": False,
            }
        else:
            module_results[name] = {
                "module_name": result.module_name,
                "prediction": result.prediction,
                "confidence": result.confidence,
                "score": result.score,
                "per_frame_scores": result.per_frame_scores,
                "metadata": result.metadata,
                "flags": result.flags,
                "available": result.available,
            }


    # --- Aggregate overall score ---
    available_modules = [r for r in module_results.values() if r.get("available", False)]

    if not available_modules:
        return _build_empty_result("No detection modules produced results")

    # Use deepfake score as primary — AI score used as cross-check for false positive filtering
    df_result = module_results.get("deepfake", {})
    ai_result = module_results.get("ai_generated", {})

    df_score = df_result.get("score", 0.5)
    ai_score = ai_result.get("score", 0.0)
    primary_prediction = df_result.get("prediction", "Uncertain")
    primary_confidence = df_result.get("confidence", 0.0)

    # Frame-level evidence for cross-model guarding: if a majority of face frames
    # are clearly fake, don't let the AI cross-check erase the deepfake verdict.
    df_fake_frame_ratio = float(
        df_result.get("metadata", {}).get("fake_frame_ratio", 0.0)
    )

    # --- Cross-model validation ---
    # The deepfake detector alone has high false positive rate on real videos.
    # Data shows ALL false positives have ai_score > 0.79, ALL true negatives < 0.49.
    # Use the AI score as a cross-check to filter false positives, but only when
    # the deepfake evidence is not already strong at the frame level.
    if (
        primary_prediction == "Fake"
        and ai_score > 0.75
        and df_fake_frame_ratio < 0.5
    ):
        primary_prediction = "Uncertain"
        primary_confidence *= 0.5
        df_score = max(0.3, df_score - 0.15)
        print(f"[Inference] Cross-validation: demoting Fake->Uncertain (ai_score={ai_score:.3f})")

    overall_score = df_score

    # Temporal inconsistency penalty
    temporal_score = df_result.get("metadata", {}).get("temporal_inconsistency_score", 0.0)
    if temporal_score > 0.5 and overall_score > 0.4:
        overall_score = min(1.0, overall_score + temporal_score * 0.07)

    # --- Audio cross-modality integration ---
    # The audio module's score is bonafide_prob (0=fake, 1=real).
    # Convert to spoof_prob and blend with the visual score so that a
    # strong audio manipulation signal can raise the overall threat even
    # when the visual detector is uncertain, and vice versa.
    audio_result = module_results.get("audio_spectra", {})
    audio_confident = False
    if audio_result.get("available", False):
        # The module's raw `score` is a bonafide *logit*; convert to a
        # probability before blending (spoof = 1 - bonafide_prob). Using the
        # raw logit directly would produce out-of-range values (e.g. 1 - 6.39).
        audio_metadata = audio_result.get("metadata", {}) or {}
        audio_bonafide = float(audio_metadata.get("bonafide_score", 0.5))
        if not audio_metadata.get("bonafide_score"):
            logit = float(audio_result.get("score", 0.0))
            audio_bonafide = 1.0 / (1.0 + math.exp(-logit))
        audio_spoof = 1.0 - audio_bonafide
        audio_conf = float(audio_result.get("confidence", 0.0))
        audio_short_warning = "short_audio_warning" in (audio_result.get("flags") or [])

        # Only use audio signal when the model is confident AND clip is
        # not too short (short clips have padding artifacts).
        if audio_conf >= 0.55 and not audio_short_warning:
            audio_confident = True
            # Weighted blend: 80% visual, 20% audio
            overall_score = min(1.0, overall_score * 0.80 + audio_spoof * 0.20)
            print(
                f"[Inference] Audio integration: visual={df_score:.3f}, "
                f"audio_spoof={audio_spoof:.3f} → overall={overall_score:.3f}"
            )

    # Grad-CAM artifacts
    artifacts = []
    df_module = None
    for det in get_all_detectors().values():
        if det.name == "deepfake" and det.is_loaded:
            df_module = det._model
            break

    if df_module is not None and frame_paths:
        gradcam_dir = job_dir if job_dir else tempfile.mkdtemp(prefix="baseera_gradcam_")
        try:
            from torchvision import transforms as _tf
            transform = _tf.Compose([
                _tf.ToPILImage(),
                _tf.Resize((IMG_SIZE, IMG_SIZE)),
                _tf.ToTensor(),
                _tf.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ])
            tensors = []
            valid_paths = []
            for fp in face_frame_paths:
                img = cv2.imread(fp)
                if img is not None:
                    tensors.append(transform(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
                    valid_paths.append(fp)
            if tensors:
                frame_tensor = torch.stack(tensors).to(device)
                artifacts = _save_all_representative_artifacts(gradcam_dir, valid_paths, frame_tensor, df_module)
        except Exception as e:
            print(f"[Inference] Grad-CAM failed: {e}")

    # Build visual analysis dict (for frontend compatibility)
    visual_analysis = {
        "prediction": primary_prediction,
        "confidence": primary_confidence,
        "confidence_level": _confidence_bucket(primary_confidence),
        "visual_deepfake_score": round(overall_score, 4),
        "total_frames_analyzed": len(frame_paths),
        "representative_frames_used": len(representatives),
        "candidate_face_frames": len(selected_frames),
        "temporal_inconsistency_score": round(temporal_score, 4),
        "fake_frame_ratio": df_result.get("metadata", {}).get("fake_frame_ratio", 0.0),
        "flags": df_result.get("flags", []),
        "input_quality": input_quality,
        "no_visual_evidence": len(representatives) < 3,
        "suspicious_frame_path": artifacts[0]["cam_path"] if artifacts else None,
        "original_frame_path": artifacts[0]["original_path"] if artifacts else None,
        "representative_artifacts": artifacts,
        "pose_score": round(avg_pose_score, 4),
        "integrity_signals": integrity_signals,
    }

    # Build AI generation dict
    ai_generation = {
        "prediction": ai_result.get("prediction", "Unknown"),
        "ai_score": ai_result.get("score", 0.0),
        "ai_threshold": ai_result.get("metadata", {}).get("ai_threshold", 0.65),
        "confidence": ai_result.get("confidence", 0.0),
        "ai_frame_ratio": ai_result.get("metadata", {}).get("ai_frame_ratio", 0.0),
    }

    elapsed = time.time() - start_time

    # Clean up temp preprocessing dirs
    for td in _temp_dirs:
        try:
            shutil.rmtree(td, ignore_errors=True)
        except Exception:
            pass

    return {
        "overall_threat": "High" if overall_score >= 0.7 else ("Medium" if overall_score >= 0.4 else "Low"),
        "deepfake_manipulation": visual_analysis,
        "ai_generation": ai_generation,
        "modules": module_results,
        "requested_analyses": requested_analyses,
        "elapsed_seconds": round(elapsed, 2),
    }


async def _run_ai_only_fallback(
    video_path,
    job_dir,
    preprocess_meta,
    full_frames_dir,
    reason,
    should_cancel,
    elapsed,
    temp_dirs,
    requested_analyses,
    audio_callback,
):
    """Fallback when too few faces are detected: run AI full-frame detection only."""
    # Audio is independent of the face count, so still run it in the background
    # when the caller provided a callback (progressive streaming).
    _schedule_background_audio(
        video_path=video_path,
        audio_callback=audio_callback,
        all_detectors=_DETECTORS,
        device=settings.DEVICE,
        should_cancel=should_cancel,
        frame_paths=[],
        face_frame_paths=[],
        metadata={},
    )
    try:
        # Run the AI detector through the registry so weights are reused/cached
        ai_det = _DETECTORS.get("ai_generated")
        if ai_det is None or not ai_det.is_loaded:
            ai_det.load(settings.DEVICE)

        # Extract full scene frames (face-independent, content-aware sampling)
        full_frame_paths = extract_full_frames(video_path, full_frames_dir, n_frames=15)
        if not full_frame_paths:
            print("[Inference] AI-only fallback: could not extract full frames")
            return _build_empty_result(reason)

        # Copy full frames to job folder for inspection
        if job_dir:
            frames_out = os.path.join(job_dir, "frames")
            os.makedirs(frames_out, exist_ok=True)
            for i, fp in enumerate(full_frame_paths):
                if os.path.exists(fp):
                    dst = os.path.join(frames_out, f"full_frame_{i:03d}.jpg")
                    try:
                        shutil.copy2(fp, dst)
                    except Exception:
                        pass

        metadata = {
            "video_path": video_path,
            "preprocess_meta": preprocess_meta,
            "input_quality": {"is_inconclusive": False, "is_low_quality": False},
            "face_gate": "bypassed_no_faces",
            "fallback_reason": reason,
        }

        # Run ONLY the AI detector on full frames (deepfake needs face crops)
        result = await asyncio.to_thread(
            ai_det.predict,
            video_path,
            full_frame_paths,
            full_frame_paths,
            metadata,
            should_cancel,
        )
    except Exception as e:
        print(f"[Inference] AI-only fallback failed: {e}")
        return _build_empty_result(f"AI-only fallback failed: {e}")

    ai_result = {
        "module_name": result.module_name,
        "prediction": result.prediction,
        "confidence": result.confidence,
        "score": result.score,
        "per_frame_scores": result.per_frame_scores,
        "metadata": result.metadata,
        "flags": result.flags,
        "available": result.available,
    }

    ai_prediction = result.prediction if result.available else "Unknown"
    ai_score = float(result.score if result.available else 0.0)
    ai_threshold = float(result.metadata.get("ai_threshold", 0.65)) if result.metadata else 0.65
    ai_confidence = float(result.confidence if result.available else 0.0)

    # In the AI-only path the AI result is the primary signal
    if ai_prediction == "AI-Generated":
        primary_prediction = "AI-Generated"
        overall_score = ai_score
    elif ai_prediction == "Human":
        primary_prediction = "Real"
        overall_score = min(ai_score, 0.3)
    else:
        primary_prediction = "Uncertain"
        overall_score = 0.3

    ai_generation = {
        "prediction": ai_prediction,
        "ai_score": round(ai_score, 4),
        "ai_threshold": ai_threshold,
        "confidence": round(ai_confidence, 4),
        "ai_frame_ratio": round(float(result.metadata.get("ai_frame_ratio", 0.0)), 4)
        if result.metadata else 0.0,
        "face_gate": "bypassed_no_faces",
        "fallback_reason": reason,
    }

    visual_analysis = {
        "prediction": primary_prediction,
        "confidence": round(ai_confidence, 4),
        "confidence_level": _confidence_bucket(ai_confidence),
        "visual_deepfake_score": round(overall_score, 4),
        "total_frames_analyzed": 0,
        "representative_frames_used": 0,
        "candidate_face_frames": 0,
        "temporal_inconsistency_score": 0.0,
        "fake_frame_ratio": 0.0,
        "flags": ["no_faces_detected"],
        "input_quality": {"is_inconclusive": False, "is_low_quality": False},
        "no_visual_evidence": True,
        "user_readable_reason": reason,
        "suspicious_frame_path": None,
        "original_frame_path": None,
        "representative_artifacts": [],
        "pose_score": 1.0,
        "integrity_signals": [],
        "face_gate": "bypassed_no_faces",
        "ai_only_fallback": True,
    }

    module_results = {
        "deepfake": {
            "module_name": "deepfake",
            "prediction": "UNCERTAIN",
            "confidence": 0.0,
            "score": 0.0,
            "available": False,
            "metadata": {"reason": reason},
        },
        "ai_generated": ai_result,
    }

    # Clean up temp dirs
    for td in temp_dirs:
        try:
            shutil.rmtree(td, ignore_errors=True)
        except Exception:
            pass

    return {
        "overall_threat": "High" if overall_score >= 0.7 else ("Medium" if overall_score >= 0.4 else "Low"),
        "deepfake_manipulation": visual_analysis,
        "ai_generation": ai_generation,
        "modules": module_results,
        "requested_analyses": requested_analyses,
        "elapsed_seconds": round(elapsed, 2),
    }


def _build_empty_result(reason="No analysis possible"):
    return {
        "overall_threat": "Low",
        "deepfake_manipulation": {
            "prediction": "Uncertain",
            "confidence": 0.0,
            "confidence_level": "Low",
            "visual_deepfake_score": 0.0,
            "total_frames_analyzed": 0,
            "representative_frames_used": 0,
            "candidate_face_frames": 0,
            "temporal_inconsistency_score": 0.0,
            "fake_frame_ratio": 0.0,
            "flags": [],
            "input_quality": {},
            "no_visual_evidence": True,
            "suspicious_frame_path": None,
            "original_frame_path": None,
            "representative_artifacts": [],
            "pose_score": 1.0,
            "integrity_signals": [],
            "low_confidence_reason": reason,
        },
        "ai_generation": {
            "prediction": "Unknown",
            "ai_score": 0.0,
            "ai_threshold": 0.65,
            "confidence": 0.0,
            "ai_frame_ratio": 0.0,
        },
        "modules": {},
        "elapsed_seconds": 0.0,
    }
