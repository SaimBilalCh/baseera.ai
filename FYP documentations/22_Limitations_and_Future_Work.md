# Limitations and Future Work

## 1. Current Limitations

### 1.1 External Generalization
- Deepfake detector: Only 48% fake recall on external unseen videos
- AI detector: 82% external accuracy (vs 91.67% internal)
- Models struggle with unseen generation methods and compression levels

### 1.2 Source-Specific Weaknesses
- Poor separation on Celeb-DF (Celeb-DF_Real 40% vs Celeb-DF_Fake 60% P(deepfake))
- FF++ external fake recall: 25% (worst source)
- Studio-clean real videos frequently misclassified

### 1.3 No Temporal Modeling
- Analysis is frame-level — no video-level sequence modeling
- Temporal inconsistencies (flickering, temporal artifacts) not explicitly detected
- Track consistency is statistical, not learned

### 1.4 Audio Limitations
- No fine-tuning on Baseera-specific audio data
- Cannot detect lip-sync inconsistencies
- Short audio clips (<2s) produce uncertain results
- 1.22 GB model size

### 1.5 Deployment Limitations
- Local development only — no production deployment
- No concurrent user handling
- No GPU acceleration
- External API dependency (Deepgram, Groq, SerpApi)

### 1.6 Dataset Limitations
- Small dataset sizes (1,106 + 600 videos)
- Limited demographic diversity
- Social-media compression varies by platform
- No adversarial robustness testing

## 2. Future Improvements

### 2.1 Larger, More Diverse Datasets
- 🔮 Collect more diverse deepfake samples (different generators, compression levels)
- 🔮 Add more real-world social-media data from multiple platforms
- 🔮 Include demographic diversity (age, ethnicity, gender)
- 🔮 Adversarial training examples

### 2.2 Temporal Modeling
- 🔮 Segment-level analysis (detect partially manipulated videos)
- 🔮 Temporal attention mechanisms (GRU/LSTM/Transformer)
- 🔮 Frame-to-frame consistency analysis
- 🔮 Suspicious segments timeline

### 2.3 Frequency-Domain Analysis
- 🔮 FFT/DCT-based feature extraction
- 🔮 Frequency branch fusion network
- 🔮 Spectral artifact detection

### 2.4 Stronger Audio Models
- 🔮 Fine-tune audio models on social-media data
- 🔮 Lip-sync detection (audio-visual synchronization)
- 🔮 Multi-speaker handling
- 🔮 Background music separation

### 2.5 Improved Face Processing
- 🔮 Better handling of multiple faces
- 🔮 Improved face tracking across occlusions
- 🔮 3D face reconstruction for better artifact detection
- 🔮 Liveness detection (eye-blinking, rPPG)

### 2.6 Model Optimization
- 🔮 GPU inference support
- 🔮 Model quantization (INT8)
- 🔮 Knowledge distillation
- 🔮 Model pruning
- 🔮 Batch processing optimization

### 2.7 Explainability Enhancement
- 🔮 SHAP/LIME explanations
- 🔮 Attention visualization for ViT models
- 🔮 Natural language explanation generation
- 🔮 Audio explainability
- 🔮 Per-claim evidence visualization

### 2.8 System Improvements
- 🔮 Production deployment (Docker, CI/CD)
- 🔮 Rate limiting and authentication middleware
- 🔮 Batch analysis support
- 🔮 API key management
- 🔮 Monitoring and logging
- 🔮 Human-in-the-loop feedback
- 🔮 Super-resolution preprocessing for low-quality videos

### 2.9 Anti-Adversarial Measures
- 🔮 Adversarial robustness testing
- 🔮 Anti-adversarial preprocessing
- 🔮 Ensemble diversity
- 🔮 Liveness detection layer
