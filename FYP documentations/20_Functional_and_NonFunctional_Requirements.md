# Functional and Non-Functional Requirements

## 1. Functional Requirements

### FR-01: Media Input
- User can paste a video URL (YouTube, TikTok, Instagram, direct link)
- User can upload a video file (mp4, webm, mov, mkv, avi)
- System validates file type and duration (≤60s)

### FR-02: Analysis Type Selection
- User can select: Overall, Visual, Audio, Fact Check analysis
- Default: Overall (runs all applicable modules)

### FR-03: Visual Deepfake Detection
- System detects face-swap/manipulation deepfakes
- Analyzes face crops from temporally sampled frames
- Returns: prediction (Fake/Real/Uncertain), confidence, per-frame scores

### FR-04: AI-Generated Content Detection
- System detects AI-generated video content
- Analyzes full-frame images (not face crops)
- Returns: prediction (AI-Generated/Human), confidence

### FR-05: Audio Deepfake Detection
- System detects manipulated/synthesized speech
- Analyzes audio track from video
- Returns: prediction (Authentic/Manipulated/Uncertain), confidence

### FR-06: Fact Verification
- System transcribes spoken content
- Extracts factual claims
- Searches web for evidence
- Verifies claims against evidence
- Returns: verdicts per claim (SUPPORTED/REFUTED/MIXED/UNVERIFIABLE)

### FR-07: Results Display
- System displays overall assessment with verdict
- Shows module-by-module breakdown
- Displays Grad-CAM heatmaps and keyframe images
- Shows fact-check results with evidence links
- Provides PDF download

### FR-08: Explainability
- System generates Grad-CAM heatmaps for visual detection
- Shows which image regions influenced the prediction
- Displays keyframe images alongside heatmaps

### FR-09: Report Management
- User can save analysis reports to database
- User can view saved reports in dashboard
- User can delete saved reports
- User can download PDF reports

### FR-10: Real-Time Progress
- System streams analysis progress via WebSocket
- Shows current stage, percentage, elapsed time
- Displays thumbnail preview during processing

### FR-11: User Authentication
- User can sign up with email/password
- User can log in with email/password
- User can authenticate via Google OAuth
- User reports are isolated by user ID

## 2. Non-Functional Requirements

### NFR-01: Performance
- Video analysis completes within 60 seconds for 60s videos
- WebSocket progress updates at ≤1 second intervals
- Frontend page load < 3 seconds

### NFR-02: Accuracy
- Deepfake detection: ≥85% F1 on internal test set
- AI detection: ≥90% F1 on internal test set
- Balanced precision/recall (no class heavily favored)

### NFR-03: Reliability
- Graceful error handling for all failure modes
- Cleanup of temporary files after processing
- Database persistence for saved reports
- Automatic job cleanup (20-min TTL)

### NFR-04: Usability
- Intuitive UI with clear navigation
- Real-time feedback during processing
- Mobile-responsive design
- Clear error messages

### NFR-05: Maintainability
- Plugin-based detector architecture
- Configuration via environment variables
- Separated frontend/backend codebases
- Type-safe TypeScript codebase

### NFR-06: Compatibility
- Works on Windows, macOS, Linux (backend)
- Modern browsers (Chrome, Firefox, Safari, Edge)
- No GPU required (CPU-only inference)

### NFR-07: Scalability
- Current: Single-user local development
- Limitation: No concurrent user handling
- Limitation: No horizontal scaling
- Limitation: Single PostgreSQL instance

### NFR-08: Security
- CORS restricted to frontend origin
- Input validation on all endpoints
- Temporary file cleanup
- User data isolation
