# Model Experiments and Evolution

## 1. Overview
This document provides a chronological record of model experimentation in Baseera AI, including every experiment's configuration, results, problems, and decision.

## 2. Chronological Experiment Record — Deepfake Detector

### 2.1 Original Baseline: EfficientNet-B0 (Superseded)

> **Note on architecture correction**: Earlier project records described EfficientNet-B0 as the deployed deepfake model. Verification of the actual deployed checkpoint (`best_model.pth`) confirmed the architecture is **DINOv2 ViT-S/14** (`backbone: 'dinov2_vits14'`, ~22M params, 84.2 MB). The EfficientNet-B0 models described below formed the earlier v1/v2 baselines that were subsequently superseded by the DINOv2 ViT-S/14 deployment. Their checkpoints are preserved as `.bak` / `.bak2` / `.bak3` backups.

- **Architecture**: EfficientNet-B0 (ImageNet pretrained) + Dropout(0.2) + Linear(1280, 2)
- **Dataset**: 850 videos (6 sources)
- **Training**: Two-stage, AdamW, cosine LR, 20 epochs, seed 42
- **Threshold**: 0.45 (optimized on validation with specificity floor 0.75)
- **Test Results**: Acc 87.01%, F1 85.29%, CM [[38,5],[5,29]], 8 unclassifiable
- **External**: Acc 61.22%, F1 55.81%, fake recall 48%, specificity 75%
- **Status**: ✅ SUPERSEDED — replaced by DINOv2 ViT-S/14 as the deployed deepfake detector

### 2.2 Hard-Negative/Positive Mining (Experiment 1)
- **What**: Weighted sampler boosting misclassified videos (4× hard-neg, 2× hard-pos)
- **Result**: Val F1 dropped ~72%, test FPs doubled (5→10)
- **Status**: ❌ REVERTED

### 2.3 Gentle Fine-Tuning Variant A (Last-2-Stage)
- **What**: Head lr=1e-4, backbone lr=1e-5, 5 epochs, frozen backbone except last 2 stages
- **Result**: Val F1 0.7600 (promoted), but test Acc 84.42%, F1 81.82% (regression)
- **Status**: ❌ REVERTED

### 2.4 Gentle Fine-Tuning Variant B (Head-Only)
- **What**: Head lr=5e-5, 8 epochs, all backbone frozen
- **Result**: Val F1 0.7600 (promoted), test Acc 85.71%, F1 83.08% (regression)
- **Status**: ❌ REVERTED

### 2.5 Sharpness-Floor Retrain
- **What**: Filter low-sharpness crops (threshold 15.0) during training
- **Result**: Test F1 dropped to 81.69%, FPs increased (5→8)
- **Status**: ❌ REVERTED

### 2.6 Difficulty-Rebalance Retrain
- **What**: Reweight training by difficulty × class distribution
- **Result**: Test F1 dropped to 71.43%, FPs doubled (5→11), FNs doubled (5→9)
- **Status**: ❌ REVERTED

### 2.7 Category-Driven Hard Mining
- **What**: Upweight train/val videos in error-proportional visual categories
- **Result**: Val F1 0.7564 (promoted), test F1 81.08% (regression)
- **Status**: ❌ REVERTED

### 2.8 Crop-Margin Sweep
- **What**: Fresh ImageNet retrains at margins 0.1 and 0.2 vs locked 0.3
- **Results**:
  - Margin 0.1: Test F1 75.00% (−10.29pp)
  - Margin 0.2: Test F1 78.26% (−7.03pp)
- **Status**: ❌ REVERTED — Baseline 0.3 margin preserved

### 2.9 Targeted Dataset Expansion
- **What**: +150 user-collected videos (75 real + 75 deepfake), fresh ImageNet retrain on 1000 videos
- **Result**: External fake recall improved (48%→80%) but internal specificity collapsed (86.79%→67.92%)
- **Status**: ❌ REVERTED

### 2.10 Robust Experiment (Artifact-Balanced Fine-Tune)
- **What**: Combined REAL confusers, DEEPFAKE diversity, artifact-balanced augmentation
- **Result**: Rejected, baseline preserved
- **Status**: ❌ REVERTED

### 2.11 Test-Time Augmentation (Experiment B)
- **What**: Identity + flip + zoom view averaging
- **Result**: Test F1 dropped to 72.00%, ext F1 dropped to 42.11%
- **Status**: ❌ REVERTED

### 2.12 Compression/Scale-Augmented Fine-Tune (Experiment A)
- **What**: JPEG re-compression + downscale/upscale augmentation (heavy and mild doses)
- **Result**: Both doses collapsed specificity (−11.32pp / −9.43pp)
- **Status**: ❌ REVERTED

### 2.13 Deepfake-Pretrained ViT-B/16 Init (Experiment C)
- **What**: Initialize from public deepfake-pretrained ViT (DeepFakeDetector/vit-base-final)
- **Result**: Test F1 dropped 15.32pp, specificity collapsed −20.75pp
- **Status**: ❌ REVERTED

### 2.14 Regularized Fine-Tune (Mixup + Label Smoothing + EMA) (Experiment E1)
- **What**: Probability-shaping regularizers within gentle budget
- **Result**: Exact null — metrics identical to baseline
- **Status**: ❌ NULL EFFECT

### 2.15 V2 Preprocessing + Retrain (Experiment E4)
- **What**: Robustified preprocessing (24-28 frames, conf 0.65, area 4096, JPEG 95) + fresh retrains
- **Arm A** (700 train): Test F1 81.67%, specificity 67.92% — External F1 71.43%
- **Arm B** (806 train): Test F1 82.64%, specificity 67.92% — External F1 64.15%
- **Status**: ❌ BOTH DISCARDED — Specificity collapse

### 2.16 DINOv2 ViT-S/14 Retrain (Deployed)
- **What**: Fresh deepfake detector trained on the DINOv2 ViT-S/14 backbone
- **Result**: Best validation F1 0.8608, best validation accuracy 0.8616; test F1 0.8375 (accuracy 0.8375)
- **Status**: ✅ DEPLOYED — superior validation profile led to adoption as the deployed deepfake detector

## 3. AI Detector Evolution

### 3.1 Swin Transformer Baseline
- **Architecture**: microsoft/swin-tiny-patch4-window224-224 + Linear(768, 2)
- **Results**: Accuracy 80.0%, F1 81.25%, specificity 75.86%
- **Status**: ❌ Replaced

### 3.2 DINOv2 ViT-B/14 + Logistic Regression (Adopted)
- **Architecture**: facebook/dinov2-base (frozen) + LogisticRegression(C=0.5)
- **Results**:
  - Validation: Accuracy 93.33%, F1 93.94%, specificity 86.21%
  - Test: Accuracy 91.67%, F1 92.54%
  - External: Accuracy 82.0%, F1 81.63%
- **Status**: ✅ ADOPTED

## 4. Checkpoint Investigation

### 4.1 best_model.pth (current, deployed, 84.2 MB)
- **Architecture**: DINOv2 ViT-S/14 (verified from checkpoint config: `backbone: 'dinov2_vits14'`)
- **Params**: ~22.06 million
- **Size**: 84.2 MB — consistent with the DINOv2 ViT-S/14 state dict
- **Date**: 2026-08-30
- **Best validation F1**: 0.8608
- **Test F1**: 0.8375
- **Status**: ✅ DEPLOYED — active deepfake detector

### 4.2 best_model.bak (15.6 MB)
- **Architecture**: EfficientNet-B0 (4.0M params × 4 bytes ≈ 16 MB)
- **Size**: 15.6 MB — consistent with EfficientNet-B0
- **Date**: 2026-08-15
- **Status**: Backup of the original v1 EfficientNet-B0 baseline

### 4.3 best_model.bak2 (15.6 MB)
- **Architecture**: EfficientNet-B0
- **Date**: 2026-08-29
- **Status**: Backup from v2 experiment era

### 4.4 best_model.bak3 (15.6 MB)
- **Architecture**: EfficientNet-B0
- **Date**: 2026-08-29
- **Status**: Backup from v2 experiment era

### 4.5 classifier.pth (15.1 KB)
- **Architecture**: Logistic Regression (not a neural network)
- **Contains**: scaler_mean [768], scaler_scale [768], coef [768], intercept
- **Date**: 2026-08-27
- **Status**: ✅ DEPLOYED (AI detector classifier)

## 5. Model Comparison Table

| Model/Checkpoint | Architecture | Dataset | Test F1 | Test Spec | External F1 | Problem | Decision |
|-----------------|-------------|---------|---------|-----------|-------------|---------|----------|
| B0 Baseline | EfficientNet-B0 | 850 videos | 85.29% | 88.37% | 55.81% | External gap | ✅ SUPERSEDED by DINOv2 |
| Mining Retrain | EfficientNet-B0 | 850 (weighted) | 81.82% | — | — | FP doubling | ❌ REVERTED |
| Fine-tune A | EfficientNet-B0 | 850 | 81.82% | 88.37% | — | Test regression | ❌ REVERTED |
| Fine-tune B | EfficientNet-B0 | 850 | 83.08% | 90.70% | — | FN increase | ❌ REVERTED |
| ViT-B/16 Init | ViT-B/16 | 850 | 65.17% | 66.04% | 70.18% | Specificity collapse | ❌ REVERTED |
| B0 Expansion | EfficientNet-B0 | 1000 | 78.35% | 67.92% | 70.18% | Specificity collapse | ❌ REVERTED |
| **DINOv2 ViT-S/14** | **DINOv2 ViT-S/14** | **1106** | **83.75%** | **—** | **—** | **—** | **✅ DEPLOYED** |
| V2 Arm A | EfficientNet-B0 | 1106 | 81.67% | 67.92% | 71.43% | Specificity collapse | ❌ DISCARDED |
| V2 Arm B | EfficientNet-B0 | 1106 | 82.64% | 67.92% | 64.15% | Specificity collapse | ❌ DISCARDED |
| AI Swin | Swin-Tiny | 600 | 81.25% | 75.86% | 78.69% | Low F1 | ❌ REPLACED |
| AI DINOv2+LogReg | DINOv2 ViT-B/14 | 600 | 92.54% | 82.76% | 81.63% | — | ✅ ADOPTED |

> **F1 clarification**: The EfficientNet-B0 baseline reported a higher test F1 (85.29%) than the deployed DINOv2 ViT-S/14 (83.75%). However, the DINOv2 model was selected based on its superior **validation** profile (best val F1 86.08% vs. the B0 candidate 74.84%), which better reflected expected generalisation. The deployment decision prioritised the validation F1 as the model-selection criterion.

## 6. Why DINOv2 Was Adopted for Deepfake Detection
- Self-supervised pretrained features capture semantically different artefact patterns than supervised ImageNet CNN features
- ViT architecture has a different inductive bias than CNN (global attention vs local convolutions)
- The DINOv2 ViT-S/14 retrain delivered the highest validation F1 (86.08%) across all deepfake candidates
- The DINOv2 checkpoint (`best_model.pth`, 84.2 MB) became the deployed deepfake detector, replacing the earlier EfficientNet-B0 baseline

## 7. Key Lessons Learned
1. Validation gains on small datasets don't reliably predict test performance
2. Aggressive hard-negative weighting trades away specificity
3. Changing training-distribution mix doesn't transfer on small datasets
4. External generalization gap is fundamental — data coverage, not model architecture
5. The Balanced B0 baseline (85.29 F1, 5 FP/5 FN) was the strongest internal test performer, but the DINOv2 ViT-S/14 model's superior validation profile drove the final deployment decision
