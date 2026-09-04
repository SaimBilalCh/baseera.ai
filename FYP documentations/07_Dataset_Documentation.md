# Dataset Documentation

## 1. Overview
Baseera AI uses multiple datasets for training, validation, testing, and external evaluation of its detection models.

## 2. Deepfake Detector Dataset

### 2.1 Source Composition (v2 manifest, 1106 videos)

**DEEPFAKE class (531 videos):**
| Source | Count | Description |
|--------|-------|-------------|
| Celeb-DF_Fake | 100 | Celebrity face-swap deepfakes |
| FaceForensics++_Fake | 100 | FF++ manipulated videos (C23 compression) |
| Social_Media_Deepfake | 150 | Social-media sourced deepfakes |
| Deepfake (user-collected) | 75 | Newset expansion: real_newset_001-075 |
| UADFV | 48 | Universal Audio-DeepFake Video dataset |
| DeepfakeTIMIT | 44 | Face-swap using GANs |
| General-deepfake | 14 | Miscellaneous deepfake sources |

**REAL class (575 videos):**
| Source | Count | Description |
|--------|-------|-------------|
| Social_Media_Real | 300 | Real social-media videos (shared master set) |
| Celeb-DF_Real | 100 | Original celebrity videos |
| FaceForensics++_Real | 100 | Original FF++ videos |
| Real (user-collected) | 75 | Newset expansion |

### 2.2 Data Splits (v2, stratified by label+source, seed 42)
| Split | Videos | Description |
|-------|--------|-------------|
| Train | 774 | Training set |
| Validation | 221 | Model selection and threshold optimization |
| Test | 111 | Final one-shot evaluation |
| **Total** | **1,106** | |

### 2.3 External Held-Out Set
- 50 unseen videos (25 real + 25 fake: celebdf 8/8, ffpp 8/8, socialmedia 9/9)
- Collected AFTER models were frozen — never trained on
- MD5 leakage-checked against all split content_keys (0 hits)
- Purpose: evaluate generalization to unseen data

## 3. AI-Generated Detector Dataset

### 3.1 Source Composition (600 videos)
| Source | Count | Class | Description |
|--------|-------|-------|-------------|
| Social_Media_AI | 300 | AI_GENERATED | AI-generated video content |
| Social_Media_Real | 300 | REAL | Real social-media videos |

### 3.2 Data Splits (stratified, seed 42)
| Split | Videos | Real | AI |
|-------|--------|------|-----|
| Train | 420 | 210 | 210 |
| Validation | 120 | 61 | 59 |
| Test | 60 | 29 | 31 |

### 3.3 Perceptual Hash Deduplication
- phash_groups.csv: 601 rows mapping videos to deduplication clusters
- Clusters prevent near-duplicate videos from straddling train/test splits
- Most videos are singletons; some size-2 clusters exist (e.g., ssr0137/ssr0138 → cluster 42)

### 3.4 External Held-Out Set
- 48 social-media videos (25 AI + 23 real)
- Never trained on, MD5 leakage-checked

## 4. Master Split (Cross-Detector Leakage Prevention)

### 4.1 Purpose
The 298 shared social-media real videos appear in BOTH detectors' datasets but are named differently. The master split ensures identical content goes to the same split in both detectors.

### 4.2 Implementation
- MD5 content hash computed for each shared video
- `master_split.csv`: 298 rows with content_key + split assignment
- `master_split.meta.json`: train 0.7 / val 0.2 / test 0.1, seed 42
- Split counts: 209 train / 60 val / 29 test

## 5. Dataset Naming Conventions
- Social Media videos: `sr*.mp4` (deepfake detector), `ssr*.mp4` (AI detector)
- Celeb-DF: `{number}.mp4`
- FaceForensics++: `{number}.mp4`
- User-collected newset: `real_newset_{###}.mp4`, `deepfake_newset_{###}.mp4`

## 6. CSV Metadata Structure

### Deepfake Split CSVs
Columns: `video_name, label, class_name, source, path, content_key`
- label: 0 = DEEPFAKE, 1 = REAL
- content_key: MD5 hash for cross-detector matching

### AI Detector Split CSVs
Columns: `video_name, label, class_name, source, path, cluster, content_key`
- cluster: phash deduplication group ID

### Frame-Level Metadata
Columns: `frame_path, label, video_name, source`
- 4,200 train / 960 val / 480 test frames

## 7. Data Quality Issues

### Known Failures
- `sdf02.mp4` and `sdf03.mp4`: HTML download pages, not videos — always excluded by loader

### Social-Media Data Challenges
- Aggressive platform compression (H.264/H.265, variable bitrate)
- Different resolutions (240p to 1080p)
- Variable lighting conditions
- Side-angle and profile faces
- Multiple faces in single frame
- Small/distant faces
- Beautification and filter effects
- Background variation
- Re-encoding artifacts from sharing/reposting

### Why Social-Media Data Was Important
- Real-world deepfakes primarily circulate on social media
- Benchmark datasets (Celeb-DF, FF++) use high-quality studio-like footage
- Social-media compression introduces artifacts that can confuse models trained on clean data
- Baseera targets social-media use case specifically
- Social-media real videos provide the hardest false-positive test (compressed, filtered, varied)

## 8. Dataset Evolution Across Experiments
- v1: 850 videos (original 6-source composition)
- Expansion (§9.8): +150 user-collected (75 real + 75 deepfake) → 1000 videos
- v2 reorganization: 1106 videos (added UADFV, DeepfakeTIMIT, General-deepfake)
- AI detector: consistent 600 videos throughout

## 9. Preprocessing Statistics
- v1: 848/850 videos processed successfully (2 failures: sdf02, sdf03)
- v2: 998/1000 videos processed successfully (same 2 failures)
- Average frames per video: 12-28 (varies by pipeline version)
- Average face tracks per video: 1-3
