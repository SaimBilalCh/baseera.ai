# Problems Encountered and Solutions

## 1. False Positives on Real Social-Media Videos

### Problem
The deepfake detector frequently classified real social-media videos as deepfake.

### Cause
- Social-media compression creates artifacts similar to manipulation signatures
- Beautification filters alter face textures
- Unusual camera angles and lighting conditions
- Model partly relies on face-boundary and background context rather than pure facial artifacts

### Investigation
- Grad-CAM diagnostic revealed model focuses on face-boundary ring and background
- Shortcut diagnostic confirmed background suppression corrects 3/5 false positives
- Source-bias analysis showed poor separation on Celeb-DF (Real 40% vs Fake 60% P(deepfake))

### Attempted Solutions
1. Hard-negative mining (boosted 4×) → Doubled FPs (5→10)
2. Difficulty-rebalance retrain → Doubled FPs (5→11)
3. Compression augmentation → Collapsed specificity (86.79%→75.47%)
4. Dataset expansion → Collapsed specificity on studio reals (Celeb-DF_Real 80%→10%)

### Final Decision
Locked baseline retained at threshold 0.45 with balanced profile (5 FP / 5 FN). No experiment achieved a better balanced trade-off.

## 2. False Negatives on Deepfake Videos

### Problem
Some deepfake videos (especially subtle Celeb-DF and FF++ fakes) were classified as real.

### Cause
- Subtle manipulation artifacts in high-quality deepfakes
- Model's face-boundary reliance doesn't help when blending is high-quality
- Source-distribution shift: training fakes differ from test fakes

### Investigation
- Error taxonomy found unusual_camera_angle and low_resolution are error-disproportionate
- Grad-CAM showed collapsed inner-face attention on false negatives

### Attempted Solutions
1. Hard-positive mining → Regressed overall test F1
2. Expansion dataset → Reduced FNs (10→5) but at cost of specificity

### Final Decision
Baseline's 5 FN accepted as inherent limitation. External fake recall (48%) documented as deployment caveat.

## 3. Benchmark vs Real-World Performance Gap

### Problem
Models performed well on benchmark datasets (Celeb-DF, FF++) but poorly on external held-out videos.

### Cause
- Training data distribution differs from real-world social-media data
- External fakes use different generation methods, compression levels, and quality
- Domain shift between benchmark and deployment scenarios

### Investigation
- External evaluation: Deepfake detector 48% fake recall (vs 85% internal test)
- AI detector: 80% external recall (vs 100% internal)
- Gap quantified across multiple experiments

### Attempted Solutions
1. Compression augmentation → Operating-point shift, specificity collapse
2. Deepfake-pretrained ViT init → Test F1 dropped 15pp
3. TTA → Score distribution downshift
4. Dataset expansion → Domain shortcut ("polished = deepfake")

### Final Decision
Gap acknowledged as fundamental limitation. Best balanced profile retained.

## 4. V2 Specificity Collapse

### Problem
V2 preprocessing + retraining arms showed dramatically reduced specificity (67.92% vs 83.02% baseline).

### Cause
- V2 preprocessing changed input distribution
- Retraining on v2 crops shifted decision boundary
- Studio-clean real videos misclassified as deepfake

### Investigation
- Arm A: Celeb-DF_Real 20% specificity, FF++_Real 50%
- Arm B: Similar pattern
- External recall improved but internal specificity collapsed

### Final Decision
Both v2 arms DISCARDED. Neither the V1 EfficientNet-B0 baseline nor the v2 arms offered a usable trade-off; see Section 9 for how the architecture was ultimately resolved via the DINOv2 ViT-S/14 deployment.

## 5. Audio Model False Positives/Negatives

### Problem
AASIST and NeS2Net produced unreliable results on social-media audio.

### Cause
- Social-media audio undergoes aggressive platform compression
- Re-encoding artifacts confuse anti-spoofing models
- Background noise, music, and environmental sounds
- Short audio clips provide insufficient evidence

### Investigation
- Tested multiple audio models on social-media data
- AASIST/NeS2Net showed high false-positive and false-negative rates

### Final Decision
Switched to Spectra-AASIST3 (XLS-R-300M + KAN-AASIST) which handles diverse audio conditions better. Uses uncertain band (±0.15 logit) and confidence scaling for short clips.

## 6. CPU Inference Limitations

### Problem
All inference runs on CPU — no GPU available in deployment.

### Cause
- Deployment environment lacks GPU hardware
- Model loading and inference are CPU-bound

### Impact
- Slower inference (batched inference adopted as optimization)
- Audio detector limited to 4 ONNX Runtime threads
- Grad-CAM adds latency to explanation generation

### Solution
- Batched per-track inference adopted (1.15× speedup, verified equivalent)
- Audio runs asynchronously in background
- Progress streamed via WebSocket to maintain responsive UI

## 7. Dependency and Version Conflicts

### Problem
Python package dependencies occasionally conflict.

### Cause
- Multiple ML frameworks (PyTorch, transformers, ONNX Runtime)
- MediaPipe, facenet-pytorch, scikit-learn version compatibility
- Python virtual environment isolation needed

### Solution
- `requirements.txt` with pinned versions
- Python venv for isolation
- Some packages (onnxruntime, soundfile, httpx, scikit-learn) not in requirements.txt but required

## 8. Preprocessing Failures

### Problem
2 videos consistently fail preprocessing (sdf02.mp4, sdf03.mp4).

### Cause
These files are HTML download pages, not actual video files.

### Solution
Excluded by the video loader (decode validation catches non-video files). Logged in preprocessing_report.csv with status FAILED.

## 9. Checkpoint Architecture Transitions

### Problem
Model architecture changed from EfficientNet-B0 to DINOv2 ViT-S/14 during development.

### Cause
Attempted to improve external generalization and overall validation profile with a different architecture.

### Investigation
- EfficientNet-B0 baseline achieved strong internal test F1 (85.29%) but weak external fake recall (48%)
- The EfficientNet-B0 candidate's best validation F1 was 74.84%, while DINOv2 ViT-S/14 achieved best validation F1 86.08% (accuracy 86.16%)
- Both v2 arms (using EfficientNet-B0) showed specificity collapse
- DINOv2 ViT-S/14 produced the highest validation F1 of any deepfake candidate

### Solution
- **DINOv2 ViT-S/14 deployed as the active deepfake detector** (`best_model.pth`, 84.2 MB)
- The runtime `DeepfakeDetector` class supports both `efficientnet_b0` and `dinov2_vits14` backbones; the deployed checkpoint's config (`backbone: 'dinov2_vits14'`) selects the DINOv2 path at load time
- .bak/.bak2/.bak3 backups of the EfficientNet-B0 checkpoints preserved for reproducibility and rollback

## 10. Deployment Limitations

### Problem
System designed for local development only — no production deployment infrastructure.

### Cause
- FYP scope limited to proof-of-concept
- No Docker, CI/CD, or process management
- No reverse proxy or SSL

### Current State
- Backend: uvicorn on localhost:8000
- Frontend: next dev on localhost:3000
- Database: PostgreSQL on localhost:5432
- No containerization or orchestration

## 11. Slow LLM Provider Latency (Gemini → Groq Migration)

### Problem
Fact-checking runs were taking **minutes** instead of seconds. The bottleneck was the LLM provider used for claim extraction and verification (originally Google Gemini on its free tier, which was heavily rate-limited and slow).

### Investigation
- Gemini's free tier (`gemini-3.6-flash`) responded slowly: a single extraction call (Stage 2) took 30–60+ seconds; each verification call (Stages 4/5) added further delay.
- Research revealed **Groq** as a superior free alternative: permanent free tier, no credit card, OpenAI-compatible endpoint, very fast inference (hundreds of tokens/sec on LPUs).
- Groq models (`qwen/qwen3.8-27b`, `openai/gpt-oss-120b`) consistently respond in 1–3 seconds — a 10–30× improvement over Gemini's free tier.

### Solution
Replaced the entire `google-genai` SDK with Groq's OpenAI-compatible API:

1. **New client**: `app/services/fact_check/llm_client.py` (replaces the old `gemini_client.py`, which is now deleted). Uses `openai.AsyncOpenAI` pointed at `https://api.groq.com/openai/v1` with JSON Object Mode (`response_format={"type":"json_object"}`).
2. **Shared interface**: `generate_json(prompt, response_schema, ...)` — same signature, same callers. Consumers (`claim_extractor.py`, `verifier.py`, `notable_content_verifier.py`) updated to import from `llm_client`.
3. **Config**: `GROQ_API_KEY` + `GROQ_MODEL` (default: `qwen/qwen3.8-27b`); `GEMINI_API_KEY` and `GEMINI_MODEL` removed.
4. **Deps**: `google-genai` uninstalled; `openai` added to `requirements.txt`.

Verified by live E2E pipeline test: full fact-check (extraction + 2 claims + 1 notable) completed in **~4 seconds** total, down from minutes. All Gemini references removed from codebase and documentation.

### Notes on previous AFC Warning (now resolved)
The `google-genai` SDK previously emitted a spurious "AFC not recommended" warning on every Gemini call. This was fixed by setting `automatic_function_calling.disable=True` — but is now entirely moot since the `google-genai` package has been uninstalled and replaced by `openai` + Groq.

### Regression Check
- Backend compiles cleanly (`py_compile` all modules)
- `google-genai` fully removed (no imports remain; `pip list` confirms uninstalled)
- Mocked E2E pipeline test: all modules import and run correctly with `llm_client`
- Live Groq E2E: extraction 2.7s, parallel verification 1s, total 4.1s
- Frontend ESLint: exit 0, no new errors
- All Gemini references removed from frontend (`FactCheckSection.tsx`, `results/page.tsx`) and backend (`pipeline.py`, `config.py`, `llm_client.py` docstrings)
