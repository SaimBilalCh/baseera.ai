# Explainability Module

## 1. Purpose

The Explainability Module provides visual evidence of why the detection model reached its classification decision. It generates human-interpretable heatmaps indicating which image regions most influenced the model's prediction, enabling users to evaluate the reasoning behind automated verdicts.

Explainability is essential for building trust and transparency in automated content analysis. In the context of deepfake detection — where results may affect reputation, trust, and decision-making — black-box predictions are insufficient. Users must be able to examine and validate the model's reasoning.

## 2. Why Explainability is Important for Baseera AI

The motivation for including explainability in the Baseera AI system is multifaceted:

1. **Decision transparency**: Deepfake detection affects reputation and trust. Users need to understand why a video was classified as manipulated or authentic, not merely receive a binary verdict.

2. **Error detection**: Visual explanations enable users to identify cases where the model may be relying on spurious features (e.g., background context) rather than genuine manipulation artefacts.

3. **Regulatory and ethical considerations**: Automated content analysis systems increasingly face requirements for explainability and interpretability, particularly in deployment contexts involving content moderation or forensic analysis.

4. **Academic requirement**: The FYP requires demonstration of model interpretability as part of a complete machine learning system.

5. **Diagnostic value**: Grad-CAM analysis during development revealed important insights about model behaviour, including the discovery that the model partly relies on face-boundary and background context (see Section 3).

## 3. Implementation: Grad-CAM

### Status: ✅ Implemented

| Property | Value |
|---|---|
| Library | `pytorch_grad_cam` (GradCAM) |
| Module | `app/detection_pipeline/explainability.py` |
| Class | `ExplainabilityModule` |

### How Grad-CAM Works

Gradient-weighted Class Activation Mapping (Grad-CAM) produces a heatmap that highlights the image regions most influential to the model's classification decision for a specific target class.

The algorithm operates by:

1. Selecting the final convolutional layer of the network (or an equivalent feature-producing layer)
2. Computing the gradient of the target class score with respect to the feature maps of that layer
3. Pooling the gradients to obtain per-feature-map importance weights
4. Weighting the feature maps by these importance weights and summing to produce a coarse heatmap
5. Applying ReLU to retain only positive activations (regions that contributed to the target class)
6. Upsampling the heatmap to the input resolution

The result is a spatially-resolved importance map overlaid on the original image.

### Configuration

| Parameter | Value | Rationale |
|---|---|---|
| Target layer | `model.backbone` (DINOv2) or `model.backbone[-1]` (EfficientNet) | Final feature-producing layer, selected at runtime by `inference.py` |
| Target class | 0 (DEEPFAKE) | Generates heatmaps showing evidence FOR the fake verdict |
| Output format | BGR overlay via `show_cam_on_image()` | Standard Grad-CAM visualisation |
| Input resolution | 224 × 224 | Matches model input crop size |

The runtime `inference.py` selects the target layer as `model.backbone if hasattr(model.backbone, "dino") else model.backbone[-1]`. For the deployed DINOv2 ViT-S/14 backbone (which exposes a `.dino` attribute and outputs a `[B, 384, 16, 16]` patch-token feature map), the whole `_DINOv2Backbone` is used as the Grad-CAM target layer. For the superseded EfficientNet-B0 backbone, the final feature stage (`backbone[-1]`) is used.

### Diagnostic Findings from Grad-CAM Analysis

A 20-video diagnostic analysis was conducted (5 False Positives + 5 False Negatives + 5 True Negatives + 5 True Positives) to understand the model's spatial attention patterns. The quantitative activation distributions below were measured on the **superseded EfficientNet-B0 baseline** during the shortcut-analysis phase. The deployed DINOv2 ViT-S/14 model targets the same artefact categories, but its exact activation distribution has not been measured in the project artifacts:

| Verdict | Face Boundary | Background | Jaw | Cheeks |
|---|---|---|---|---|
| True Negative (TN) | 41% | 26% | 23% | — |
| True Positive (TP) | 66% | — | 25% | 20% |
| False Positive (FP) | 52% | 21% | 20% | — |
| False Negative (FN) | 49% | 31% | 32% | — |

**Key finding**: The model consistently concentrates activation on the face-box boundary ring across all verdict groups. Errors (both false positives and false negatives) show elevated background activation compared to correct predictions. This suggests that the model partly relies on scene context and face-boundary artefacts rather than purely on facial manipulation features.

This diagnostic insight was instrumental in evaluating the model's reliability and understanding the sources of classification errors. It informed later architecture decisions, including the transition from the EfficientNet-B0 baseline to the deployed DINOv2 ViT-S/14 detector, while acknowledging the models' potential dependence on contextual features.

## 4. Evidence Shown to Users

### Frame-Level Evidence

The explainability module produces the following frame-level artefacts:

- **Grad-CAM heatmap overlays**: Colour-coded heatmaps overlaid on the original face crop, showing spatial importance for the DEEPFAKE class
- **Original face crops**: The raw face crop alongside the heatmap overlay for direct comparison
- **Keyframe images**: Selected representative frames saved as JPEG files

### Video-Level Evidence

At the video level, the explainability output includes:

- **Selected keyframes**: Representative frames from each tracked face, selected based on quality scoring
- **Overall detection explanation text**: Template-generated natural language describing the detection result and key observations
- **Module-specific explanations**: Separate explanations for visual detection, audio detection, and fact-checking results
- **Detection flags**: Diagnostic flags (e.g., `suspicious_borderline`, `low_frame_count`) that qualify the confidence of the result

### Frontend Presentation

The explainability output is presented to users through multiple frontend components:

| Component | Presentation |
|---|---|
| ExplanationModal | Full-screen modal with markdown-rendered explanation text and keyframe image grid |
| Results page | Forensic Explanation section showing keyframe images with Grad-CAM overlays |
| PDF Report | Includes analysis snapshot with thumbnail and forensic frames |

The ExplanationModal provides the most detailed view, rendering the explanation text in markdown format alongside a grid of keyframe images with their corresponding Grad-CAM overlays.

## 5. How Raw Predictions Become Human-Readable Explanations

The transformation from model output to user-facing explanation proceeds through the following pipeline:

### Stage 1: Raw Prediction
The detection model produces per-frame probability scores for DEEPFAKE vs REAL classification.

### Stage 2: Aggregation
Per-frame scores are aggregated into a video-level verdict and confidence score using weighted-evidence aggregation (see `02_Deepfake_Visual_Detection.md`, Section 9).

### Stage 3: Grad-CAM Generation
Grad-CAM heatmaps are generated for representative frames (selected by quality scoring and temporal diversity).

### Stage 4: Cross-Model Context
The cross-validation guard (AI detector cross-validation, audio detection results) adds contextual information to the explanation.

### Stage 5: Explanation Assembly
Explanation text is assembled from:
- Detection verdict and confidence level
- Key forensic observations (Grad-CAM-derived)
- Temporal consistency analysis (frame-to-frame score variance)
- Module-specific details (AI detector score, audio score, fact-check status)
- Diagnostic flags and warnings

### Stage 6: Frontend Rendering
The assembled explanation is rendered with keyframe images, Grad-CAM overlays, and formatted text.

### Verdict Mapping

Model verdicts are translated to user-readable labels:

| Model Verdict | User-Readable Verdict |
|---|---|
| AI-Generated (AI-only fallback) | "AI-Generated Content" |
| Low quality / inconclusive input | "Low Quality / Inconclusive" |
| Low evidence / uncertain | "Review Needed" |
| Fake prediction | "Likely Manipulated" |
| Real prediction | "Likely Authentic" |
| Fallback (unresolved) | "Uncertain" |

## 6. What Explainability Does NOT Include

The current explainability module has well-defined scope limitations:

| Capability | Status |
|---|---|
| Grad-CAM for the deepfake detector (DINOv2 ViT-S/14) | ✅ Implemented |
| Grad-CAM for the AI detector (DINOv2 ViT-B/14 + LogReg) | ❌ Not implemented |
| SHAP values | ❌ Not implemented |
| LIME explanations | ❌ Not implemented |
| Attention visualisation for DINOv2 | ❌ Not implemented |
| Per-pixel feature importance | ❌ Not implemented |
| Temporal attention maps | ❌ Not implemented |
| Audio explainability | ❌ Not implemented |
| Natural language explanation generation | ❌ Template-based only |

The absence of Grad-CAM for the AI-generated content detector (DINOv2 ViT-B/14 + logistic regression) is a notable gap: this detector does not use a trainable CNN head, and its frozen-embedding classifier does not expose Grad-CAM-compatible convolutional feature maps in the same manner as the deepfake detector. ViT attention mechanisms differ fundamentally from convolutional feature maps, and Grad-CAM adaptation for transformers is approximate at best.

## 7. Artifacts Produced

| Artifact | Description |
|---|---|
| `gradcam_{i}.jpg` | Grad-CAM overlay images, one per representative frame |
| `keyframes` | Selected representative frame images (JPEG) |
| `report.json` | Complete analysis report with embedded explanation data |
| PDF report | Downloadable report including analysis snapshot and forensic frames |

These artifacts are stored per-analysis and referenced in the frontend presentation and downloadable report.

## 8. Limitations

1. **Transformer adaptation**: The deployed deepfake detector uses a DINOv2 ViT-S/14 backbone. Grad-CAM is applied to its `[B, 384, 16, 16]` patch-token feature map, which is an approximation — Grad-CAM was originally designed for CNN feature maps, and for ViT-based models the adaptation may not represent the model's actual attention mechanism as faithfully.

2. **Correlation, not causation**: Grad-CAM heatmaps show which regions correlate with the model's decision, not which regions causally influence it. Regions highlighted may include both legitimate manipulation artefacts and spurious contextual features.

3. **Explanation quality depends on model accuracy**: Poor predictions produce misleading explanations. A false positive with a Grad-CAM heatmap showing strong activation on a real face may confuse rather than inform the user.

4. **Template-based text**: Explanation text is assembled from templates rather than generated by a language model. This limits nuance and may produce generic descriptions that do not capture the specific characteristics of a given video.

5. **No audio explainability**: Audio detection results are presented as numerical scores and verdicts without any visual or textual explanation of which audio characteristics influenced the decision.

6. **Resolution constraints**: Grad-CAM operates on 224 × 224 input crops, limiting the spatial resolution of the heatmap. Fine-grained manipulation artefacts may not be clearly localised at this resolution.

7. **CPU inference latency**: Generating Grad-CAM heatmaps adds to inference time on CPU-only systems, particularly for videos with many representative frames.

8. **No temporal explainability**: The current implementation generates per-frame heatmaps independently. Temporal patterns in the model's decision-making (e.g., which frames contributed most to the video-level verdict) are not visually explained.

---

*See also: `02_Deepfake_Visual_Detection.md` for the detection model whose decisions are explained, `01_AI_Generated_Visual_Detection.md` for the AI detector (without Grad-CAM support), and `10_Frontend_Integration.md` for how explainability artifacts are presented to users.*
