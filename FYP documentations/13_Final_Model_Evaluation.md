# Final Model Evaluation

## 1. Overview
Comprehensive evaluation of all deployed models in Baseera AI, including internal test sets and external held-out evaluations.

## 2. Deepfake Visual Detector (DINOv2 ViT-S/14 — Deployed)

The deployed deepfake detector uses a **DINOv2 ViT-S/14** backbone. Its authoritative metrics are recorded in the deployment evaluation report (`eval_report_dinov2.json`). The superseded EfficientNet-B0 baseline metrics are retained in a subsection below for comparison.

### 2.1 Deployed Model Metrics (DINOv2 ViT-S/14)

#### Overall Performance (`eval_report_dinov2.json`)

| Metric | Test Value |
|--------|-----------|
| Accuracy | 83.75% |
| Precision | 81.71% |
| Recall (DEEPFAKE) | 85.90% |
| F1 Score | 83.75% |
| True Positives | 67 |
| True Negatives | 67 |
| False Positives | 15 |
| False Negatives | 11 |
| n (evaluated) | 160 |

#### Validation Performance

| Metric | Value |
|--------|-------|
| Best validation F1 | 86.08% |
| Best validation accuracy | 86.16% |

### 2.2 Superseded Baseline (EfficientNet-B0, Historical)

The original EfficientNet-B0 baseline achieved the following metrics before being superseded by the DINOv2 ViT-S/14 deployment.

| Metric | Value |
|--------|-------|
| Test Accuracy | 87.01% |
| Test Precision | 85.29% |
| Test Recall (DEEPFAKE) | 85.29% |
| Test F1 | 85.29% |
| Specificity | 88.37% |
| FPR | 11.63% |
| Confusion Matrix | [[38, 5], [5, 29]] |
| Unclassifiable (test) | 8 |
| External F1 | 55.81% |
| External fake recall | 48.00% |
| Threshold | 0.45 (locked) |

**Per-Source (EfficientNet-B0 test set):**

| Source | N | Accuracy | Fake Recall | Real Specificity |
|---|---|---|---|---|
| Celeb-DF_Fake | 10 | 80.00% | 80.00% | — |
| Celeb-DF_Real | 10 | 80.00% | — | 80.00% |
| FaceForensics++_Fake | 10 | 87.50% | — | — |
| FaceForensics++_Real | 10 | 75.00% | — | 75.00% |
| Social_Media_Deepfake | 16 | 87.50% | 87.50% | — |
| Social_Media_Real | 29 | 96.00% | — | 96.00% |

**External Per-Source (EfficientNet-B0):**

| Source | N | Accuracy |
|---|---|---|
| celebdf | 16 | 62% |
| ffpp | 16 | 50% |
| socialmedia | 17 | 71% |

### 2.3 Key Observations (Deployed DINOv2 ViT-S/14)
- Selected as deployment due to the strongest validation profile (best val F1 86.08%) among all deepfake candidates
- Test performance (83.75% F1) is slightly lower than the EfficientNet-B0 test F1 (85.29%), noting the B0 figure came from the different 850-video-era test split
- The deployment prioritised the validation F1 (model-selection criterion) over the B0's internal test F1

## 3. AI-Generated Content Detector (DINOv2 + Logistic Regression)

### 3.1 Test Dataset
- 60 videos: 31 AI-Generated / 29 Real
- Source: Social Media

### 3.2 Internal Test Performance
| Metric | Value |
|--------|-------|
| Accuracy | 91.67% |
| Precision | 86.11% |
| Recall (AI detection) | 100.00% |
| F1 Score | 92.54% |
| Specificity | 82.76% |
| TP/FP/FN/TN | 31/5/0/24 |

### 3.3 External Held-Out Evaluation (48 videos)
| Metric | Value |
|--------|-------|
| Accuracy | 82.00% |
| Precision | 83.33% |
| Recall (AI detection) | 80.00% |
| F1 Score | 81.63% |
| Specificity | 84.00% |
| TP/FP/FN/TN | 20/4/5/21 |

### 3.4 Known False Positives (error_log.csv)
| Video | P(AI) | Notes |
|-------|-------|-------|
| ssr0262 | 0.87 | Real video misclassified as AI |
| ssr0283 | 0.59 | Borderline |
| ssr062 | 0.85 | Real video misclassified as AI |
| ssr079 | 0.60 | Borderline |

### 3.5 Key Observations
- 100% recall on AI-generated content (internal test)
- 4 false positives on real social-media videos
- External generalization: 82% accuracy (−9.67pp from internal)
- Strong performance for a linear classifier on frozen features

## 4. Audio Deepfake Detector (Spectra-AASIST3)

### 4.1 Evaluation Status
- **Not evaluated as standalone** in Baseera evaluation framework
- Published benchmark: State-of-the-art on ASVspoof 2024 (NOT Baseera numbers)
- Contributes 20% weight to overall fused verdict
- Evaluated per-video with uncertain band (±0.15 logit)

### 4.2 Audio-Specific Metrics
- Not available as separate metrics in project artifacts
- Audio contributes to the overall system verdict via cross-modal fusion

## 5. Cross-Model Fusion Performance

### 5.1 Fusion Strategy
- 80% visual + 20% audio spoof probability
- Only applied when audio confidence >= 0.55
- Cross-model validation: AI detector score filters deepfake false positives

### 5.2 Fused Verdict Categories
| Verdict | Condition |
|---------|-----------|
| Likely Manipulated | Visual prediction is Fake |
| Likely Authentic | Visual prediction is Real |
| AI-Generated Content | AI-only fallback + AI says AI-Generated |
| Review Needed | Low evidence, uncertain, or borderline |
| Low Quality / Inconclusive | Input quality too low |
| Uncertain | Fallback |

## 6. Limitations of Evaluation
- Internal test set is small (111 videos for deepfake, 60 for AI)
- External set is small (50 + 48 videos)
- Audio evaluation not separately reported
- No per-demographic analysis
- No adversarial robustness testing
- No latency benchmarks reported in project artifacts
- CPU-only inference limits real-time capability
- The deployed DINOv2 ViT-S/14 and superseded EfficientNet-B0 metrics are measured on different test splits/eras and are not directly comparable
