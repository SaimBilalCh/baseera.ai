from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import torch
import os

class Settings(BaseSettings):
    # Global Settings
    BASE_VIDEO_DIR: str = "data/uploads"
    MAX_DURATION_SECONDS: int = 60
    DATABASE_URL: str = "postgresql+asyncpg://postgres:saim123@localhost:5432/baseera"

    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Model paths (relative to backend/)
    DEEPFAKE_MODEL_PATH: str = "outputs/deepfake_detector/checkpoints/best_model.pth"
    AI_DETECTOR_CHECKPOINT_PATH: str = "outputs/ai_detector/checkpoints/classifier.pth"
    AI_DETECTOR_HF_BASE_DIR: str = "data/weights/dinov2-base"

    # External API credentials (server-side only; never sent to the frontend)
    DEEPGRAM_API_KEY: str = ""
    SERP_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # Fact Verification tuning
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    DEEPGRAM_MODEL: str = "nova-3"
    FACT_CHECK_MAX_CLAIMS: int = 8
    FACT_CHECK_TOP_RESULTS: int = 5
    FACT_CHECK_REQUEST_TIMEOUT: float = 120.0
    # Output token cap per LLM call. Free-tier Groq models cap at ~1000 output
    # tokens/minute; keep every request under it or Groq rejects with 429.
    GROQ_MAX_OUTPUT_TOKENS: int = 900
    # Extraction sends only a rolling excerpt of the transcript to the LLM so
    # latency does not scale with full transcript length (input-token bound).
    FACT_CHECK_TRANSCRIPT_MAX_CHARS: int = 8000

    # Notable content (non-claim but important) tuning
    NOTABLE_CONTENT_ENABLED: bool = True
    NOTABLE_CONTENT_MAX_ITEMS: int = 10
    NOTABLE_CONTENT_SEARCH_RESULTS: int = 5

    # Google OAuth (server-side only; never sent to the frontend)
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://127.0.0.1:8000/auth/google/callback"
    FRONTEND_ORIGIN: str = "http://localhost:3000"
    # Secret used to HMAC-sign the session cookie. Generate a long random value
    # and keep it in backend/.env. Do not share it.
    SESSION_SECRET: str = "change-me-in-production-session-secret"
    SESSION_COOKIE_NAME: str = "baseera_session"
    SESSION_MAX_AGE_SECONDS: int = 60 * 60 * 24 * 7  # 7 days

    # Device Configuration
    @property
    def DEVICE(self) -> torch.device:
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
