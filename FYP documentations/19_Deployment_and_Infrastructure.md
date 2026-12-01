# Deployment and Infrastructure

## 1. Overview
Baseera AI is deployed as a local development application. No production deployment infrastructure exists.

## 2. Deployment Architecture

### Local Development Setup
| Component | Run Command | Port |
|-----------|------------|------|
| Backend | `uvicorn app.main:app --host 0.0.0.0 --port 8000` | 8000 |
| Frontend | `npm run dev` (or `npm run start` for production build) | 3000 |
| Database | PostgreSQL server | 5432 |

### No Containerization
- ❌ No Dockerfile
- ❌ No docker-compose.yml
- ❌ No .dockerignore
- ❌ No Kubernetes configuration

### No CI/CD
- ❌ No GitHub Actions
- ❌ No automated testing pipeline
- ❌ No automated deployment

### No Reverse Proxy
- ❌ No nginx/Caddy/traefik
- ❌ No SSL/HTTPS configuration
- ❌ No domain configuration

## 3. Environment Configuration

### Backend (.env)
| Variable | Purpose |
|----------|---------|
| BASE_VIDEO_DIR | Working directory for analysis |
| MAX_DURATION_SECONDS | Video length limit (60s) |
| DEEPFAKE_MODEL_PATH | DINOv2 ViT-S/14 deepfake weights |
| AI_DETECTOR_CHECKPOINT_PATH | Logistic regression weights |
| AI_DETECTOR_HF_BASE_DIR | DINOv2 backbone weights |
| DEEPGRAM_API_KEY | Speech-to-text API |
| GROQ_API_KEY | LLM API |
| SERP_API_KEY | Web search API |
| YT_DLP_COOKIES_FROM_BROWSER | YouTube download bypass |

### Frontend (.env)
| Variable | Purpose |
|----------|---------|
| NEXT_PUBLIC_API_BASE_URL | Backend URL (http://127.0.0.1:8000) |
| NEXT_PUBLIC_API_BASE_URL | FastAPI origin used by the frontend |

## 4. Model Files
| Model | Path | Size |
|-------|------|------|
| Deepfake detector | backend/outputs/deepfake_detector/checkpoints/best_model.pth | 84.2 MB |
| AI detector backbone | backend/data/weights/dinov2-base/ | 330 MB |
| AI detector classifier | backend/outputs/ai_detector/checkpoints/classifier.pth | 15.1 KB |
| Audio detector | backend/data/weights/spectra_aasist3/spectra-aasist3.onnx | 1.22 GB |

## 5. External Dependencies
| Service | Purpose | API Required |
|---------|---------|-------------|
| Google OAuth 2.0 | Google sign-in | Yes (Google client credentials) |
| Deepgram | Speech-to-text | Yes (API key) |
| Groq LLM | LLM for fact-checking | Yes (API key) |
| SerpApi | Web search | Yes (API key) |
| yt-dlp | Video downloading | No (CLI tool) |
| FFmpeg | Audio extraction | No (CLI tool) |

## 6. Hardware Requirements
- **CPU**: Multi-core processor recommended (ONNX Runtime uses 4 threads)
- **RAM**: Minimum 8 GB (DINOv2 backbone + Spectra-AASIST3 = ~1.6 GB model loading)
- **Storage**: Minimum 5 GB for model weights + temporary video storage
- **GPU**: Not required (CPU-only inference)
- **Network**: Required for API calls (Deepgram, Groq, SerpApi) and video downloads

## 7. Build Process
```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm install
npm run dev  # development
npm run build && npm run start  # production
```
