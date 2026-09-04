import os
import json
import yt_dlp
import subprocess
from app.core.config import settings

class VideoDownloadError(Exception):
    """Raised when a remote video cannot be fetched safely."""

    def __init__(self, message: str, *, code: str = "download_failed", http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def _build_ydl_opts(output_path: str, url: str) -> dict:
    ydl_opts = {
        "outtmpl": os.path.join(output_path, "video.%(ext)s"),
        "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/best",
        "merge_output_format": "mp4",
        "quiet": True,
        "noplaylist": True,
        "writethumbnail": True,
        "socket_timeout": 30,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        },
        "extractor_args": {
            "youtube": ["player_client=web,android"],
        }
    }

    is_instagram = "instagram.com" in (url or "").lower()
    is_tiktok = "tiktok.com" in (url or "").lower()
    cookie_file = os.getenv("YT_DLP_COOKIE_FILE", "").strip()
    cookie_browser = os.getenv("YT_DLP_COOKIES_FROM_BROWSER", "").strip()

    if is_instagram:
        if cookie_file:
            ydl_opts["cookiefile"] = cookie_file
        elif cookie_browser:
            parts = [p.strip() for p in cookie_browser.split(":", 1)]
            if len(parts) == 2 and parts[1]:
                ydl_opts["cookiesfrombrowser"] = (parts[0], None, None, parts[1])
            else:
                ydl_opts["cookiesfrombrowser"] = (parts[0],)
    
    if is_tiktok:
        ydl_opts["http_headers"]["Referer"] = "https://www.tiktok.com/"
        ydl_opts["http_headers"]["Accept-Language"] = "en-US,en;q=0.9"

    return ydl_opts


def _normalize_download_error(url: str, err: Exception) -> VideoDownloadError:
    msg = str(err)
    lower_msg = msg.lower()
    is_instagram = "instagram.com" in (url or "").lower()
    is_youtube = "youtube.com" in (url or "").lower() or "youtu.be" in (url or "").lower()
    is_tiktok = "tiktok.com" in (url or "").lower()

    if is_instagram and (
        "login required" in lower_msg
        or "requested content is not available" in lower_msg
        or "rate-limit reached" in lower_msg
    ):
        return VideoDownloadError(
            "Instagram blocked anonymous fetch for this URL (login or rate-limit). "
            "Configure cookies via YT_DLP_COOKIE_FILE or YT_DLP_COOKIES_FROM_BROWSER and retry.",
            code="instagram_auth_required",
            http_status=429,
        )
    elif is_youtube and (
        "sign in to confirm you" in lower_msg
        or "bot" in lower_msg
        or "sign in" in lower_msg
    ):
        return VideoDownloadError(
            "YouTube blocked anonymous fetch (bot detection). "
            "The system is attempting to bypass this, but you may need to configure YT_DLP_COOKIES_FROM_BROWSER in .env",
            code="youtube_auth_required",
            http_status=429,
        )
    elif is_tiktok and (
        "unexpected response" in lower_msg
        or "403" in lower_msg
        or "rate limit" in lower_msg
        or "universal data" in lower_msg
        or "rehydration" in lower_msg
    ):
        return VideoDownloadError(
            "TikTok blocked the request (rate-limited or API changed). "
            "Please ensure yt-dlp is up-to-date (run: pip install --upgrade yt-dlp). "
            "If the error persists, configure browser cookies via YT_DLP_COOKIES_FROM_BROWSER in .env",
            code="tiktok_blocked",
            http_status=429,
        )
        
    return VideoDownloadError(
        f"Failed to fetch video: {msg}",
        code="download_failed",
        http_status=502,
    )


def _is_auth_error(url: str, err: Exception) -> bool:
    msg = str(err).lower()
    is_instagram = "instagram.com" in (url or "").lower()
    is_youtube = "youtube.com" in (url or "").lower() or "youtu.be" in (url or "").lower()
    is_tiktok = "tiktok.com" in (url or "").lower()
    
    if is_instagram and (
        "login required" in msg
        or "requested content is not available" in msg
        or "rate-limit reached" in msg
    ):
        return True
        
    if is_youtube and (
        "sign in to confirm you" in msg
        or "bot" in msg
        or "sign in" in msg
    ):
        return True
    
    if is_tiktok and (
        "unexpected response" in msg
        or "403" in msg
        or "rate limit" in msg
    ):
        return True
        
    return False


def fetch_video(url: str, output_path: str):
    os.makedirs(output_path, exist_ok=True)

    ydl_opts = _build_ydl_opts(output_path, url)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as e:
        cookie_file = os.getenv("YT_DLP_COOKIE_FILE", "").strip()
        cookie_browser = os.getenv("YT_DLP_COOKIES_FROM_BROWSER", "").strip()
        can_auto_retry = (
            _is_auth_error(url, e)
            and not cookie_file
            and not cookie_browser
        )
        if can_auto_retry:
            for browser in ("edge", "chrome", "firefox"):
                retry_opts = dict(ydl_opts)
                retry_opts["cookiesfrombrowser"] = (browser,)
                try:
                    with yt_dlp.YoutubeDL(retry_opts) as ydl:
                        info = ydl.extract_info(url, download=True)
                    break
                except Exception:
                    info = None
            if info is None:
                raise _normalize_download_error(url, e) from e
        else:
            raise _normalize_download_error(url, e) from e

    if info.get("duration") and info["duration"] > settings.MAX_DURATION_SECONDS:
        raise Exception(f"Video exceeds {settings.MAX_DURATION_SECONDS} seconds limit")

    def safe_metadata(obj):
        if isinstance(obj, (str, int, float, bool)) or obj is None:
            return obj
        elif isinstance(obj, dict):
            return {k: safe_metadata(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [safe_metadata(i) for i in obj]
        else:
            return str(obj)

    # Locate and normalize thumbnail
    thumbnail_filename = None
    for f in os.listdir(output_path):
        if f.startswith("video.") and f.split('.')[-1].lower() in ['jpg', 'jpeg', 'png', 'webp']:
            ext = f.split('.')[-1].lower()
            old_path = os.path.join(output_path, f)
            new_name = f"thumbnail.{ext}"
            new_path = os.path.join(output_path, new_name)
            if os.path.exists(new_path):
                os.remove(new_path)
            os.rename(old_path, new_path)
            thumbnail_filename = new_name
            break

    metadata = safe_metadata({
        "title": info.get("title"),
        "uploader": info.get("uploader"),
        "channel": info.get("channel"),
        "upload_date": info.get("upload_date"),
        "duration": info.get("duration"),
        "view_count": info.get("view_count"),
        "like_count": info.get("like_count"),
        "channel_follower_count": info.get("channel_follower_count"),
        "extractor": info.get("extractor"),
        "description": info.get("description"),
        "id": info.get("id"),
        "webpage_url": info.get("webpage_url"),
        "language": info.get("language"),
        "thumbnail_filename": thumbnail_filename
    })

    with open(os.path.join(output_path, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4)

    return output_path
