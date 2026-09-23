"""Deepgram Speech-to-Text transcription service.

Deepgram is responsible ONLY for transcription (never the LLM). The service is
kept independent from the rest of the pipeline so it can be swapped out later.
Multilingual speech (English, Urdu, Hindi, Arabic, Punjabi, mixed) is supported
via Deepgram's ``nova-3`` model with language detection enabled. Word-level
timestamps are preserved so claims can later be linked to video segments.
"""
import asyncio
import os
from typing import Optional

import httpx

from app.core.config import settings


class TranscriptionError(Exception):
    """Raised when Deepgram cannot transcribe the media."""
    def __init__(self, message: str, *, code: str = "transcription_failed"):
        super().__init__(message)
        self.code = code


def _mime_for_path(path: str) -> str:
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    return {
        "mp3": "audio/mpeg",
        "wav": "audio/wav",
        "m4a": "audio/mp4",
        "aac": "audio/aac",
        "ogg": "audio/ogg",
        "flac": "audio/flac",
        "mp4": "video/mp4",
        "webm": "video/webm",
        "mov": "video/quicktime",
        "mkv": "video/x-matroska",
    }.get(ext, "application/octet-stream")


def _parse_response(raw: dict) -> dict:
    """Extract transcript, language and timestamped words from Deepgram output."""
    results = raw.get("results") or {}
    channels = results.get("channels") or []
    if not channels:
        raise TranscriptionError("Deepgram returned no audio channels", code="empty_response")

    alt = (channels[0].get("alternatives") or [{}])[0]
    text = (alt.get("transcript") or "").strip()
    language = channels[0].get("detected_language") or alt.get("language")

    words = []
    for w in alt.get("words") or []:
        word = w.get("word")
        if not word:
            continue
        start = w.get("start")
        end = w.get("end")
        item = {"word": word}
        if start is not None:
            item["start"] = round(float(start), 2)
        if end is not None:
            item["end"] = round(float(end), 2)
        words.append(item)

    segments = []
    for i, utt in enumerate(channels[0].get("utterances") or []):
        utt_text = (utt.get("transcript") or "").strip()
        start = utt.get("start")
        end = utt.get("end")
        if not utt_text:
            continue
        segment = {"index": i, "text": utt_text}
        if start is not None:
            segment["start"] = round(float(start), 2)
        if end is not None:
            segment["end"] = round(float(end), 2)
        segments.append(segment)

    duration = None
    meta = raw.get("metadata") or {}
    if meta.get("duration"):
        try:
            duration = round(float(meta["duration"]), 2)
        except (TypeError, ValueError):
            duration = None

    return {
        "text": text,
        "language": language,
        "duration_seconds": duration,
        "words": words,
        "segments": segments,
    }


async def transcribe(media_path: str, timeout: Optional[float] = None) -> dict:
    """Transcribe ``media_path`` via Deepgram and return the normalised result."""
    api_key = settings.DEEPGRAM_API_KEY.strip()
    if not api_key:
        raise TranscriptionError("DEEPGRAM_API_KEY is not configured", code="missing_api_key")
    if not media_path or not os.path.exists(media_path):
        raise TranscriptionError("Media file not found for transcription", code="invalid_media")

    params = {
        "model": settings.DEEPGRAM_MODEL.strip() or "nova-3",
        "detect_language": "true",
        "timestamps": "true",
        "utterances": "true",
        "smart_format": "true",
        "punctuate": "true",
    }
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": _mime_for_path(media_path),
    }
    url = "https://api.deepgram.com/v1/listen"
    timeout_s = timeout or settings.FACT_CHECK_REQUEST_TIMEOUT

    with open(media_path, "rb") as f:
        data = f.read()

    last_error: Optional[Exception] = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                resp = await client.post(url, params=params, headers=headers, content=data)
            if resp.status_code == 200:
                return _parse_response(resp.json())
            if resp.status_code in (408, 429, 500, 502, 503, 504):  # 408 = SLOW_UPLOAD, transient
                if attempt == 2:
                    raise TranscriptionError(
                        f"Deepgram request failed after retries (HTTP {resp.status_code})",
                        code="rate_limit" if resp.status_code == 429 else "transcription_failed",
                    )
                await asyncio.sleep(2 ** attempt)
                continue
            raise TranscriptionError(
                f"Deepgram transcription failed (HTTP {resp.status_code}): {resp.text[:300]}",
                code="transcription_failed",
            )
        except TranscriptionError:
            raise
        except Exception as e:  # network/connect errors
            last_error = e
            if attempt == 2:
                raise TranscriptionError(
                    f"Deepgram request failed: {e}", code="transcription_failed"
                ) from e
            await asyncio.sleep(2 ** attempt)

    raise TranscriptionError(f"Deepgram request failed: {last_error}", code="transcription_failed")