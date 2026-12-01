# Functional and Non-Functional Requirements

## 1. Functional Requirements

Functional requirements specify the behaviors and functions Baseera AI provides to support its users and system objectives. They are organized into eight categories. The FR identifiers are retained for traceability.

### `1.0.1 User Authentication and Management`

- **FR-11:** Users can register and log in with email and password.
- **FR-11:** Users can authenticate with Google OAuth.
- **FR-11:** The system associates saved reports with the authenticated user and isolates reports by user ID.

### `1.0.2 Media Input and Validation`

- **FR-01:** Users can submit a video URL from supported sources, including YouTube, TikTok, Instagram, and direct links.
- **FR-01:** Users can upload video files in MP4, WebM, MOV, MKV, and AVI formats.
- **FR-01:** The system validates the uploaded file type and enforces the 60-second duration limit.

### `1.0.3 Analysis Configuration`

- **FR-02:** Users can choose Overall, Visual, Audio, or Fact Check analysis.
- **FR-02:** Overall analysis is selected by default and runs the applicable analysis modules.

### `1.0.4 Visual and Audio Detection`

- **FR-03:** The system detects face-swap and other visual deepfake manipulation using face crops from temporally sampled frames.
- **FR-03:** The system reports a Fake, Real, or Uncertain prediction, confidence, and per-frame scores for deepfake detection.
- **FR-04:** The system detects AI-generated video content using full-frame images rather than face crops.
- **FR-04:** The system reports an AI-Generated or Human prediction and confidence for AI-generated content detection.
- **FR-05:** The system analyzes the video's audio track for manipulated or synthesized speech.
- **FR-05:** The system reports an Authentic, Manipulated, or Uncertain prediction and confidence for audio analysis.

### `1.0.5 Fact Verification`

- **FR-06:** The system transcribes spoken content and extracts factual claims.
- **FR-06:** The system searches the web for evidence and verifies claims against the evidence.
- **FR-06:** The system reports a verdict for each claim: SUPPORTED, REFUTED, MIXED, or UNVERIFIABLE.

### `1.0.6 Explainability`

- **FR-08:** The system generates Grad-CAM heatmaps for visual detection.
- **FR-08:** The system presents keyframes alongside heatmaps to show image regions that influenced a visual prediction.

### `1.0.7 Results and Report Management`

- **FR-07:** The system displays an overall assessment and verdict with a module-by-module breakdown.
- **FR-07:** The system displays explainability visualizations and fact-check results with evidence links.
- **FR-09:** Users can save analysis reports, view saved reports in the dashboard, and delete saved reports.
- **FR-07 / FR-09:** Users can download analysis reports as PDFs.

### `1.0.8 Real-Time Analysis Progress`

- **FR-10:** The system streams analysis progress through a WebSocket connection.
- **FR-10:** The interface displays the current analysis stage, completion percentage, elapsed time, and a thumbnail preview while processing.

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
