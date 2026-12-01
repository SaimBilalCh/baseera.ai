# Security and Privacy

## 1. Implemented Security Measures

### 1.1 Uploaded Media Handling
- Videos stored temporarily in `data/uploads/{job_id}/`
- Automatic cleanup after 20 minutes (background worker)
- Only saved reports persist in database
- Job lifecycle: processing → completed → saved/discarded

### 1.2 Input Validation
- Pydantic models validate all API inputs
- Video duration limit: 60 seconds
- File type validation (mp4, webm, mov, mkv, avi)
- URL validation for video downloads

### 1.3 CORS Configuration
- Restricted to `http://localhost:3000` and `http://127.0.0.1:3000`
- Prevents cross-origin requests from unauthorized origins

### 1.4 Cancellation Safety
- Two cancellation vectors: by job ID and by URL
- Checked at every pipeline stage
- Returns HTTP 499 for cancelled requests

## 2. Not Implemented (Future Improvements)

### 2.1 Authentication
- ⚠️ Authentication is implemented by FastAPI session bearer/cookie helpers, but protected report routes also rely on application/user-id handling
- No JWT validation on API endpoints
- Any client can call any endpoint

### 2.2 Rate Limiting
- ❌ No rate limiting on API endpoints
- Susceptible to abuse

### 2.3 Data Encryption
- ❌ No encryption at rest for uploaded videos
- ❌ No encryption in transit (no HTTPS in local dev)

### 2.4 Malicious File Protection
- ⚠️ Basic file type validation only
- No deep content inspection
- No sandboxed processing environment

## 3. Privacy Considerations
- Uploaded videos are temporary (20-min TTL)
- Password and Google users are stored in the PostgreSQL `users` table
- User IDs are application UUIDs or Google subject identifiers and are used for report isolation
- No video content is shared with external services except:
  - Deepgram API (audio transcription)
  - Groq API (claim extraction/verification)
  - SerpApi (web search for fact-checking)

## 4. External API Data Transfer
- Audio data sent to Deepgram for transcription
- Transcribed text sent to Groq for claim extraction
- Search queries sent to SerpApi
- Search results sent to Groq for verification
- All external API calls use HTTPS
