# Deepfake Visual Content Detection

## 1. Purpose

The Deepfake Visual Content Detection module identifies face-swap and facial reenactment manipulation in video content. It classifies videos as REAL or DEEPFAKE by analysing artefacts within extracted face crops, targeting manipulation patterns that manifest at facial boundaries, blending zones, and skin texture transitions.

This module is the primary detection component of the Baseera AI system and produces the core visual verdict against which all other module results are integrated.

## 2. Why Deepfake Detection is Separate from AI-Generated Detection

Deepfake manipulation operates on specific facial regions rather than entire image frames. Face-swap algorithms replace a target face with a source face, while facial reenactment modifies facial expressions and movements. In both cases, the manipulation artefacts are concentrated in and around the face — at blending boundaries where the swapped face meets the original skin, in texture inconsistencies between the manipulated face and surrounding anatomy, and in temporal coherence failures across consecutive frames.

These characteristics require a fundamentally different analysis approach than full-frame AI-generated content detection (see `01_AI_Generated_Visual_Detection.md`). Deepfake detection requires face detection and cropping as preprocessing, followed by classification of the extracted facial region. The model must learn to identify subtle localised artefacts rather than global scene-level patterns.

| Characteristic | Deepfake Detection | AI-Generated Detection |
|---|---|---|
| Manipulation type | Face swap / reenactment | Full-frame synthesis |
| Required input | Face crop | Full frame |
| Artefact location | Face boundary, blending zone, skin | Global (any region) |
| Face detection | Required | Not required |
| Model | DINOv2 ViT-S/14 | DINOv2 ViT-B/14 + Logistic Regression |

## 3. Deployed Model: DINOv2 ViT-S/14

### Architecture

The deployed deepfake detector uses a DINOv2 ViT-S/14 backbone (vendored, offline implementation in `dinov2_vit.py`) with a linear classification head:

- **Backbone**: Vendored DINOv2 ViT-S/14 (`_DINOv2Backbone` wrapping the offline encoder)
  - Embedding dimension: 384
  - Depth: 12 transformer blocks
  - Attention heads: 6
  - Patch size: 14
  - Image size: 224 (padding-aware processing)
- **Feature extraction**: The backbone returns a `[B, 384, 16, 16]` patch-token feature map (grid = 16 at 224 × 224). The classifier path, video aggregation, and Grad-CAM all operate on this unchanged contract.
- **Classifier head**: `AdaptiveAvgPool2d(1)` → `Linear(384, 2)`
- **Weight file**: `backend/outputs/deepfake_detector/checkpoints/best_model.pth` (84.2 MB)
- **Parameters**: ~22.06 million
- **Class mapping**: 0 = DEEPFAKE (positive class), 1 = REAL
- **Input**: Face-cropped 224 × 224 images with ImageNet normalisation

The checkpoint records the following configuration (verified from `best_model.pth`):

- `backbone`: `dinov2_vits14`
- `positive_label`: 0 (DEEPFAKE)
- `class_mapping`: {0: "DEEPFAKE", 1: "REAL"}
- `label_smoothing`: 0.1

### Runtime Loading (deployed)

The `DeepfakeDetector` (in `detection_pipeline/model.py`) supports both `efficientnet_b0` and `dinov2_vits14` backbones. The deployed checkpoint's config specifies `dinov2_vits14`, which is what the `DeepfakeEfficientNetDetector.load()` method (in `deepfake_detector/detector.py`) reads at runtime to instantiate the correct DINOv2 backbone.

### Why DINOv2 ViT-S/14 Was Selected as Deployed Model

The DINOv2 ViT-S/14 architecture was chosen as the deployed deepfake detector because:

1. **Superior validation performance**: Achieved best validation F1 of 86.08% (accuracy 86.16%), the highest of all deepfake candidates.
2. **Self-supervised pretrained features**: DINOv2 features capture semantically rich visual patterns distinct from supervised ImageNet CNN features.
3. **Better balanced profile**: The DINOv2 model delivered the strongest internal test performance (83.75% F1) of the deepfake candidates, supporting its adoption as the deployed model.

The detailed experimental history, including the earlier EfficientNet-B0 baseline that DINOv2 ViT-S/14 replaced, is documented in `12_Model_Experiments_and_Evolution.md`.

## 4. Superseded Baseline: EfficientNet-B0

### Architecture (Historical)

The original deepfake detector used an EfficientNet-B0 backbone:

- **Backbone**: `torchvision.models.efficientnet_b0` (ImageNet pretrained)
- **Feature dimension**: 1280
- **Classifier head**: `AdaptiveAvgPool2d(1)` → `Linear(1280, 2)`
- **Parameters**: ~4.0 million

EfficientNet-B0 was the original v1/v2 baseline. After the DINOv2 ViT-S/14 retrain demonstrated a superior validation profile, the EfficientNet-B0 baseline was superseded as the deployed model. Its checkpoints are preserved as `.bak` / `.bak2` / `.bak3` backup files (15.6 MB each) for reproducibility and rollback.

**Status**: ✅ Superseded — the EfficientNet-B0 baseline was the original deployed model but has been replaced by DINOv2 ViT-S/14 as the active deployment.

## 5. Dataset

### Deepfake-Detector Dataset

The dataset comprises 1,106 videos with the following composition:

**DEEPFAKE class (531 videos):**

| Source | Count |
|---|---|
| Social_Media_Deepfake | 150 |
| Celeb-DF_Fake | 100 |
| FaceForensics++_Fake | 100 |
| Deepfake (generic) | 75 |
| UADFV | 48 |
| DeepfakeTIMIT | 44 |
| General-deepfake | 14 |

**REAL class (575 videos):**

| Source | Count |
|---|---|
| Social_Media_Real | 300 |
| Celeb-DF_Real | 100 |
| FaceForensics++_Real | 100 |
| Real (generic) | 75 |

### Split

| Split | Count | Notes |
|---|---|---|
| Training | 774 | Stratified by label + source |
| Validation | 221 | Stratified by label + source |
| Test | 111 | Stratified by label + source |

Random seed: 42 (reproducible split).

### Leakage Prevention

- **Master split**: 298 shared social-media real videos are designated across detector training sets to prevent cross-detector data leakage
- **External held-out set**: 50 unseen videos (never included in any training, validation, or test split)

## 6. Preprocessing

The preprocessing pipeline converts raw video into face-cropped, normalised tensors suitable for model input. Full details are documented in `08_Preprocessing_Pipeline.md`. Key steps include:

1. **Adaptive frame sampling**: 12–30 frames per video, selected to balance temporal coverage with computational efficiency
2. **Face detection**: BlazeFace (MediaPipe) as primary detector, MTCNN as fallback
3. **Face margin**: 30% margin ratio applied around detected face bounding boxes to retain jawline, cheeks, ears, hairline, and neck regions
4. **Face tracking**: Hungarian algorithm IOU matching across frames (up to 3 tracks, minimum 3 frames per track)
5. **Quality scoring**: Composite score based on detection confidence, face area, positional centrality, and sharpness (Laplacian variance)
6. **Resizing**: 224 × 224 pixels
7. **Normalisation**: ImageNet normalisation (mean = [0.485, 0.456, 0.406], std = [0.229, 0.224, 0.225])

## 7. Training Procedure

### Two-Stage Transfer Learning

The deployed DINOv2 ViT-S/14 model was trained via a two-stage transfer-learning protocol:

**Stage 1 (head-only):** Backbone frozen; only the classification head (AdaptiveAvgPool2d + Linear) is trained.

**Stage 2 (partial fine-tuning):** The last 4 transformer blocks are unfrozen and fine-tuned together with the head.

### Optimisation and Regularisation

| Parameter | Value |
|---|---|
| Optimiser | AdamW |
| Weight decay | 1 × 10⁻⁴ |
| Scheduler | Cosine annealing (with warmup) |
| Loss function | CrossEntropyLoss with label smoothing (0.1) |
| Class weights | Neutral (anti-bias choice) |
| Class balancing | WeightedRandomSampler |

### Augmentation

- Horizontal flip (probability = 0.5)
- Colour jitter (brightness/contrast/saturation/hue, factor 0.2)
- Rotation ±5°

## 8. Evaluation — Deployed DINOv2 ViT-S/14

### Authoritative Metrics (`eval_report_dinov2.json`)

The deployed DINOv2 ViT-S/14 deepfake model was evaluated and the report recorded the following metrics:

| Metric | Test Value |
|---|---|
| Accuracy | 83.75% |
| Precision | 81.71% |
| Recall (DEEPFAKE) | 85.90% |
| F1 Score | 83.75% |
| True Positives | 67 |
| True Negatives | 67 |
| False Positives | 15 |
| False Negatives | 11 |
| n (evaluated samples) | 160 |

| Metric | Validation Value |
|---|---|
| Best validation F1 | 86.08% |
| Best validation accuracy | 86.16% |

### Threshold and Decision Logic (Runtime)

The runtime `detector.py` applies the following per-frame and video-level logic to the DINOv2 model's predictions:

- Per-frame probability `P(deepfake) = softmax(logits)[0]` (class 0 = DEEPFAKE)
- Test-time augmentation: each frame's prediction is averaged with its horizontally-flipped counterpart
- **Weighted-evidence video aggregation**:
  ```
  score = 0.25 × frame_mean + 0.35 × top_30%_mean + 0.40 × strongest_frame
  ```

| Condition | Verdict |
|---|---|
| score ≥ 0.60 OR (fake_ratio ≥ 0.5 AND score ≥ 0.50) | Fake |
| avg_score ≤ 0.30 AND fake_ratio < 0.35 | Real |
| Otherwise | Uncertain |

### Diagnostic Flags

The pipeline emits diagnostic flags for quality control:
- `high_temporal_variance_noise`: High variance in frame-level predictions suggesting noisy input
- `low_frame_count`: Insufficient frames extracted for reliable aggregation
- `suspicious_borderline`: Prediction falls in an ambiguous region near decision thresholds

## 9. Experimentation History (Brief)

The deepfake detector followed a long experimentation path, starting from an EfficientNet-B0 baseline and eventually adopting DINOv2 ViT-S/14. Fifteen or more controlled experiments were conducted in an attempt to improve upon the EfficientNet-B0 baseline, most of which were reverted. The DINOv2 ViT-S/14 retrain produced the superior validation profile that led to its adoption. A complete account is provided in `12_Model_Experiments_and_Evolution.md`.

## 10. Known Limitations

1. **External generalisation**: The original EfficientNet-B0 baseline achieved only 48% fake recall on unseen external videos, indicating significant domain shift between training data and real-world deployment conditions. Improving this was a key motivation for the DINOv2 transition.

2. **Source bias**: Poor separation on Celeb-DF — Celeb-DF_Real achieves only 80% specificity in the earlier baseline evaluation, and the model showed elevated P(deepfake) scores on this source even for real videos.

3. **Contextual shortcuts**: Grad-CAM diagnostic analysis (documented in `06_Explainability.md`) confirmed the EfficientNet-B0 model partly relies on face-boundary and background context rather than purely facial manipulation artefacts.

4. **Unclassifiable videos**: Some test and external videos could not be classified due to insufficient face evidence in the extracted face crops.

5. **CPU-only inference**: All inference runs on CPU without GPU acceleration, limiting throughput for batch processing.

6. **Duration constraint**: Maximum analyzable video duration is 60 seconds.

7. **84.2 MB model weight**: The deployed DINOv2 ViT-S/14 checkpoint is larger than the superseded EfficientNet-B0 baseline (15.6 MB), requiring more memory at startup.

## 11. Checkpoint Evolution

| Checkpoint | Architecture | Size | Status |
|---|---|---|---|
| best_model.pth (current) | DINOv2 ViT-S/14 | 84.2 MB | ✅ DEPLOYED |
| best_model.bak | EfficientNet-B0 | 15.6 MB | Backup (superseded baseline) |
| best_model.bak2 | EfficientNet-B0 | 15.6 MB | Backup (superseded baseline) |
| best_model.bak3 | EfficientNet-B0 | 15.6 MB | Backup (superseded baseline) |

The deployed checkpoint (`best_model.pth`, DINOv2 ViT-S/14) was selected based on its superior validation performance (best val F1 86.08%). Backup checkpoints preserve earlier EfficientNet-B0 training runs for reproducibility and rollback purposes.

---

*See also: `01_AI_Generated_Visual_Detection.md` for full-frame AI content detection, `08_Preprocessing_Pipeline.md` for detailed preprocessing methodology, `06_Explainability.md` for Grad-CAM analysis, and `12_Model_Experiments_and_Evolution.md` for the complete experimental history.*
