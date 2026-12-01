# Constraints and Assumptions

## 1. Constraints

### 1.1 Computational Resources
- **CPU-only training and inference**: No GPU available in the development/deployment environment
- **Limited RAM**: Models loaded on demand, not pre-loaded
- **Training time**: Deepfake detector training (DINOv2 ViT-S/14, 22M params) takes extended time on CPU
- **Inference latency**: Audio detector limited to 4 ONNX Runtime threads

### 1.2 Dataset Constraints
- **Small dataset size**: 1,106 videos for deepfake detector, 600 for AI detector
- **Limited source diversity**: Social-media data dominates; studio-quality sources under-represented
- **No temporal diversity**: Single deepfake generation methods per source
- **External generalization gap**: 48% external fake recall (deepfake), 82% external accuracy (AI)

### 1.3 Model Constraints
- **Model size**: Spectra-AASIST3 is 1.22 GB (largest artifact)
- **No fine-tuning on audio**: Audio model used as-is from pretraining
- **Simple classifiers**: Linear/logistic regression on frozen features
- **No temporal modeling**: Frame-level analysis only (no video-level sequence models)

### 1.4 Deployment Constraints
- **Local development only**: No production deployment infrastructure
- **No containerization**: No Docker, no orchestration
- **No CI/CD**: Manual deployment process
- **External API dependency**: Requires internet for Deepgram, Groq, SerpApi

### 1.5 Video Constraints
- **Maximum duration**: 60 seconds
- **Face detection dependency**: Deepfake detector requires detectable faces
- **Minimum face size**: 64×64 pixels (4,096 px²)
- **Audio quality**: Social-media compression degrades audio analysis

## 2. Assumptions

### 2.1 User Assumptions
- User has a modern web browser
- User has internet connection (for video downloads and API calls)
- User provides valid video URLs or files
- User understands results are probabilistic, not definitive

### 2.2 Data Assumptions
- Training data is representative of deployment scenarios
- Social-media compression patterns remain consistent
- Deepfake generation techniques evolve slower than model retraining cycles
- Real videos are genuinely authentic (not mislabeled)

### 2.3 Technical Assumptions
- PostgreSQL is available and properly configured
- Google OAuth client credentials are configured for the callback and redirect origins
- API keys are valid and have sufficient quota
- FFmpeg and yt-dlp are installed and accessible
- Python virtual environment has all required packages

### 2.4 Model Assumptions
- DINOv2 self-supervised features (ViT-S/14) transfer to deepfake detection
- DINOv2 self-supervised features are discriminative for AI detection
- Pre-trained audio models generalize to social-media audio
- Grad-CAM provides meaningful explainability for the deepfake model
