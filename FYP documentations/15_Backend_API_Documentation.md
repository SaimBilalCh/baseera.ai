# Backend API Documentation

## 1. Overview
FastAPI-based REST API with WebSocket support for real-time progress streaming.

## 2. API Endpoints

### POST /analyze
Submit a video URL for analysis.

**Request:**
```json
{
  "url": "string (required)",
  "user_id": "string (optional)",
  "analyses": ["overall"]
}
```
The `analyses` field accepts the following values: `["overall"]`, `["visual"]`, `["audio"]`, or `["fact_check"]`.

**Response:** `AnalysisReport` JSON containing `job_id`, timestamp, scores, verdicts, modules, metadata, and optional fact-check fields.

### POST /analyze-upload
Upload a video file for analysis.

**Request:** multipart/form-data
- `file`: Video file (mp4, webm, mov, mkv, avi)
- `upload_key`: Unique key for progress tracking
- `analyses`: JSON array of analysis types
- `user_id`: Optional user identifier

**Response:** Same as /analyze

### WS /ws/progress?progress_key=...
WebSocket endpoint for real-time progress streaming.

**Events:**
```json
{"type": "progress", "progress": 45, "currentStep": "Visual detection...", "elapsed_seconds": 12}
{"type": "audio_state", "state": "running"}
{"type": "audio_result", "module": {...}, "bonafide": 0.85, "spoof": 0.15, "confident": true}
```

### POST /save-report
Save analysis report to database.

**Request:**
```json
{
  "job_id": "string (required)",
  "user_id": "string (optional)"
}
```

### GET /saved-reports
List saved reports. Optional `user_id` query parameter.

### GET /saved/{job_id}
Get a specific saved report.

### DELETE /saved/{job_id}
Delete a saved report and associated job.

### GET /analytics/daily
Get daily report count aggregation. Optional `user_id` query parameter.

### POST /analyze/cancel
Cancel a running analysis.

**Request:**
```json
{
  "job_id": "string (optional)",
  "url": "string (optional)"
}
```

### GET /health
System health check — returns status of all loaded detectors.

## 3. Processing Stages
1. **Stage 1/3** (8-18%): Video fetch, preprocessing, metadata, thumbnail
2. **Stage 2/3** (20%): Visual detection models
3. **Stage 3/4** or **3/3** (45-92%): Fact verification (if requested)
4. **Stage 4/4** or **3/3** (80-100%): Report generation

## 4. Error Handling
- HTTP 400: Invalid input
- HTTP 404: Resource not found
- HTTP 499: Request cancelled by user
- HTTP 500: Internal server error
- Platform-specific download errors (Instagram auth, YouTube bot detection, TikTok rate limit)

## 5. File Upload Handling
- Temporary storage in `data/uploads/{job_id}/`
- Background cleanup worker removes stale uploads (20-min TTL)
- Videos processed in place, then cleaned up

## 6. Security Considerations
- CORS restricted to localhost:3000
- Session authentication implemented by signed bearer/cookie values and database-backed users
- Input validation via Pydantic models
- Max video duration: 60 seconds
