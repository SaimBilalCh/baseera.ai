# Artifacts and Feature Learning

## 1. Overview
This document explains what visual and audio artifacts Baseera AI's models learn to detect, and distinguishes between different types of feature representations.

## 2. Visual Artifacts Targeted by Deepfake Detector

### 2.1 What the Model Learns (from Grad-CAM Diagnostics)

The Grad-CAM diagnostic findings below were gathered from the **EfficientNet-B0 baseline** during the explanation and shortcut-analysis phase (see `06_Explainability.md`). The deployed deepfake model is now **DINOv2 ViT-S/14**; the artefact categories the model targets are the same, but the exact Grad-CAM activation distributions were measured on the B0 diagnostics.

**Consistently High Activation Regions (all verdicts):**
- Face-boundary ring (the transition zone between face and background)
- Jaw/chin area
- Scene background

**True Positive (deepfake correctly detected):**
- Strong face_boundary activation (66%)
- Jaw activation (25%)
- Cheeks activation (20%)

**Key Artifacts the Model Detects:**
- **Facial blending inconsistencies**: The boundary where the manipulated face meets the original head/neck shows artifacts
- **Skin/face boundary inconsistencies**: Transition zones between real and manipulated skin
- **Lighting inconsistencies**: Mismatches between face lighting and scene lighting
- **Compression artifacts**: Social-media compression interacting with manipulation artifacts

### 2.2 Artifacts NOT Explicitly Engineered
The model learns features automatically from data. It was NOT explicitly trained to detect:
- Specific frequency-domain patterns
- Facial landmark geometric anomalies
- Temporal flickering (frame-to-frame inconsistency)
- Color space artifacts

### 2.3 Shortcut Features (Confirmed by Diagnostic)
The model partly relies on:
- **Scene background context**: Background suppression corrected 3/5 false positives
- **Face-box boundary ring**: Boundary masking corrected 2/5 false positives
- These are partially legitimate (compression/blending evidence) and partially shortcuts

## 3. Visual Artifacts Targeted by AI-Generated Detector

### 3.1 Full-Frame Analysis
The AI detector (DINOv2 + logistic regression) analyzes FULL FRAMES, not face crops:
- AI-generated content produces artifacts at the scene level
- GAN artifacts: texture inconsistencies, mode-specific patterns
- Diffusion model artifacts: subtle noise patterns, coherence issues
- The DINOv2 backbone captures high-level semantic features

### 3.2 Feature Representation
- DINOv2 CLS token (768-dimensional vector)
- Captures global scene semantics and texture patterns
- Self-supervised pretrained on large image corpus
- Linear classifier (logistic regression) operates on these frozen features

## 4. Audio Artifacts Targeted by Spectra-AASIST3

### 4.1 Spectral Analysis
- XLS-R-300M front-end extracts spectral features from audio
- KAN-AASIST back-end classifies spoof vs bonafide
- Targets: synthetic speech artifacts, vocoder artifacts, bandwidth limitations

### 4.2 What It Detects
- Generated speech patterns (neural vocoder signatures)
- Spectral envelope anomalies
- Phase inconsistencies
- Temporal envelope artifacts

## 5. Types of Feature Representations

### 5.1 Manually Engineered Features
**NOT used in Baseera AI.** The project does not use hand-crafted features like:
- LBP (Local Binary Patterns)
- HOG (Histogram of Oriented Gradients)
- Hand-crafted frequency-domain features

### 5.2 Learned Features (Backbone)
- DINOv2 ViT-S/14: Deployed deepfake detector backbone — self-supervised ViT features (384-dim)
- DINOv2 ViT-B/14: AI detector backbone — self-supervised ViT features (768-dim)
- EfficientNet-B0: Superseded deepfake baseline (CNN features, ImageNet pretrained)
- These features are learned automatically, not hand-crafted

### 5.3 Pretrained Representations
- **ImageNet pretrained** (EfficientNet-B0, superseded): Features learned from 1M+ images across 1000 classes
- **DINOv2 self-supervised** (both deepfake and AI backbones): Features learned from millions of images without labels
- These provide general visual representations adapted to the detection task

### 5.4 Model-Specific Embeddings
- DINOv2 ViT-S/14: 384-dimensional CLS token embedding (deployed deepfake detector)
- DINOv2 ViT-B/14: 768-dimensional CLS token embedding (AI detector)
- DINOv2 ViT-S/14 (feature map): 384 channels × 16 × 16 patch-token spatial grid (deepfake backbone contract)
- EfficientNet-B0: 1280-dimensional feature vector after global average pooling (superseded baseline)

## 6. Feature Learning vs Feature Engineering
Baseera AI relies on **learned features** throughout:
1. Pretrained backbone provides general visual/audio features
2. Fine-tuning (deepfake detector) or frozen extraction (AI detector) adapts features
3. Simple classifiers (linear/logistic) make final decisions
4. No manual feature engineering in the pipeline
