# System Architecture

## 1. Overview
Baseera AI is a multimodal forensic analysis platform that detects deepfakes, AI-generated content, audio manipulation, and verifies factual claims in social-media videos. It follows a two-tier client-server architecture with a plugin-based detection system.

## 2. High-Level Architecture

```
[Frontend: Next.js 16] ←→ [Backend: FastAPI] ←→ [PostgreSQL Database]
                              ↓
                    [Detection Pipeline]
                    ├── Deepfake Detector (DINOv2 ViT-S/14)
                    ├── AI-Generated Detector (DINOv2 + LogReg)
                    ├── Audio Detector (Spectra-AASIST3 ONNX)
                    ├── Fact-Check Pipeline (Deepgram + Groq LLM + SerpApi)
                    └── Explainability (Grad-CAM)
```

## 3. Technology Stack

### Frontend
| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | Next.js (App Router) | 16.2.4 |
| Language | TypeScript | 5.x |
| UI Library | React | 19.2.3 |
| Styling | Tailwind CSS v4 | 4.x |
| Authentication | Firebase Auth | 12.12.0 |
| Charts | Recharts | 2.15.4 |
| PDF Generation | @react-pdf/renderer | 4.9.0 |
| Notifications | Sonner | 2.0.7 |
| Icons | Lucide React | 0.563.0 |
| Font | Sofia Pro (local OTF) | — |

### Backend
| Component | Technology |
|-----------|-----------|
| Web Framework | FastAPI + Uvicorn |
| Language | Python 3.x |
| ML Framework | PyTorch + torchvision |
| Face Detection | MediaPipe (BlazeFace) + facenet-pytorch (MTCNN) |
| Scene Detection | PySceneDetect |
| Explainability | pytorch_grad_cam |
| Video Download | yt-dlp |
| Audio Processing | FFmpeg, ONNX Runtime |
| LLM | Groq LLM (qwen/qwen3.8-27b) |
| Web Search | SerpApi |
| Database ORM | SQLAlchemy 2.0 (async) |
| Database Driver | asyncpg |
| Image Processing | OpenCV, NumPy, SciPy, Pillow |

### Infrastructure
| Component | Technology |
|-----------|-----------|
| Database | PostgreSQL (localhost:5432/baseera) |
| Real-time | WebSocket (FastAPI native) |
| Background Tasks | asyncio (in-process cleanup worker) |
| Authentication | Firebase Auth (Google + email/password) |

## 4. Architecture Patterns

### 4.1 Plugin-Based Detector Registry
- All detectors implement `BaseDetector` abstract class
- Registered via `register_detector()` at import time
- Detectors: `deepfake`, `ai_generated`, `audio_spectra`
- New detectors can be added by implementing the interface

### 4.2 Async Processing Pipeline
- Visual detectors run in parallel via `asyncio.gather` + `asyncio.to_thread`
- Audio detector runs as decoupled background `asyncio.Task`
- WebSocket streams progress in real-time

### 4.3 Cross-Model Fusion
- AI detector validates deepfake detector predictions
- Audio-visual score blending (80/20 weight)
- Environmental integrity and pose analysis

## 5. Data Flow
1. User submits URL or file via frontend
2. Backend downloads/saves video
3. Adaptive frame sampling extracts frames
4. Face detection + tracking produces face crops
5. Parallel inference: deepfake + AI + audio detectors
6. Cross-model fusion produces overall verdict
7. Grad-CAM generates explainability heatmaps
8. Report JSON assembled and returned
9. Frontend displays results with explanations

## 6. Key Design Decisions
- **CPU-only inference**: No GPU required for deployment
- **Plugin architecture**: Easy to add new detectors
- **Async processing**: Responsive user experience
- **WebSocket streaming**: Real-time progress updates
- **Client-side data passing**: localStorage for report transfer between pages
