# Implementation Traceability Matrix

## 1. Overview
This matrix maps requirements to implementations, ensuring every major requirement corresponds to actual code.

## 2. Traceability Table

| Requirement | Feature | Module | Source Code | Model | Dataset | Test/Evaluation | Documentation |
|-------------|---------|--------|------------|-------|---------|-----------------|---------------|
| FR-01: Media Input | URL download | utils/downloader.py | yt-dlp integration | — | — | Manual testing | 15_Backend_API |
| FR-01: Media Input | File upload | main.py (/analyze-upload) | FastAPI file handling | — | — | Manual testing | 15_Backend_API |
| FR-02: Analysis Selection | Analysis type toggle | analyze/page.tsx | React state management | — | — | UI testing | 16_Frontend |
| FR-03: Deepfake Detection | Face-crop analysis | deepfake_detector/detector.py | DINOv2 ViT-S/14 | best_model.pth | 1106 videos | 83.75% acc, 83.75% F1 | 02_Deepfake_Detection |
| FR-04: AI Detection | Full-frame analysis | ai_generated_detector/detector.py | DINOv2 + LogReg | classifier.pth + dinov2-base | 600 videos | 91.67% acc, 92.54% F1 | 01_AI_Detection |
| FR-05: Audio Detection | Audio spoof detection | audio_detector/spectra_aasist3.py | Spectra-AASIST3 ONNX | spectra-aasist3.onnx | Pre-trained | Published benchmarks | 03_Audio_Detection |
| FR-06: Fact Verification | Claim extraction | fact_check/claim_extractor.py | Groq LLM | — | — | Manual testing | 05_Fact_Checking |
| FR-06: Fact Verification | Web search | fact_check/web_searcher.py | SerpApi | — | — | Manual testing | 05_Fact_Checking |
| FR-06: Fact Verification | Claim verification | fact_check/verifier.py | Groq LLM | — | — | Manual testing | 05_Fact_Checking |
| FR-07: Results Display | Results page | results/page.tsx | React component | — | — | UI testing | 16_Frontend |
| FR-08: Explainability | Grad-CAM heatmaps | explainability.py | pytorch_grad_cam | DINOv2 ViT-S/14 backbone | 20-video diagnostic | Qualitative analysis | 06_Explainability |
| FR-09: Report Management | Save reports | main.py (/save-report) | SQLAlchemy ORM | — | PostgreSQL | Manual testing | 17_Database |
| FR-09: Report Management | Dashboard | dashboard/page.tsx | React + Recharts | — | — | UI testing | 16_Frontend |
| FR-10: Real-Time Progress | WebSocket streaming | live_events.py + main.py | FastAPI WebSocket | — | — | Manual testing | 15_Backend_API |
| FR-11: Authentication | Google OAuth PKCE and password login | AuthProvider.tsx + backend /auth/* routes | FastAPI + PostgreSQL | — | — | Manual testing | 16_Frontend |
| NFR-01: Performance | CPU inference | All detector code | PyTorch/ONNX Runtime | All models | — | Timing measurements | 19_Deployment |
| NFR-02: Accuracy | ≥85% F1 | training + evaluation | DINOv2 ViT-S/14 | best_model.pth | 1106 videos | 83.75% F1 (val 86.08%) | 13_Final_Evaluation |
| NFR-03: Reliability | Cleanup worker | cleanup_worker.py | asyncio background task | — | — | 20-min TTL verified | 15_Backend_API |
| NFR-04: Usability | Responsive UI | All page components | Tailwind CSS | — | — | Browser testing | 16_Frontend |
| NFR-05: Maintainability | Plugin architecture | base_detector.py + registry | ABC + register_detector | All detectors | — | Code review | 14_System_Architecture |

## 3. Verification Methods
- **Automated testing**: Not implemented (no test suite)
- **Manual testing**: Primary verification method
- **Metric evaluation**: Three-level gate protocol (val/test/external)
- **Code review**: Architecture and design pattern verification
- **Documentation review**: Cross-reference with implementation
