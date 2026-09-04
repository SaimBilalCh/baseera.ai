# Model Training Methodology

## 1. Overview
Baseera AI employs transfer learning with pretrained backbone models, trained in stages with carefully controlled protocols. This document describes the training of each detector.

## 2. Deepfake Detector Training (DINOv2 ViT-S/14 — Deployed)

> **Architecture note**: The deployed deepfake detector uses a DINOv2 ViT-S/14 backbone (verified from `best_model.pth` config: `backbone: 'dinov2_vits14'`, ~22M params, 84.2 MB). The earlier EfficientNet-B0 baseline described in previous project records was superseded as the deployment. Its training procedure is retained in Section 3 below for historical completeness.

### 2.1 Transfer Learning Approach
- **Pretrained backbone**: Vendored DINOv2 ViT-S/14 (implemented in `dinov2_vit.py`)
  - Embedding dimension: 384
  - Depth: 12 transformer blocks
  - Attention heads: 6
  - Patch size: 14
  - Image size: 224
- **Classifier head**: `AdaptiveAvgPool2d(1)` → `Linear(384, 2)`
- **Checkpoint config**: `backbone: 'dinov2_vits14'`, `positive_label: 0` (DEEPFAKE), `label_smoothing: 0.1`

### 2.2 Two-Stage Training
**Stage 1 (head-only):**
- Backbone completely frozen
- Only the new classifier head trains
- Purpose: Learn task-specific decision boundary from pretrained DINOv2 features

**Stage 2 (partial fine-tuning):**
- Unfreeze the last 4 transformer blocks
- Backbone learning rate: 1e-4
- Purpose: Adapt high-level transformer features to deepfake-specific artifacts

### 2.3 Optimizer and Schedule
| Setting | Value |
|---------|-------|
| Optimizer | AdamW |
| Weight decay | 1e-4 |
| Scheduler | Cosine annealing (with warmup) |
| Batch size | 16 |
| Seed | 42 (torch/numpy/python) |

### 2.4 Loss Function
- `CrossEntropyLoss` with **label smoothing (0.1)**
- Deliberate anti-bias choice: does not push model toward DEEPFAKE class
- Protects specificity (reduces false positives on real videos)

### 2.5 Class Balancing
- `WeightedRandomSampler` for training data loading
- Handles imbalanced train split
- Weights derived from class frequencies

### 2.6 Data Augmentation
| Augmentation | Value | Purpose |
|-------------|-------|---------|
| Horizontal flip | 0.5 | Flip invariance |
| Colour jitter | 0.2 | Lighting/colour robustness |
| Rotation ±5° | — | Head tilt robustness |

### 2.7 Training Environment
- Device: CPU only (no GPU available during training)
- Framework: PyTorch

### 2.8 Evaluation Summary
- Best validation F1: 86.08% (accuracy 86.16%)
- Test F1: 83.75%, accuracy 83.75%

## 3. Superseded Deepfake Detector Training (EfficientNet-B0, Historical)

The original deepfake detector used an EfficientNet-B0 backbone. This model was superseded by the DINOv2 ViT-S/14 deployment; its procedure is retained for completeness.

### 3.1 Transfer Learning Approach
- **Pretrained backbone**: `torchvision.models.efficientnet_b0` with ImageNet weights
- **Classifier replacement**: Original classifier replaced with `Dropout(0.2)` → `Linear(1280, 2)`

### 3.2 Two-Stage Training
**Stage 1 (Epochs 0-4): Head-Only Training**
- Backbone completely frozen
- Only the new classifier head trains
- Learning rate: 1e-3

**Stage 2 (Epochs 5-19): Fine-Grained Fine-Tuning**
- Unfreeze last 2 backbone stages (features.6, features.7)
- Backbone learning rate: 1e-4
- Head learning rate: 1e-3 (reduced to 5e-5 in some variants)

### 3.3 Optimizer and Schedule
| Setting | Value |
|---------|-------|
| Optimizer | AdamW |
| Weight decay | 1e-4 |
| Scheduler | Cosine annealing |
| Epochs | 20 |
| Batch size | 16 |
| Seed | 42 (torch/numpy/python) |

### 3.4 Loss Function
- `CrossEntropyLoss` with **neutral 1:1 class weights**
- Deliberate anti-bias choice

### 3.5 Data Augmentation
| Augmentation | Probability | Purpose |
|-------------|-------------|---------|
| Horizontal flip | 0.5 | Flip invariance |
| Rotation ±5° | — | Head tilt robustness |
| Brightness/contrast jitter ±0.15 | — | Lighting variation |

**NOT implemented** (discussed but never shipped):
- Gaussian blur augmentation
- JPEG re-compression simulation
- Random resize/scale

### 3.6 Early Stopping and Checkpointing
- Patience: 5 epochs
- Minimum epochs: 5
- Monitor: Validation F1 (video-level)
- Best checkpoint saved as `best_model.pth` (later relocated to backups as `.bak` when the DINOv2 model became the deployed checkpoint)

## 4. AI Detector Training (DINOv2 ViT-B/14 + Logistic Regression)

### 4.1 Feature Extraction
- **Backbone**: `facebook/dinov2-base` (frozen, HuggingFace)
- **Method**: Extract CLS token embeddings [B, 768] per frame
- **Aggregation**: Average up to 10 frames per video → per-video feature vector [768]
- **Output**: `{split}_features.npz` with features, labels, video_names

### 4.2 Classifier Training
- **Model**: `sklearn.linear_model.LogisticRegression`
- **Parameters**: C=0.5, max_iter=3000, class_weight="balanced"
- **Preprocessing**: StandardScaler (fit on training data)
- **Validation**: 5-fold stratified cross-validation on training set
- **Final fit**: Full training set after CV

### 4.3 Why This Approach
- Frozen DINOv2 features are highly discriminative without fine-tuning
- Logistic regression avoids overfitting on small dataset (420 training videos)
- Simple, reproducible, fast to train
- No GPU required for training

## 5. Training Environment
- **Device**: CPU only (no GPU available during training)
- **Workers**: 2 data loading workers
- **Threads**: OMP_NUM_THREADS=4
- **Framework**: PyTorch

## 6. Reproducibility
- Seed 42 set for: torch, numpy, python random, CUDA (if available)
- Config snapshot saved in every checkpoint
- Fixed splits (seed 42, stratified)
- One-shot test evaluation protocol

## 7. Anti-Overfitting Measures
- Early stopping (patience 5)
- Cosine LR schedule
- Weight decay (1e-4)
- Label smoothing / Dropout (in the superseded EfficientNet head)
- Data augmentation
- Validation monitoring
- Best-val checkpoint restoration
- Video-level splits (never frame-level splitting)

## 8. Validation Strategy
- Model selection: Video-level best F1 on validation set
- Threshold optimization: Swept on validation only
- Adoption bar: Specificity ≥ 0.75 floor for threshold selection
- Test set evaluated exactly once after all decisions locked
