# Baseera AI — Deepfake Detection and Explainability System

A full-stack web application for forensic analysis of social media videos. It uses deep learning models to detect visual deepfakes, AI-generated content, and audio manipulation, combined with an LLM-powered fact-verification pipeline that checks spoken claims against live web evidence. Users can submit videos via URL (YouTube, TikTok, Instagram, X/Twitter) or direct file upload and receive a detailed report with explainability heatmaps.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Technology Stack](#technology-stack)
4. [Architecture](#architecture)
5. [Prerequisites](#prerequisites)
6. [Getting Started](#getting-started)
   - [Clone the Repository](#1-clone-the-repository)
   - [Database Setup](#2-database-setup)
   - [Backend Setup](#3-backend-setup)
   - [Frontend Setup](#4-frontend-setup)
7. [Environment Variables](#environment-variables)
   - [Backend `.env`](#backend-env)
   - [Frontend `.env`](#frontend-env)
8. [How to Obtain API Keys & Credentials](#how-to-obtain-api-keys--credentials)
   - [Google OAuth 2.0 Credentials](#google-oauth-20-credentials)
   - [Groq API Key](#groq-api-key)
   - [Deepgram API Key](#deepgram-api-key)
   - [SerpApi Key](#serpapi-key)
9. [Running the Application](#running-the-application)
10. [Project Structure](#project-structure)
11. [How It Works](#how-it-works)
    - [Detection Pipeline](#detection-pipeline)
    - [Fact-Check Pipeline](#fact-check-pipeline)
    - [Verdict Logic](#verdict-logic)
12. [Database Schema](#database-schema)
13. [Model Weights](#model-weights)
14. [Troubleshooting](#troubleshooting)
15. [Contributors](#contributors)

---

## Project Overview

**Baseera AI** is a Final Year Project that implements a multi-layered forensic analysis system for video content. It combines computer vision, audio analysis, and large language models to provide comprehensive detection of manipulated or fabricated media.

The system performs three parallel analyses on submitted videos:

1. **Visual Deepfake Detection** — Examines face crops using a DINOv2 ViT-S/14 model trained to detect facial manipulation (face swapping, reenactment, etc.)
2. **AI-Generated Content Detection** — Uses a DINOv2 ViT-B/14 backbone with a logistic regression classifier to determine if the entire video was AI-generated
3. **Audio Deepfake Detection** — Analyzes audio waveform using a Spectra-AASIST3 ONNX model to detect synthetic or cloned speech

Additionally, a **5-stage fact-verification pipeline** transcribes the audio, extracts factual claims, searches the web for evidence, and uses an LLM to verify each claim.

Results are fused across all modules and presented to the user with Grad-CAM explainability heatmaps showing which facial regions triggered the detection.

---

## Key Features

- **Multi-Modal Detection** — Visual, audio, and AI-generated content analysis in a single submission
- **Fact Verification** — Automatic transcription, claim extraction, web search, and LLM-based verification
- **Explainability** — Grad-CAM heatmaps highlighting suspicious facial regions
- **Multi-Platform Support** — Analyze videos from YouTube, TikTok, Instagram, X/Twitter via URL, or upload directly
- **Real-Time Progress** — WebSocket-based streaming of analysis progress
- **User Authentication** — Google OAuth 2.0 (PKCE flow) and email/password registration
- **Dashboard** — Saved reports, daily analytics charts, report management (save/discard/delete)
- **PDF Export** — Generate downloadable PDF reports from analysis results
- **Review System** — Authenticated users can rate and review the system

---

## Technology Stack

### Backend

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| Web Framework | FastAPI (async) |
| ASGI Server | Uvicorn |
| ORM | SQLAlchemy (async) |
| Database Driver | asyncpg (PostgreSQL) |
| ML Framework | PyTorch |
| Vision Models | DINOv2 (ViT-S/14, ViT-B/14) via HuggingFace Transformers |
| Audio Model | Spectra-AASIST3 (ONNX Runtime) |
| Face Detection | MediaPipe BlazeFace, MTCNN (facenet-pytorch) |
| Explainability | Grad-CAM (pytorch_grad-cam) |
| Video Processing | OpenCV, SceneDetect, FFmpeg |
| Video Download | yt-dlp |
| HTTP Client | httpx |
| LLM Client | OpenAI SDK (Groq-compatible) |

### Frontend

| Component | Technology |
|---|---|
| Framework | Next.js 16 (App Router) |
| Language | TypeScript |
| UI Library | React 19 |
| Styling | Tailwind CSS v4 |
| Animations | Framer Motion |
| Charts | Recharts |
| PDF Generation | React PDF Renderer |
| Icons | Lucide React |

### Database

| Component | Technology |
|---|---|
| RDBMS | PostgreSQL |
| ORM | SQLAlchemy (async mode) |
| Driver | asyncpg |

---

## Architecture

The system follows a client-server architecture:

```
┌─────────────┐     HTTP/WebSocket     ┌──────────────────┐     async     ┌────────────┐
│   Frontend  │ ◄─────────────────────► │   FastAPI Backend │ ◄──────────► │ PostgreSQL │
│  (Next.js)  │                         │    (Python)       │              │            │
│  Port 3000  │                         │    Port 8000      │              │  Port 5432 │
└─────────────┘                         └──────────────────┘              └────────────┘
                                               │
                          ┌────────────────────┼────────────────────┐
                          ▼                    ▼                    ▼
                   ┌──────────┐        ┌──────────┐        ┌──────────┐
                   │ Deepgram │        │   Groq   │        │ SerpApi  │
                   │   (STT)  │        │  (LLM)   │        │ (Search) │
                   └──────────┘        └──────────┘        └──────────┘
```

---

## Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.11** — [python.org](https://www.python.org/downloads/)
- **Node.js 18+** and **npm** — [nodejs.org](https://nodejs.org/)
- **PostgreSQL 14+** — [postgresql.org](https://www.postgresql.org/download/)
- **FFmpeg** — Must be installed and available in your system PATH
  - Windows: `winget install FFmpeg` or download from [ffmpeg.org](https://ffmpeg.org/download.html)
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`
- **Git** — [git-scm.com](https://git-scm.com/)
- **Hardware**: Minimum 8 GB RAM (models use ~1.6 GB). GPU is optional (CPU inference supported).

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/your-repo/Baseera-AI.git
cd Baseera-AI
```

### 2. Database Setup

1. Ensure PostgreSQL is running on port `5432`
2. Create the database:

```sql
CREATE DATABASE baseera;
```

The application auto-creates all tables on startup, so no manual migration is needed.

### 3. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Create your .env file (see Environment Variables section below)
copy .env.example .env         # Windows
# cp .env.example .env         # macOS/Linux
# Then edit .env with your API keys
```

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create your .env file (see Environment Variables section below)
copy .env.example .env         # Windows
# cp .env.example .env         # macOS/Linux
# Then edit .env with your values
```

---

## Environment Variables

### Backend `.env`

Create a `.env` file in the `backend/` directory with the following variables:

```env
# ── Application ──────────────────────────────────────────────
BASE_VIDEO_DIR=data/uploads
MAX_DURATION_SECONDS=60

# ── Database ─────────────────────────────────────────────────
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/baseera

# ── Google OAuth 2.0 ────────────────────────────────────────
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-your-client-secret
GOOGLE_PROJECT_ID=your-google-cloud-project-id
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback

# ── Session Security ────────────────────────────────────────
SESSION_SECRET=generate-a-random-64-char-string

# ── CORS ─────────────────────────────────────────────────────
FRONTEND_ORIGIN=http://localhost:3000
CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]

# ── Deepfake Detection Models ────────────────────────────────
DEEPFAKE_MODEL_PATH=outputs/deepfake_detector/checkpoints/best_model.pth
AI_DETECTOR_CHECKPOINT_PATH=outputs/ai_detector/checkpoints/classifier.pth
AI_DETECTOR_HF_BASE_DIR=data/weights/dinov2-base

# ── Face Detection Settings ──────────────────────────────────
PRIMARY_FACE_DETECTOR=blazeface
FALLBACK_FACE_DETECTOR=mtcnn
MTCNN_FAST_MODE=1
MTCNN_MIN_FACE_SIZE=56
MTCNN_FACTOR=0.709
MTCNN_KEEP_ALL=0
MTCNN_USE_LANDMARKS=1
MTCNN_MAX_DETECT_HEIGHT=320
MTCNN_DETECT_EVERY_N=1

# ── Frame Sampling ──────────────────────────────────────────
USE_SCENE_DETECT=0
INITIAL_FRAME_SAMPLE_SIZE=12
FRAME_SAMPLE_SIZES=12,24

# ── Video Download (yt-dlp) ────────────────────────────────
YT_DLP_COOKIES_FROM_BROWSER=firefox

# ── Deepgram (Speech-to-Text) ──────────────────────────────
DEEPGRAM_API_KEY=your-deepgram-api-key
DEEPGRAM_MODEL=nova-3

# ── Groq (LLM) ──────────────────────────────────────────────
GROQ_API_KEY=gsk_your-groq-api-key
GROQ_MODEL=qwen/qwen3.8-27b

# ── SerpApi (Web Search) ────────────────────────────────────
SERP_API_KEY=your-serpapi-key

# ── Fact-Check Settings ──────────────────────────────────────
FACT_CHECK_MAX_CLAIMS=8
FACT_CHECK_TOP_RESULTS=5
FACT_CHECK_REQUEST_TIMEOUT=120.0
FACT_CHECK_TRANSCRIPT_MAX_CHARS=8000

# ── Notable Content Verification ─────────────────────────────
NOTABLE_CONTENT_ENABLED=True
NOTABLE_CONTENT_MAX_ITEMS=10
NOTABLE_CONTENT_SEARCH_RESULTS=5
```

### Frontend `.env`

Create a `.env` file in the `frontend/` directory with the following variables:

```env
# Backend API URL (must match the backend's host and port)
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000

# Google OAuth Client ID (same value as in the backend .env — this is public/safe for the browser)
NEXT_PUBLIC_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
```

---

## How to Obtain API Keys & Credentials

### Google OAuth 2.0 Credentials

Google OAuth is used for the "Sign in with Google" feature. You need a **Client ID** and **Client Secret**.

**Steps:**

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Navigate to **APIs & Services → Credentials**
4. Click **Create Credentials → OAuth client ID**
5. If prompted, configure the **OAuth consent screen** first:
   - Choose **External** user type
   - Fill in the app name (e.g., "Baseera AI")
   - Add your email as developer contact
   - Save and continue through the scopes and test users steps
6. Back in **Create OAuth client ID**:
   - Select **Web application** as the application type
   - Give it a name (e.g., "Baseera AI Web Client")
   - Under **Authorized redirect URIs**, add:
     ```
     http://127.0.0.1:8000/auth/google/callback
     ```
     For production, also add your deployed backend URL.
7. Click **Create**
8. Copy the **Client ID** and **Client Secret**
9. The **Project ID** is visible on the Google Cloud Console dashboard (e.g., `gen-lang-client-xxxxxxx`)

**Where these are used:**
- `GOOGLE_CLIENT_ID` → Backend and Frontend `.env`
- `GOOGLE_CLIENT_SECRET` → Backend `.env` only (never expose to the browser)
- `GOOGLE_PROJECT_ID` → Backend `.env`

---

### Groq API Key

Groq provides the LLM used for claim extraction and fact verification. The default model is `qwen/qwen3.8-27b`.

**Steps:**

1. Go to [console.groq.com](https://console.groq.com/)
2. Sign up or log in with your account
3. Navigate to **API Keys** in the left sidebar
4. Click **Create API Key**
5. Give it a name (e.g., "Baseera AI") and click **Submit**
6. Copy the API key immediately (it starts with `gsk_` and is only shown once)
7. The free tier provides generous limits for development use

**Where this is used:**
- `GROQ_API_KEY` → Backend `.env`
- `GROQ_MODEL` → Backend `.env` (default: `qwen/qwen3.8-27b`)

---

### Deepgram API Key

Deepgram provides speech-to-text transcription used in the fact-check pipeline.

**Steps:**

1. Go to [console.deepgram.com](https://console.deepgram.com/)
2. Sign up for an account (free tier available)
3. Navigate to **API Keys** in the dashboard
4. Your default API key will be displayed — click to copy it
5. Alternatively, click **Create a new API key** to generate a scoped key
6. The free tier includes $200 in credits

**Where this is used:**
- `DEEPGRAM_API_KEY` → Backend `.env`
- `DEEPGRAM_MODEL` → Backend `.env` (default: `nova-3`)

---

### SerpApi Key

SerpApi provides Google search results used to retrieve evidence for fact-checking claims.

**Steps:**

1. Go to [serpapi.com](https://serpapi.com/)
2. Sign up for an account
3. Navigate to **Dashboard → API Key** (or **Settings → API Key**)
4. Copy your API key
5. The free tier provides 100 searches per month

**Where this is used:**
- `SERP_API_KEY` → Backend `.env`

---

### Session Secret

The session secret is used to HMAC-sign session cookies. It should be a random, unpredictable string.

**Generate one using:**

```bash
# Python
python -c "import secrets; print(secrets.token_hex(32))"

# Node.js
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
```

**Where this is used:**
- `SESSION_SECRET` → Backend `.env`

---

## Running the Application

### Start the Backend

```bash
cd backend
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The backend will:
1. Connect to PostgreSQL and auto-create tables
2. Preload ML models (this may take a minute on first run)
3. Start the background cleanup worker
4. Listen on `http://127.0.0.1:8000`

### Start the Frontend

In a separate terminal:

```bash
cd frontend
npm run dev
```

The frontend will start on `http://localhost:3000`.

### Access the Application

Open your browser and navigate to:

```
http://localhost:3000
```

---

## Project Structure

```
Baseera-AI/
├── backend/
│   ├── .env                          # Backend environment variables (create from template above)
│   ├── requirements.txt              # Python dependencies
│   ├── app/
│   │   ├── main.py                   # FastAPI application entrypoint
│   │   ├── core/
│   │   │   ├── config.py             # Settings and environment variable loading
│   │   │   ├── database.py           # SQLAlchemy async engine and session
│   │   │   ├── models.py             # ORM models (User, Job, SavedReport, Review)
│   │   │   └── cleanup_worker.py     # Background task: auto-discards stale jobs
│   │   ├── detection_pipeline/
│   │   │   ├── config.py             # ML pipeline constants and thresholds
│   │   │   ├── inference.py          # Main detection orchestrator
│   │   │   ├── model.py              # DINOv2 ViT-S/14 deepfake model architecture
│   │   │   ├── dinov2_vit.py         # DINOv2 ViT model definitions
│   │   │   ├── preprocess.py         # Video frame extraction, face detection
│   │   │   └── explainability.py     # Grad-CAM heatmap generation
│   │   ├── services/
│   │   │   ├── base_detector.py      # Abstract BaseDetector interface
│   │   │   ├── live_events.py        # WebSocket pub/sub for progress streaming
│   │   │   ├── deepfake_detector/
│   │   │   │   └── detector.py       # DINOv2 ViT-S/14 face-crop deepfake detector
│   │   │   ├── ai_generated_detector/
│   │   │   │   └── detector.py       # DINOv2 ViT-B/14 + logistic regression AI detector
│   │   │   ├── audio_detector/
│   │   │   │   └── spectra_aasist3.py  # Spectra-AASIST3 ONNX audio deepfake detector
│   │   │   └── fact_check/
│   │   │       ├── pipeline.py       # 5-stage fact-check orchestrator
│   │   │       ├── deepgram_transcriber.py  # Speech-to-text via Deepgram
│   │   │       ├── claim_extractor.py       # Claim extraction via Groq LLM
│   │   │       ├── web_searcher.py          # Evidence retrieval via SerpApi
│   │   │       ├── verifier.py              # Claim verification via Groq LLM
│   │   │       ├── notable_content_verifier.py  # Religious quotes, poetry, etc.
│   │   │       ├── llm_client.py            # Shared async Groq LLM client
│   │   │       └── schemas.py               # Pydantic models for fact-check output
│   │   └── utils/
│   │       ├── downloader.py         # yt-dlp video download
│   │       ├── security.py           # PBKDF2 password hashing
│   │       └── profanity.py          # Profanity filter for reviews
│   ├── data/
│   │   ├── weights/
│   │   │   ├── dinov2-base/          # DINOv2 ViT-B/14 backbone weights
│   │   │   └── spectra_aasist3/
│   │   │       └── spectra-aasist3.onnx  # Audio detection model
│   │   └── uploads/                  # Runtime: video uploads and analysis artifacts
│   └── outputs/
│       ├── deepfake_detector/
│       │   └── checkpoints/best_model.pth   # Trained deepfake model
│       └── ai_detector/
│           └── checkpoints/classifier.pth   # Logistic regression classifier
│
├── frontend/
│   ├── .env                          # Frontend environment variables
│   ├── package.json                  # Node.js dependencies and scripts
│   ├── src/
│   │   ├── app/                      # Next.js App Router pages
│   │   │   ├── layout.tsx            # Root layout
│   │   │   ├── page.tsx              # Landing page
│   │   │   ├── analyze/page.tsx      # Analysis page (URL + file upload)
│   │   │   ├── results/page.tsx      # Results display with PDF export
│   │   │   ├── login/page.tsx        # Login page
│   │   │   ├── signup/page.tsx       # Signup page
│   │   │   ├── dashboard/            # Dashboard pages
│   │   │   ├── how-it-works/page.tsx
│   │   │   ├── contact/page.tsx
│   │   │   ├── security/page.tsx
│   │   │   ├── privacy/page.tsx
│   │   │   ├── terms/page.tsx
│   │   │   └── cookies/page.tsx
│   │   ├── components/               # React components
│   │   ├── lib/
│   │   │   └── api.ts                # API client with Bearer token injection
│   │   └── styles/
│   │       └── globals.css
│   └── public/
│       └── fonts/                    # Sofia Pro font family
│
└── FYP documentations/               # Detailed project documentation (24 files)
```

---

## How It Works

### Detection Pipeline

When a user submits a video, the following steps occur:

1. **Video Acquisition** — If a URL is provided, `yt-dlp` downloads the video. If a file is uploaded, it is saved directly.
2. **Preprocessing** — OpenCV extracts video frames. SceneDetect optionally identifies scene changes. Frames are sampled at configurable intervals.
3. **Face Detection** — MediaPipe BlazeFace (primary) or MTCNN (fallback) detects and crops faces from each sampled frame.
4. **Visual Deepfake Detection** — The DINOv2 ViT-S/14 model evaluates each face crop through a three-level gate (face detection, quality filtering, scoring). Suspicious frames generate Grad-CAM heatmaps.
5. **AI-Generated Detection** — The DINOv2 ViT-B/14 backbone extracts full-frame features, which a logistic regression classifier evaluates.
6. **Audio Analysis** — FFmpeg extracts audio from the video. The Spectra-AASIST3 ONNX model performs windowed scoring of the audio waveform.
7. **Cross-Modal Fusion** — Results from visual (80%) and audio (20%) modules are combined into a final detection score.
8. **Fact Verification** — The audio is transcribed, claims are extracted, searched, and verified against web evidence.
9. **Results** — The final verdict, scores, heatmaps, and fact-check results are returned to the frontend via WebSocket streaming.

### Fact-Check Pipeline

The fact-check pipeline runs in 5 stages:

| Stage | Service | Description |
|---|---|---|
| 1. Transcription | Deepgram Nova-3 | Converts video audio to text with word-level timestamps |
| 2. Claim Extraction | Groq LLM (Qwen 3.8-27B) | Identifies factual claims from the transcript |
| 3. Evidence Retrieval | SerpApi (Google Search) | Searches the web for evidence supporting/refuting each claim |
| 4. Verification | Groq LLM (Qwen 3.8-27B) | Compares claims against retrieved evidence |
| 5. Verdict | Local computation | Computes overall fact-check verdict |

### Verdict Logic

The system produces one of the following verdicts:

| Verdict | Meaning |
|---|---|
| **Likely Manipulated** | Strong evidence of deepfake facial manipulation |
| **Likely Authentic** | No manipulation detected with high confidence |
| **AI-Generated Content** | Entire video appears to be AI-generated |
| **Review Needed** | Low confidence, conflicting signals, or insufficient data |
| **Low Quality / Inconclusive** | Input quality too poor for reliable analysis |

---

## Database Schema

The application uses 4 tables (auto-created on startup):

### `users`
| Column | Type | Notes |
|---|---|---|
| `id` | Integer (PK) | Auto-increment |
| `uid` | String (unique, indexed) | User identifier |
| `email` | String (unique, indexed) | Email address |
| `password_hash` | Text (nullable) | Null for Google OAuth users |
| `name` | String (nullable) | Display name |
| `picture` | Text (nullable) | Profile picture URL |
| `provider` | String | `"password"` or `"google"` |
| `google_id` | String (unique, nullable) | Google OAuth ID |
| `created_at` | DateTime | Registration timestamp |

### `jobs`
| Column | Type | Notes |
|---|---|---|
| `job_id` | String (PK) | UUID job identifier |
| `user_id` | String (indexed, nullable) | Owner's user ID |
| `status` | String | `processing` / `completed` / `saved` / `discarded` |
| `created_at` | DateTime | Creation timestamp |

### `saved_reports`
| Column | Type | Notes |
|---|---|---|
| `id` | Integer (PK) | Auto-increment |
| `user_id` | String (indexed, nullable) | Owner's user ID |
| `job_id` | String (unique, indexed) | Links to job |
| `video_url` | Text (nullable) | Original video URL |
| `overall_score` | Float | Detection score |
| `module_scores` | JSON | Per-module scores |
| `module_explanations` | JSON | Explanations text |
| `fusion_flags` | JSON (nullable) | Detection flags |
| `verdict` | String (nullable) | Raw verdict |
| `user_readable_verdict` | String (nullable) | Human-readable verdict |
| `confidence_level` | String (nullable) | High / Medium / Low |
| `thumbnail_url` | Text (nullable) | Video thumbnail |
| `audio_analysis` | JSON (nullable) | Audio analysis data |
| `created_at` | DateTime | Creation timestamp |

### `reviews`
| Column | Type | Notes |
|---|---|---|
| `id` | Integer (PK) | Auto-increment |
| `user_id` | String (indexed, nullable) | Reviewer's user ID |
| `email` | String (nullable) | Reviewer email |
| `name` | String (nullable) | Reviewer name |
| `rating` | Integer | 1–5 star rating |
| `comment` | Text | Review text |
| `created_at` | DateTime | Creation timestamp |

---

## Model Weights

The following pre-trained model weights are required and should be present in the repository:

| Model | Path | Size | Purpose |
|---|---|---|---|
| DINOv2 ViT-S/14 | `backend/outputs/deepfake_detector/checkpoints/best_model.pth` | ~84 MB | Visual deepfake detection |
| Logistic Regression | `backend/outputs/ai_detector/checkpoints/classifier.pth` | ~15 KB | AI-generated content detection |
| DINOv2 ViT-B/14 | `backend/data/weights/dinov2-base/` | ~330 MB | Shared vision backbone |
| Spectra-AASIST3 | `backend/data/weights/spectra_aasist3/spectra-aasist3.onnx` | ~1.22 GB | Audio deepfake detection |

---

## Troubleshooting

### FFmpeg not found
Ensure FFmpeg is installed and in your system PATH. Verify with:
```bash
ffmpeg -version
```

### yt-dlp cookie extraction fails
Close the browser specified in `YT_DLP_COOKIES_FROM_BROWSER` (default: Firefox) before running analysis. yt-dlp needs exclusive access to extract cookies.

### Database connection errors
- Verify PostgreSQL is running: `pg_isready -h localhost -p 5432`
- Check your `DATABASE_URL` in `backend/.env` matches your PostgreSQL credentials
- Ensure the `baseera` database exists

### Models fail to load
- Verify all model weight files exist at the paths specified in `.env`
- On first run, the HuggingFace DINOv2 backbone may need to download — ensure internet connectivity

### Port conflicts
- Backend default: port `8000`
- Frontend default: port `3000`
- PostgreSQL default: port `5432`
- Change ports in `.env` files or command-line arguments if these are in use

### Out of memory
- The audio model alone uses ~1.2 GB of RAM
- Close other applications if you have less than 8 GB of available RAM
- The system automatically falls back to CPU if CUDA is unavailable

---

## Contributors

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Set up the development environment following the [Getting Started](#getting-started) section
4. Obtain all required API keys following the [How to Obtain API Keys & Credentials](#how-to-obtain-api-keys--credentials) section
5. Make your changes
6. Test locally with both backend and frontend running
7. Submit a pull request with a clear description of changes

---

## License

This project is for academic purposes (Final Year Project). Contact the maintainers for licensing information.
