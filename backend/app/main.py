from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os
import uuid
from datetime import datetime
import json
import shutil
import tempfile
from typing import List, Optional, Dict, Any, Set
import asyncio
import math
import weakref
import cv2
from dotenv import load_dotenv

import secrets
import base64
import hmac
import hashlib
import urllib.parse
import httpx

load_dotenv(override=True)

from app.core.config import settings
from app.utils.downloader import fetch_video, VideoDownloadError
from app.detection_pipeline import inference as visual_inference
from app.detection_pipeline.inference import predict_video
from app.core.database import engine, Base, get_db
from app.core.models import Job, SavedReport, User, Review
from app.utils import security as security_utils
from app.utils.profanity import check_profanity
from app.core.cleanup_worker import start_cleanup_worker
from app.services.live_events import publish as publish_event, subscribe, has_subscribers
from app.services.fact_check.pipeline import run_fact_check
from app.services.report_explainer import (
    ExplanationGenerationError,
    generate_report_explanation,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, update, or_, text
from fastapi import Depends
from fastapi import Request, Response
from starlette.responses import RedirectResponse, JSONResponse
from starlette.requests import Request as StarletteRequest
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Lightweight additive migrations: existing tables created before a
        # column was added to the model won't get the new column from
        # create_all(), so ALTER TABLE to add any missing columns.
        await _run_additive_migrations(conn)
    start_cleanup_worker()
    await _preload_audio_detector()
    yield


# Columns that may have been added to the models after the table already
# existed in the database.  Each entry is (table, [{column, ddl_type}]).
# create_all() only creates missing TABLES, so columns added to an existing
# table must be applied via ALTER here.
_ADDITIVE_MIGRATIONS = {
    "saved_reports": [
        {"column": "audio_analysis", "ddl": "JSON"},
        {"column": "ai_explanation", "ddl": "JSON"},
    ],
}


async def _run_additive_migrations(conn):
    for table, cols in _ADDITIVE_MIGRATIONS.items():
        exists = await conn.run_sync(_table_exists, table)
        if not exists:
            continue
        existing = await conn.run_sync(_table_columns, table)
        for col in cols:
            if col["column"] not in existing:
                await conn.execute(
                    text(f'ALTER TABLE "{table}" ADD COLUMN "{col["column"]}" {col["ddl"]}')
                )
                print(f"[Migration] Added column {table}.{col['column']}")


def _table_exists(sync_conn, table: str):
    from sqlalchemy import inspect
    return inspect(sync_conn).has_table(table)


def _table_columns(sync_conn, table: str):
    from sqlalchemy import inspect
    return [c["name"] for c in inspect(sync_conn).get_columns(table)]


async def _preload_audio_detector():
    """Pre-warm the slow Spectra-AASIST3 ONNX model so the one-time session
    init happens at server startup instead of during a request's audio analysis.

    Note: this intentionally delays server readiness until the model is loaded.
    """
    try:
        audio_det = visual_inference.get_all_detectors().get("audio_spectra")
        if audio_det is not None and not audio_det.is_loaded:
            await asyncio.to_thread(audio_det.load, settings.DEVICE)
            print("[Preload] audio_spectra model loaded at startup")
    except Exception as e:
        print(f"[Preload] Failed to pre-load audio_spectra: {e}")


def _to_upload_url(abs_path: str) -> str | None:
    if not abs_path:
        return None
    base = os.path.normpath(settings.BASE_VIDEO_DIR)
    try:
        rel = os.path.relpath(abs_path, base)
        return f"/uploads/{rel.replace(os.sep, '/')}"
    except ValueError:
        return None


job_progress_store = {}
cancelled_job_ids: Set[str] = set()
cancelled_urls: Set[str] = set()


def _new_progress_payload():
    return {
        "progress": 0,
        "currentStep": "Waiting to start",
        "started_at": None,
        "elapsed_seconds": 0,
        "status": {
            "video_fetch_preprocess": False,
            "visual_detection": False,
            "fact_check": False,
            "report_generation": False,
        },
    }


def _update_progress(url: str, *, progress: int, current_step: str, complete_stage: str = None, thumbnail_url: str = None):
    payload = job_progress_store.get(url) or _new_progress_payload()
    payload["progress"] = max(0, min(int(progress), 100))
    payload["currentStep"] = current_step
    if complete_stage:
        payload["status"][complete_stage] = True
    if thumbnail_url:
        payload["thumbnail_url"] = thumbnail_url
    started_at = payload.get("started_at")
    if started_at:
        try:
            start_dt = datetime.fromisoformat(started_at)
            payload["elapsed_seconds"] = max(0, int((datetime.utcnow() - start_dt).total_seconds()))
        except Exception:
            payload["elapsed_seconds"] = 0
    job_progress_store[url] = payload
    # Stream the progress state to any connected WebSocket for this key.
    publish_event(url, {"type": "progress", **payload})


def _route_audio_event(progress_key: str, ev: dict):
    """Forward background-audio events to the WebSocket for a progress key.

    The audio module is delivered with the fields the frontend needs to
    re-verify the overall verdict in place (score = bonafide prob, spoof,
    confident gating as used by the server's 80/20 blend).
    """
    if ev.get("state") in ("running", "pending"):
        publish_event(progress_key, {"type": "audio_state", "state": ev.get("state")})
        return
    state = ev.get("state")
    module = ev.get("module")
    if state == "error":
        publish_event(progress_key, {"type": "audio_result", "available": False, "state": "error",
                                     "reason": ev.get("reason")})
        return
    if module is None:
        publish_event(progress_key, {"type": "audio_result", "available": False, "state": "error"})
        return
    # The module's raw `score` is a bonafide *logit*; convert to a probability
    # (spoof = 1 - bonafide_prob). Using the raw logit directly would produce
    # out-of-range values (e.g. 1 - 6.39).
    module_meta = module.get("metadata", {}) or {}
    bonafide = float(module_meta.get("bonafide_score", 0.5))
    if not module_meta.get("bonafide_score"):
        logit = float(module.get("score", 0.0))
        bonafide = 1.0 / (1.0 + math.exp(-logit))
    spoof = 1.0 - bonafide
    conf = float(module.get("confidence", 0.0))
    short = "short_audio_warning" in (module.get("flags") or [])
    confident = conf >= 0.55 and not short
    publish_event(progress_key, {
        "type": "audio_result",
        "available": module.get("available", False),
        "state": state,
        "module": module,
        "bonafide": round(bonafide, 4),
        "spoof": round(spoof, 4),
        "confident": confident,
        "audio_weight": 0.20,
    })

    # Merge the streamed audio module into the server-persisted report.json so
    # the saved report (and anything built from it, e.g. the PDF) includes audio.
    asyncio.create_task(_persist_audio_into_report(progress_key, module))


async def _persist_audio_into_report(progress_key: str, audio_module: dict):
    """Add the `audio_spectra` module to the persisted `report.json`.

    The report is written synchronously by `/analyze` as soon as the visual
    analysis finishes, while the audio result streams in later. This helper
    retries until the job folder report.json exists, then merges in the audio
    module under ``modules.audio_spectra``.
    """
    if audio_module is None:
        return
    job_id = (job_progress_store.get(progress_key) or {}).get("job_id")
    if not job_id:
        return

    base = settings.BASE_VIDEO_DIR
    job_dir = None
    if os.path.isdir(base):
        try:
            for name in os.listdir(base):
                if name.startswith(f"job_{job_id}_"):
                    job_dir = os.path.join(base, name)
                    break
        except Exception as e:
            print(f"[Persist] Could not list job dir for {job_id}: {e}")
    if not job_dir:
        return

    report_path = os.path.join(job_dir, "report.json")

    async def _merge():
        try:
            if not os.path.exists(report_path):
                return False
            with open(report_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            modules = data.setdefault("modules", {})
            modules["audio_spectra"] = audio_module
            if "requested_analyses" in data and isinstance(data["requested_analyses"], list):
                analyses = data["requested_analyses"]
                if "overall" not in analyses and "audio" not in analyses:
                    analyses.append("audio")
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(json.dumps(data, indent=4, default=str))
            return True
        except Exception as e:
            print(f"[Persist] Failed to merge audio into report for {job_id}: {e}")
            return False

    # report.json may be written up to a few minutes after the audio result
    # arrives when a slow stage (e.g. fact verification) is running in between.
    # Retry over a generous window and exit as soon as the merge succeeds.
    for _ in range(360):
        if await _merge():
            break
        await asyncio.sleep(0.5)


def _fact_check_requested(analyses) -> bool:
    """Whether the analyses list includes fact verification."""
    return analyses is not None and ("fact_check" in analyses or "overall" in analyses)


async def _run_fact_check_stage(progress_key: str, media_path: str, job_dir: Optional[str] = None) -> Optional[dict]:
    """Run the fact-verification pipeline as an inline analysis stage.

    Progress is streamed over the existing WebSocket channel (``_update_progress``
    publishes to ``progress_key``). External-service failures never raise: the
    pipeline returns a degraded ``fact_check`` module (``available=False`` with a
    ``state`` + ``reason``) so the visual/audio analysis still completes.

    When ``job_dir`` is supplied the transcript is saved as a job artifact.
    """
    try:
        _update_progress(
            progress_key,
            progress=45,
            current_step="Stage 3/4: Running fact verification",
        )

        def _fc_progress(step: str, pct: int):
            _update_progress(progress_key, progress=pct, current_step=step)

        return await run_fact_check(media_path, progress_callback=_fc_progress, job_dir=job_dir)
    except Exception as e:
        print(f"[FactCheck] Pipeline failed for {progress_key}: {e}")
        return {
            "available": False,
            "state": "error",
            "stage": "pipeline",
            "reason": str(e),
        }


def _advance_past_fact_check(progress_key: str, fact_check_result: Optional[dict]):
    """Report-generation progress step, branching on whether fact check ran."""
    if fact_check_result is not None:
        _update_progress(
            progress_key,
            progress=92,
            current_step="Stage 4/4: Generating forensic report",
            complete_stage="fact_check",
        )
    else:
        _update_progress(
            progress_key,
            progress=80,
            current_step="Stage 3/3: Generating forensic report",
        )


app = FastAPI(title="Deepfake Detection API", lifespan=lifespan)

app.mount("/uploads", StaticFiles(directory=settings.BASE_VIDEO_DIR), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Google OAuth (server-side Authorization Code flow)
# ---------------------------------------------------------------------------
# Secrets (GOOGLE_CLIENT_SECRET, SESSION_SECRET) live ONLY in backend/.env and
# are never exposed to the browser. The frontend only ever calls these endpoints.
_oauth_state_store: Dict[str, dict] = {}  # state -> {"verifier": str, "redirect": str}

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _sign_cookie(payload: str, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _verify_cookie(value: str, secret: str) -> Optional[str]:
    if "." not in value:
        return None
    payload, sig = value.rsplit(".", 1)
    expected = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return payload


def _set_session_cookie(response, uid: str):
    payload = _b64url(json.dumps({"uid": uid}).encode("utf-8"))
    signed = _sign_cookie(payload, settings.SESSION_SECRET)
    max_age = settings.SESSION_MAX_AGE_SECONDS

    # Cross-origin fetch requires SameSite=None + Secure.  Browsers treat
    # localhost / 127.0.0.1 as secure contexts, so Secure is accepted over
    # plain HTTP on these hosts.  For any other HTTP origin we fall back to
    # Lax (cookies won't travel cross-origin, but that's the best we can do).
    origin = (settings.FRONTEND_ORIGIN or "").lower()
    is_secure = (
        origin.startswith("https")
        or "localhost" in origin
        or "127.0.0.1" in origin
    )

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=signed,
        max_age=max_age,
        httponly=True,
        samesite="none" if is_secure else "lax",
        secure=is_secure,
        path="/",
    )


def _b64decode(data: str) -> Optional[bytes]:
    try:
        return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
    except Exception:
        return None


def _get_uid_from_request(request) -> Optional[str]:
    def _uid_from_signed(signed_value: str) -> Optional[str]:
        payload_b64 = _verify_cookie(signed_value, settings.SESSION_SECRET)
        if not payload_b64:
            return None
        decoded = _b64decode(payload_b64)
        if not decoded:
            return None
        try:
            uid = json.loads(decoded).get("uid")
        except Exception:
            return None
        return uid if uid else None

    # 1. Try Bearer token from Authorization header (token-based auth).
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        uid = _uid_from_signed(auth_header[7:])
        if uid:
            return uid

    # 2. Fall back to session cookie.
    raw = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if raw:
        uid = _uid_from_signed(raw)
        if uid:
            return uid
    return None


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


@app.get("/auth/google/url")
async def auth_google_url(redirect: str = "/analyze"):
    """Return the Google authorization URL for the frontend to redirect to.

    Uses the Authorization Code flow with PKCE; the verifier and the intended
    post-login redirect are kept on the server keyed by the CSRF-protecting
    `state` value, so neither is exposed to tampering.
    """
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth is not configured on the server.")

    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = _b64url(hashlib.sha256(code_verifier.encode("utf-8")).digest())
    _oauth_state_store[state] = {"verifier": code_verifier, "redirect": redirect}

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "access_type": "online",
        "prompt": "select_account",
    }
    url = GOOGLE_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return {"url": url}


@app.get("/auth/google/callback")
async def auth_google_callback(code: str, state: str):
    """Exchange the authorization code for a token, load the profile, and set
    a signed session cookie. Then redirect the browser back to the app."""
    stored = _oauth_state_store.pop(state, None)
    if not stored:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state.")
    verifier = stored["verifier"]
    login_redirect = stored.get("redirect", "/analyze")

    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth is not configured on the server.")

    token_data = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(GOOGLE_TOKEN_URL, data=token_data)
        if token_resp.status_code != 200:
            print(f"[OAuth] token exchange failed: {token_resp.text}")
            raise HTTPException(status_code=401, detail="Google token exchange failed.")

        tokens = token_resp.json()
        access_token = tokens.get("access_token")
        if not access_token:
            raise HTTPException(status_code=401, detail="No access token returned by Google.")

        headers = {"Authorization": f"Bearer {access_token}"}
        user_resp = await client.get(GOOGLE_USERINFO_URL, headers=headers)
        if user_resp.status_code != 200:
            raise HTTPException(status_code=401, detail="Could not load Google profile.")

        profile = user_resp.json()

    uid = str(profile.get("id") or profile.get("sub") or "")
    if not uid:
        raise HTTPException(status_code=401, detail="Google profile missing user id.")

    # Upsert the Google user in the database (idempotent per google_id).
    email = profile.get("email")
    google_id = str(profile.get("id") or profile.get("sub") or "")

    # Preferred uid mirrors the previous Google-id based identity so existing
    # saved reports stay linked; fall back to an email-derived uid for safety.
    app_uid = google_id
    async for db in get_db():
        user = (
            await db.execute(select(User).where(User.google_id == google_id))
        ).scalar_one_or_none()
        if not user and email:
            user = (
                await db.execute(select(User).where(User.email == email))
            ).scalar_one_or_none()
            if user and not user.google_id:
                user.google_id = google_id
        if not user:
            user = User(
                uid=app_uid,
                email=email or f"google_{google_id}",
                name=profile.get("name"),
                picture=profile.get("picture"),
                provider="google",
                google_id=google_id,
            )
            db.add(user)
        else:
            if profile.get("name"):
                user.name = profile.get("name")
            if profile.get("picture"):
                user.picture = profile.get("picture")
        await db.commit()
        await db.refresh(user)
        app_uid = user.uid
        break

    redirect_url = f"{settings.FRONTEND_ORIGIN}{login_redirect}"
    # Embed the session token in the URL fragment so the frontend can pick it
    # up without relying on cross-origin cookies (which are unreliable on
    # localhost).  The fragment is never sent to the server.
    token_payload = _b64url(json.dumps({"uid": app_uid}).encode("utf-8"))
    token = _sign_cookie(token_payload, settings.SESSION_SECRET)
    redirect_url = f"{redirect_url}#session_token={token}"
    resp = RedirectResponse(url=redirect_url, status_code=302)
    _set_session_cookie(resp, app_uid)
    return resp


async def _user_payload(db, uid: str) -> Optional[dict]:
    """Return the public user payload for a uid, or None if absent/invalid."""
    user = (
        await db.execute(select(User).where(User.uid == uid))
    ).scalar_one_or_none()
    if not user:
        return None
    return {
        "uid": user.uid,
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
        "provider": user.provider,
    }


@app.post("/auth/register")
async def auth_register(req: RegisterRequest, response: Response, db: AsyncSession = Depends(get_db)):
    email = (req.email or "").strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=422, detail="A valid email is required.")
    if not req.password or len(req.password) < 6:
        raise HTTPException(status_code=422, detail="Password must be at least 6 characters long.")

    existing = (
        await db.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        uid=uuid.uuid4().hex,
        email=email,
        password_hash=security_utils.hash_password(req.password),
        name=(req.name or "").strip() or None,
        provider="password",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    _set_session_cookie(response, user.uid)
    payload = await _user_payload(db, user.uid)
    payload["session_token"] = _sign_cookie(_b64url(json.dumps({"uid": user.uid}).encode("utf-8")), settings.SESSION_SECRET)
    return payload


@app.post("/auth/login")
async def auth_login(req: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    email = (req.email or "").strip().lower()
    if not email:
        raise HTTPException(status_code=422, detail="An email is required.")

    user = (
        await db.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not security_utils.verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    _set_session_cookie(response, user.uid)
    payload = await _user_payload(db, user.uid)
    payload["session_token"] = _sign_cookie(_b64url(json.dumps({"uid": user.uid}).encode("utf-8")), settings.SESSION_SECRET)
    return payload


@app.get("/auth/me")
async def auth_me(request: Request, db: AsyncSession = Depends(get_db)):
    uid = _get_uid_from_request(request)
    if not uid:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = await _user_payload(db, uid)
    if not payload:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return payload


@app.post("/auth/logout")
async def auth_logout(response: Response):
    origin = (settings.FRONTEND_ORIGIN or "").lower()
    is_secure = (
        origin.startswith("https")
        or "localhost" in origin
        or "127.0.0.1" in origin
    )
    resp = JSONResponse({"status": "ok"})
    resp.delete_cookie(
        settings.SESSION_COOKIE_NAME,
        path="/",
        samesite="none" if is_secure else "lax",
        secure=is_secure,
    )
    return resp


@app.websocket("/ws/progress")
async def ws_progress(websocket: WebSocket, progress_key: str = ""):
    """Stream progressive analysis events for a given progress key.

    The key is passed as a query parameter (``?progress_key=...``) because the
    key is often a raw URL containing slashes, which browsers would otherwise
    re-decode into the path and break a single path-segment route.
    """
    if not progress_key:
        await websocket.close(code=4400)
        return
    await websocket.accept()
    queue, unsubscribe = subscribe(progress_key)
    try:
        # Deliver current snapshot first so a late-joining client syncs.
        snapshot = job_progress_store.get(progress_key)
        if snapshot:
            await websocket.send_json({"type": "progress", **snapshot})
        while True:
            raw = await queue.get()
            await websocket.send_text(raw)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        unsubscribe()


class AnalyzeRequest(BaseModel):
    url: str
    user_id: Optional[str] = None
    analyses: List[str] = ["overall"]


class StatusChecks(BaseModel):
    video_found: bool = True
    detection_complete: bool = True
    explanation_generated: bool = True


class Keyframe(BaseModel):
    frame_number: int
    description: str
    image_url: str


class Explanation(BaseModel):
    text: str
    keyframes: List[Keyframe]


class AnalysisReport(BaseModel):
    job_id: str
    timestamp: str
    overall_score: int
    final_verdict: str
    user_readable_verdict: str
    system_confidence: float
    status_checks: StatusChecks
    explanation: Explanation
    visual_analysis: Dict[str, Any]
    ai_generation: Dict[str, Any]
    modules: Dict[str, Any]
    requested_analyses: List[str] = ["overall"]
    video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    fact_check: Optional[Dict[str, Any]] = None
    ai_explanation: Optional[Dict[str, Any]] = None


class SaveReportRequest(BaseModel):
    job_id: str
    user_id: Optional[str] = None


class CancelAnalyzeRequest(BaseModel):
    job_id: Optional[str] = None
    url: Optional[str] = None


_REPORT_EXPLANATION_LOCKS: weakref.WeakValueDictionary[str, asyncio.Lock] = (
    weakref.WeakValueDictionary()
)


def _report_explanation_lock(job_id: str) -> asyncio.Lock:
    lock = _REPORT_EXPLANATION_LOCKS.get(job_id)
    if lock is None:
        lock = asyncio.Lock()
        _REPORT_EXPLANATION_LOCKS[job_id] = lock
    return lock


def _find_report_path(job_id: str) -> Optional[str]:
    if not os.path.isdir(settings.BASE_VIDEO_DIR):
        return None
    prefix = f"job_{job_id}_"
    for entry in os.scandir(settings.BASE_VIDEO_DIR):
        if entry.is_dir() and entry.name.startswith(prefix):
            report_path = os.path.join(entry.path, "report.json")
            if os.path.isfile(report_path):
                return report_path
    return None


def _saved_report_explanation_source(report: SavedReport) -> dict[str, Any]:
    explanations = report.module_explanations or {}
    return {
        "user_readable_verdict": report.user_readable_verdict,
        "final_verdict": report.verdict,
        "visual_analysis": {
            "prediction": report.verdict,
            "confidence_level": report.confidence_level,
            "flags": report.fusion_flags or [],
        },
        "ai_generation": {
            "prediction": explanations.get("ai_generation_prediction"),
        },
        "explanation": {"text": explanations.get("overall", "")},
        "modules": {"audio_spectra": report.audio_analysis},
        "fact_check": explanations.get("fact_check"),
    }


@app.post("/reports/{job_id}/explanation")
async def get_or_generate_report_explanation(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    async with _report_explanation_lock(job_id):
        saved_result = await db.execute(
            select(SavedReport).where(SavedReport.job_id == job_id)
        )
        saved_report = saved_result.scalar_one_or_none()
        report_path = None

        if saved_report:
            report_data = _saved_report_explanation_source(saved_report)
            cached_explanation = saved_report.ai_explanation
        else:
            report_path = _find_report_path(job_id)
            if not report_path:
                raise HTTPException(status_code=404, detail="Analysis report not found")
            try:
                with open(report_path, "r", encoding="utf-8") as report_file:
                    report_data = json.load(report_file)
            except (OSError, json.JSONDecodeError) as exc:
                raise HTTPException(status_code=500, detail="Analysis report could not be read") from exc
            cached_explanation = report_data.get("ai_explanation")

        try:
            explanation = await generate_report_explanation(
                report_data,
                cached=cached_explanation,
            )
        except ExplanationGenerationError as exc:
            raise HTTPException(
                status_code=503,
                detail="AI explanation is temporarily unavailable; the detection report is unchanged.",
            ) from exc

        if saved_report:
            if explanation != cached_explanation:
                saved_report.ai_explanation = explanation
                await db.commit()
        elif report_path:
            checks = report_data.get("status_checks")
            status_changed = isinstance(checks, dict) and not checks.get("explanation_generated")
            if explanation == cached_explanation and not status_changed:
                return {"ai_explanation": explanation}
            directory = os.path.dirname(report_path)
            temporary_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=directory,
                    suffix=".tmp",
                    delete=False,
                ) as temporary_file:
                    temporary_path = temporary_file.name
                    report_data["ai_explanation"] = explanation
                    if isinstance(checks, dict):
                        checks["explanation_generated"] = True
                    json.dump(report_data, temporary_file, ensure_ascii=False, indent=2)
                os.replace(temporary_path, report_path)
            except OSError as exc:
                if temporary_path and os.path.exists(temporary_path):
                    os.remove(temporary_path)
                raise HTTPException(status_code=500, detail="AI explanation could not be saved") from exc

        return {"ai_explanation": explanation}


@app.on_event("startup")
async def startup_health_log():
    try:
        health = _collect_system_health()
        print("[Startup] Module health summary:")
        print(json.dumps(health, indent=2))
    except Exception as exc:
        print(f"[Startup] Health check failed: {exc}")


def _collect_system_health() -> Dict[str, Any]:
    detectors = visual_inference.get_all_detectors()
    detector_health = {}
    for name, det in detectors.items():
        detector_health[name] = {
            "loaded": det.is_loaded,
        }

    critical_ready = [det.is_loaded for det in detectors.values()]
    overall = "ok" if all(critical_ready) else "degraded"

    return {
        "status": overall,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "detectors": detector_health,
    }


@app.get("/")
async def root():
    return {"message": "Deepfake Detection API is running"}


@app.get("/health")
async def health_check():
    return _collect_system_health()


@app.post("/analyze/cancel")
async def cancel_analyze(request: CancelAnalyzeRequest, db: AsyncSession = Depends(get_db)):
    if not request.job_id and not request.url:
        raise HTTPException(status_code=400, detail="Provide job_id or url to cancel")

    if request.job_id:
        cancelled_job_ids.add(request.job_id)
        try:
            await db.execute(
                update(Job).where(Job.job_id == request.job_id).values(status="discarded")
            )
            await db.commit()
        except Exception:
            pass

    if request.url:
        cancelled_urls.add(request.url)
        if request.url in job_progress_store:
            _update_progress(
                request.url,
                progress=100,
                current_step="Analysis cancelled by user",
            )

    return {"message": "Cancellation requested", "status": "success"}


@app.post("/analyze", response_model=AnalysisReport)
async def analyze_video(request: AnalyzeRequest, db: AsyncSession = Depends(get_db)):
    try:
        job_progress_store[request.url] = _new_progress_payload()
        job_progress_store[request.url]["started_at"] = datetime.utcnow().isoformat()
        _update_progress(request.url, progress=3, current_step="Initializing analysis pipeline")

        job_id = str(uuid.uuid4())
        job_progress_store[request.url]["job_id"] = job_id
        cancelled_job_ids.discard(job_id)
        cancelled_urls.discard(request.url)

        def _should_cancel() -> bool:
            return (job_id in cancelled_job_ids) or (request.url in cancelled_urls)

        def _raise_if_cancelled():
            if _should_cancel():
                raise RuntimeError("Analysis cancelled by user")

        db_job = Job(job_id=job_id, status="processing", user_id=request.user_id)
        db.add(db_job)
        await db.commit()
        _raise_if_cancelled()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        video_dir = os.path.join(settings.BASE_VIDEO_DIR, f"job_{job_id}_{timestamp}")
        os.makedirs(video_dir, exist_ok=True)

        # Stage 1: Video fetching and pre-processing
        _update_progress(
            request.url,
            progress=8,
            current_step="Stage 1/3: Fetching video and extracting metadata",
        )
        fetch_video(request.url, video_dir)
        _raise_if_cancelled()

        _update_progress(
            request.url,
            progress=15,
            current_step="Stage 1/3: Validating media assets",
            complete_stage="video_fetch_preprocess",
        )

        metadata_path = os.path.join(video_dir, "metadata.json")
        if not os.path.exists(metadata_path):
            raise Exception("Metadata file not found after video fetch")

        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
        _raise_if_cancelled()

        thumb_filename = metadata.get("thumbnail_filename")
        job_folder = os.path.basename(video_dir)
        thumbnail_url = f"/uploads/{job_folder}/{thumb_filename}" if thumb_filename else None

        _update_progress(
            request.url,
            progress=18,
            current_step="Stage 1/3: Video thumbnail fetched",
            thumbnail_url=thumbnail_url,
        )

        video_file = os.path.join(video_dir, "video.mp4")
        if not os.path.exists(video_file):
            video_file = None
            for file in os.listdir(video_dir):
                if file.startswith("video."):
                    video_file = os.path.join(video_dir, file)
                    break

        if not video_file:
            raise Exception("Video file not found for analysis")

        # Stage 2: Detection analysis
        _update_progress(
            request.url,
            progress=20,
            current_step="Stage 2/3: Running detection models",
            complete_stage="visual_detection",
        )

        visual_result = await predict_video(
            video_file,
            requested_analyses=request.analyses,
            should_cancel=_should_cancel,
            job_dir=video_dir,
            audio_callback=lambda ev, key=request.url: _route_audio_event(key, ev),
        )

        _raise_if_cancelled()

        fact_check_result = None
        if _fact_check_requested(request.analyses):
            fact_check_result = await _run_fact_check_stage(request.url, video_file, job_dir=video_dir)
            _raise_if_cancelled()

        df_data = visual_result.get("deepfake_manipulation", {})
        ai_data = visual_result.get("ai_generation", {})
        modules = visual_result.get("modules", {})

        overall_score_raw = df_data.get("visual_deepfake_score", 0.0)
        overall_score = int(overall_score_raw * 100)
        final_verdict = df_data.get("prediction", "Uncertain")

        visual_prediction = df_data.get("prediction", "Unknown")
        frames_analyzed = df_data.get("total_frames_analyzed", 0)
        representative_frames_used = df_data.get("representative_frames_used", frames_analyzed)
        no_visual_evidence = not representative_frames_used or representative_frames_used == 0
        input_quality = df_data.get("input_quality", {})
        low_evidence = no_visual_evidence or visual_prediction == "Uncertain" or df_data.get("confidence_level") == "Low" or frames_analyzed < 10

        # [CONSISTENCY] A video labelled Real but carrying a suspicious_borderline
        # flag (or only Medium/Low confidence) must NOT be presented as clearly
        # authentic. Treat it as conflicted so both the verdict and the explanation
        # text stay honest and consistent.
        conflicted_real = (
            visual_prediction in ("Real", "Uncertain")
            and (
                "suspicious_borderline" in (df_data.get("flags") or [])
                or df_data.get("confidence_level") in ("Low", "Medium")
            )
        )

        ai_only_fallback = bool(df_data.get("ai_only_fallback") or df_data.get("face_gate") == "bypassed_no_faces")
        if ai_only_fallback and str(ai_data.get("prediction", "Unknown")) == "AI-Generated":
            user_readable_verdict = "AI-Generated Content"
        elif ai_only_fallback:
            user_readable_verdict = "Review Needed"
        elif input_quality.get("is_inconclusive"):
            user_readable_verdict = "Low Quality / Inconclusive"
        elif low_evidence:
            user_readable_verdict = "Review Needed"
        elif conflicted_real:
            user_readable_verdict = "Review Needed"
        elif visual_prediction == "Fake":
            user_readable_verdict = "Likely Manipulated"
        elif visual_prediction == "Real":
            user_readable_verdict = "Likely Authentic"
        elif visual_prediction == "AI-Generated":
            user_readable_verdict = "AI-Generated Content"
        else:
            user_readable_verdict = "Uncertain"

        system_confidence = df_data.get("confidence", 0.5)

        # Stage 3: Report generation
        _advance_past_fact_check(request.url, fact_check_result)

        manipulation_detail = "We did not find any obvious signs of visual manipulation."
        analyzed_frames = df_data.get("total_frames_analyzed", 0)
        if ai_only_fallback and str(ai_data.get("prediction", "Unknown")) == "AI-Generated":
            manipulation_detail = (
                "We were unable to detect any faces in this video, so we couldn't perform our usual "
                "face-based deepfake analysis. Instead, we ran our AI video detection model on the "
                "full scene, and it strongly predicted that this video is AI-generated."
            )
        elif ai_only_fallback:
            manipulation_detail = (
                "We were unable to detect any faces in this video, so we couldn't perform our usual "
                "face-based deepfake analysis. Our AI video detection model also didn't find anything "
                "unusual in the full scene, so there's no strong signal that this video is AI-generated."
            )
        elif no_visual_evidence:
            manipulation_detail = (
                "The video quality was too poor to cleanly analyze the faces. "
                "Because of this, our visual AI couldn't make a confident decision."
            )
        elif visual_prediction == "Fake":
            ratio = df_data.get("fake_frame_ratio", 0.0)
            if ratio > 0:
                manipulation_detail = (
                    f"Our AI detected strong evidence of deepfake manipulation on the faces in this video. "
                    f"Specifically, {ratio * 100:.0f}% of the key frames we analyzed showed clear signs of being artificially generated or altered."
                )
            else:
                manipulation_detail = (
                    "Our AI detected strong evidence of deepfake manipulation on the faces in this video. "
                    "The consistent pattern of facial artifacts across all analyzed frames points to manipulation."
                )
        elif visual_prediction == "AI-Generated":
            manipulation_detail = (
                "Our analysis strongly suspects that this video may have been created using an AI generator."
            )
        elif conflicted_real:
            if analyzed_frames == 1:
                manipulation_detail = (
                    "We found some suspicious signs, but because we could only extract 1 clear frame from the video, "
                    "we don't have enough solid evidence to confidently call it a fake."
                )
            else:
                manipulation_detail = (
                    "The visual analysis was inconclusive. While some frames looked suspicious, the overall signal "
                    "was not strong enough to confidently call this video authentic or manipulated, so this should be reviewed."
                )
        elif visual_prediction == "Uncertain":
            if analyzed_frames == 1:
                manipulation_detail = (
                    "We found some suspicious signs, but because we could only extract 1 clear frame from the video, "
                    "we don't have enough solid evidence to confidently call it a fake."
                )
            else:
                manipulation_detail = (
                    "The visual analysis was inconclusive. While some frames looked suspicious, others looked entirely natural."
                )

        ai_score = float(ai_data.get("ai_score", 0.0))
        ai_prediction = str(ai_data.get("prediction", "Unknown"))
        ai_text = ""
        if ai_only_fallback:
            ai_text = ""
        elif ai_prediction == "AI-Generated":
            ai_text = "Furthermore, our scene analysis strongly suspects that this entire video may have been created from scratch using an AI generator."
        elif ai_score >= 0.85:
            ai_text = "The full-frame AI detector found a synthetic-looking signal, but the other evidence did not support calling the whole video AI-generated."
        else:
            ai_text = "The overall scene appears to be shot on a real camera rather than being fully AI-generated."

        # Keep the summary header consistent with the presented verdict, so the
        # explanation never asserts authenticity when we are asking for a review.
        _summary_verdict = user_readable_verdict if (low_evidence or conflicted_real) else final_verdict
        explanation_text = (
            f"### Executive Summary\n"
            f"Based on our comprehensive analysis, we believe this video is **{_summary_verdict}**.\n\n"
            f"#### Visual Forensics\n"
            f"{manipulation_detail} {ai_text}\n"
        )

        # Keyframes
        keyframes = []
        artifacts = df_data.get("representative_artifacts", [])
        if artifacts:
            for i, art in enumerate(artifacts):
                keyframes.append(Keyframe(
                    frame_number=art.get("frame_idx", i + 1),
                    description=f"Original Analyzed Frame {i+1}",
                    image_url=_to_upload_url(art.get("original_path")),
                ))
                keyframes.append(Keyframe(
                    frame_number=art.get("frame_idx", i + 1),
                    description=f"Grad-CAM Manipulation Heatmap {i+1}",
                    image_url=_to_upload_url(art.get("cam_path")),
                ))
        else:
            cam_path = df_data.get("suspicious_frame_path")
            orig_path = df_data.get("original_frame_path")
            if cam_path:
                keyframes.append(Keyframe(frame_number=1, description="Grad-CAM Manipulation Heatmap", image_url=_to_upload_url(cam_path)))
            if orig_path:
                keyframes.append(Keyframe(frame_number=1, description="Original Suspicious Frame", image_url=_to_upload_url(orig_path)))

        status_checks = StatusChecks(
            video_found=True,
            detection_complete=True,
            explanation_generated=False,
        )

        # Convert artifact filesystem paths to web URLs in visual_analysis
        for art in df_data.get("representative_artifacts", []):
            art["cam_path"] = _to_upload_url(art.get("cam_path"))
            art["original_path"] = _to_upload_url(art.get("original_path"))
        df_data["suspicious_frame_path"] = _to_upload_url(df_data.get("suspicious_frame_path"))
        df_data["original_frame_path"] = _to_upload_url(df_data.get("original_frame_path"))

        report = AnalysisReport(
            job_id=job_id,
            timestamp=timestamp,
            overall_score=overall_score,
            final_verdict=final_verdict,
            user_readable_verdict=user_readable_verdict,
            system_confidence=system_confidence,
            status_checks=status_checks,
            explanation=Explanation(text=explanation_text, keyframes=keyframes),
            visual_analysis=df_data,
            ai_generation=ai_data,
            modules=modules,
            requested_analyses=request.analyses,
            video_url=request.url,
            thumbnail_url=thumbnail_url,
            fact_check=fact_check_result,
        )

        report_path = os.path.join(video_dir, "report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report.model_dump_json(indent=4))
        _raise_if_cancelled()

        async with AsyncSession(engine) as session:
            await session.execute(
                update(Job).where(Job.job_id == job_id).values(status="completed")
            )
            await session.commit()

        _update_progress(
            request.url,
            progress=100,
            current_step="Report finalized",
            complete_stage="report_generation",
        )

        return report

    except VideoDownloadError as e:
        raise HTTPException(
            status_code=e.http_status,
            detail=f"{e.code}: {str(e)}",
        )
    except Exception as e:
        if "Analysis cancelled by user" in str(e):
            try:
                _update_progress(
                    request.url,
                    progress=100,
                    current_step="Analysis cancelled by user",
                )
            except Exception:
                pass
            raise HTTPException(status_code=499, detail="Analysis cancelled by user")
        import traceback
        with open("traceback.log", "w") as f:
            f.write(traceback.format_exc())
        print(f"Error in /analyze: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze-upload", response_model=AnalysisReport)
async def analyze_uploaded_video(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(None),
    upload_key: Optional[str] = Form(None),
    analyses: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    requested_analyses = json.loads(analyses) if analyses else ["overall"]

    progress_key = upload_key or f"upload_{uuid.uuid4().hex[:12]}"
    try:
        job_progress_store[progress_key] = _new_progress_payload()
        job_progress_store[progress_key]["started_at"] = datetime.utcnow().isoformat()
        _update_progress(progress_key, progress=3, current_step="Initializing analysis pipeline")

        job_id = str(uuid.uuid4())
        job_progress_store[progress_key]["job_id"] = job_id
        cancelled_job_ids.discard(job_id)

        def _should_cancel() -> bool:
            return job_id in cancelled_job_ids

        def _raise_if_cancelled():
            if _should_cancel():
                raise RuntimeError("Analysis cancelled by user")

        db_job = Job(job_id=job_id, status="processing", user_id=user_id)
        db.add(db_job)
        await db.commit()
        _raise_if_cancelled()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        video_dir = os.path.join(settings.BASE_VIDEO_DIR, f"job_{job_id}_{timestamp}")
        os.makedirs(video_dir, exist_ok=True)

        _update_progress(
            progress_key,
            progress=8,
            current_step="Stage 1/3: Saving uploaded video",
        )

        ext = os.path.splitext(file.filename or "video.mp4")[1] or ".mp4"
        video_path = os.path.join(video_dir, f"video{ext}")
        with open(video_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        _raise_if_cancelled()

        cap = cv2.VideoCapture(video_path)
        duration = 0.0
        width = 0
        height = 0
        if cap.isOpened():
            duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / max(cap.get(cv2.CAP_PROP_FPS), 1)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()

        metadata = {
            "title": file.filename,
            "uploader": "Local Upload",
            "channel": None,
            "upload_date": None,
            "duration": round(duration, 2),
            "view_count": None,
            "like_count": None,
            "channel_follower_count": None,
            "extractor": "upload",
            "description": None,
            "id": job_id,
            "webpage_url": None,
            "language": None,
            "thumbnail_filename": None,
            "width": width,
            "height": height,
        }
        with open(os.path.join(video_dir, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)

        _update_progress(
            progress_key,
            progress=15,
            current_step="Stage 1/3: Validating media assets",
            complete_stage="video_fetch_preprocess",
        )
        _raise_if_cancelled()

        _update_progress(
            progress_key,
            progress=18,
            current_step="Stage 1/3: Video metadata extracted",
        )

        _update_progress(
            progress_key,
            progress=20,
            current_step="Stage 2/3: Running detection models",
            complete_stage="visual_detection",
        )

        visual_result = await predict_video(
            video_path,
            requested_analyses=requested_analyses,
            should_cancel=_should_cancel,
            job_dir=video_dir,
            audio_callback=lambda ev, key=progress_key: _route_audio_event(key, ev),
        )

        _raise_if_cancelled()

        fact_check_result = None
        if _fact_check_requested(requested_analyses):
            fact_check_result = await _run_fact_check_stage(progress_key, video_path, job_dir=video_dir)
            _raise_if_cancelled()

        df_data = visual_result.get("deepfake_manipulation", {})
        ai_data = visual_result.get("ai_generation", {})
        modules = visual_result.get("modules", {})

        overall_score_raw = df_data.get("visual_deepfake_score", 0.0)
        overall_score = int(overall_score_raw * 100)
        final_verdict = df_data.get("prediction", "Uncertain")

        visual_prediction = df_data.get("prediction", "Unknown")
        frames_analyzed = df_data.get("total_frames_analyzed", 0)
        representative_frames_used = df_data.get("representative_frames_used", frames_analyzed)
        no_visual_evidence = not representative_frames_used or representative_frames_used == 0
        input_quality = df_data.get("input_quality", {})
        low_evidence = no_visual_evidence or visual_prediction == "Uncertain" or df_data.get("confidence_level") == "Low" or frames_analyzed < 10

        # [CONSISTENCY] A video labelled Real but carrying a suspicious_borderline
        # flag (or only Medium/Low confidence) must NOT be presented as clearly
        # authentic. Treat it as conflicted so both the verdict and the explanation
        # text stay honest and consistent.
        conflicted_real = (
            visual_prediction in ("Real", "Uncertain")
            and (
                "suspicious_borderline" in (df_data.get("flags") or [])
                or df_data.get("confidence_level") in ("Low", "Medium")
            )
        )

        ai_only_fallback = bool(df_data.get("ai_only_fallback") or df_data.get("face_gate") == "bypassed_no_faces")
        if ai_only_fallback and str(ai_data.get("prediction", "Unknown")) == "AI-Generated":
            user_readable_verdict = "AI-Generated Content"
        elif ai_only_fallback:
            user_readable_verdict = "Review Needed"
        elif input_quality.get("is_inconclusive"):
            user_readable_verdict = "Low Quality / Inconclusive"
        elif low_evidence:
            user_readable_verdict = "Review Needed"
        elif conflicted_real:
            user_readable_verdict = "Review Needed"
        elif visual_prediction == "Fake":
            user_readable_verdict = "Likely Manipulated"
        elif visual_prediction == "Real":
            user_readable_verdict = "Likely Authentic"
        elif visual_prediction == "AI-Generated":
            user_readable_verdict = "AI-Generated Content"
        else:
            user_readable_verdict = "Uncertain"

        system_confidence = df_data.get("confidence", 0.5)

        _advance_past_fact_check(progress_key, fact_check_result)

        manipulation_detail = "We did not find any obvious signs of visual manipulation."
        analyzed_frames = df_data.get("total_frames_analyzed", 0)
        if ai_only_fallback and str(ai_data.get("prediction", "Unknown")) == "AI-Generated":
            manipulation_detail = (
                "We were unable to detect any faces in this video, so we couldn't perform our usual "
                "face-based deepfake analysis. Instead, we ran our AI video detection model on the "
                "full scene, and it strongly predicted that this video is AI-generated."
            )
        elif ai_only_fallback:
            manipulation_detail = (
                "We were unable to detect any faces in this video, so we couldn't perform our usual "
                "face-based deepfake analysis. Our AI video detection model also didn't find anything "
                "unusual in the full scene, so there's no strong signal that this video is AI-generated."
            )
        elif no_visual_evidence:
            manipulation_detail = (
                "The video quality was too poor to cleanly analyze the faces. "
                "Because of this, our visual AI couldn't make a confident decision."
            )
        elif visual_prediction == "Fake":
            ratio = df_data.get("fake_frame_ratio", 0.0)
            if ratio > 0:
                manipulation_detail = (
                    f"Our AI detected strong evidence of deepfake manipulation on the faces in this video. "
                    f"Specifically, {ratio * 100:.0f}% of the key frames we analyzed showed clear signs of being artificially generated or altered."
                )
            else:
                manipulation_detail = (
                    "Our AI detected strong evidence of deepfake manipulation on the faces in this video. "
                    "The consistent pattern of facial artifacts across all analyzed frames points to manipulation."
                )
        elif visual_prediction == "AI-Generated":
            manipulation_detail = (
                "Our analysis strongly suspects that this video may have been created using an AI generator."
            )
        elif conflicted_real:
            if analyzed_frames == 1:
                manipulation_detail = (
                    "We found some suspicious signs, but because we could only extract 1 clear frame from the video, "
                    "we don't have enough solid evidence to confidently call it a fake."
                )
            else:
                manipulation_detail = (
                    "The visual analysis was inconclusive. While some frames looked suspicious, the overall signal "
                    "was not strong enough to confidently call this video authentic or manipulated, so this should be reviewed."
                )
        elif visual_prediction == "Uncertain":
            if analyzed_frames == 1:
                manipulation_detail = (
                    "We found some suspicious signs, but because we could only extract 1 clear frame from the video, "
                    "we don't have enough solid evidence to confidently call it a fake."
                )
            else:
                manipulation_detail = (
                    "The visual analysis was inconclusive. While some frames looked suspicious, others looked entirely natural."
                )

        ai_score = float(ai_data.get("ai_score", 0.0))
        ai_prediction = str(ai_data.get("prediction", "Unknown"))
        ai_text = ""
        if ai_only_fallback:
            ai_text = ""
        elif ai_prediction == "AI-Generated":
            ai_text = "Furthermore, our scene analysis strongly suspects that this entire video may have been created from scratch using an AI generator."
        elif ai_score >= 0.85:
            ai_text = "The full-frame AI detector found a synthetic-looking signal, but the other evidence did not support calling the whole video AI-generated."
        else:
            ai_text = "The overall scene appears to be shot on a real camera rather than being fully AI-generated."

        # Keep the summary header consistent with the presented verdict, so the
        # explanation never asserts authenticity when we are asking for a review.
        _summary_verdict = user_readable_verdict if (low_evidence or conflicted_real) else final_verdict
        explanation_text = (
            f"### Executive Summary\n"
            f"Based on our comprehensive analysis, we believe this video is **{_summary_verdict}**.\n\n"
            f"#### Visual Forensics\n"
            f"{manipulation_detail} {ai_text}\n"
        )

        keyframes = []
        artifacts = df_data.get("representative_artifacts", [])
        if artifacts:
            for i, art in enumerate(artifacts):
                keyframes.append(Keyframe(
                    frame_number=art.get("frame_idx", i + 1),
                    description=f"Original Analyzed Frame {i+1}",
                    image_url=_to_upload_url(art.get("original_path")),
                ))
                keyframes.append(Keyframe(
                    frame_number=art.get("frame_idx", i + 1),
                    description=f"Grad-CAM Manipulation Heatmap {i+1}",
                    image_url=_to_upload_url(art.get("cam_path")),
                ))
        else:
            cam_path = df_data.get("suspicious_frame_path")
            orig_path = df_data.get("original_frame_path")
            if cam_path:
                keyframes.append(Keyframe(frame_number=1, description="Grad-CAM Manipulation Heatmap", image_url=_to_upload_url(cam_path)))
            if orig_path:
                keyframes.append(Keyframe(frame_number=1, description="Original Suspicious Frame", image_url=_to_upload_url(orig_path)))

        status_checks = StatusChecks(
            video_found=True,
            detection_complete=True,
            explanation_generated=False,
        )

        for art in df_data.get("representative_artifacts", []):
            art["cam_path"] = _to_upload_url(art.get("cam_path"))
            art["original_path"] = _to_upload_url(art.get("original_path"))
        df_data["suspicious_frame_path"] = _to_upload_url(df_data.get("suspicious_frame_path"))
        df_data["original_frame_path"] = _to_upload_url(df_data.get("original_frame_path"))

        report = AnalysisReport(
            job_id=job_id,
            timestamp=timestamp,
            overall_score=overall_score,
            final_verdict=final_verdict,
            user_readable_verdict=user_readable_verdict,
            system_confidence=system_confidence,
            status_checks=status_checks,
            explanation=Explanation(text=explanation_text, keyframes=keyframes),
            visual_analysis=df_data,
            ai_generation=ai_data,
            modules=modules,
            requested_analyses=requested_analyses,
            video_url=None,
            thumbnail_url=None,
            fact_check=fact_check_result,
        )

        report_path = os.path.join(video_dir, "report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report.model_dump_json(indent=4))
        _raise_if_cancelled()

        async with AsyncSession(engine) as session:
            await session.execute(
                update(Job).where(Job.job_id == job_id).values(status="completed")
            )
            await session.commit()

        _update_progress(
            progress_key,
            progress=100,
            current_step="Report finalized",
            complete_stage="report_generation",
        )

        return report

    except Exception as e:
        if "Analysis cancelled by user" in str(e):
            try:
                _update_progress(progress_key, progress=100, current_step="Analysis cancelled by user")
            except Exception:
                pass
            raise HTTPException(status_code=499, detail="Analysis cancelled by user")
        import traceback
        with open("traceback.log", "w") as f:
            f.write(traceback.format_exc())
        print(f"Error in /analyze-upload: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/save-report")
async def save_report(request: SaveReportRequest, db: AsyncSession = Depends(get_db)):
    async with _report_explanation_lock(request.job_id):
        return await _save_report_locked(request, db)


async def _save_report_locked(request: SaveReportRequest, db: AsyncSession):
    try:
        target_dir = None
        for entry in os.scandir(settings.BASE_VIDEO_DIR):
            if entry.is_dir() and f"job_{request.job_id}" in entry.name:
                target_dir = entry.path
                break

        if not target_dir:
            stmt = select(SavedReport).where(SavedReport.job_id == request.job_id)
            existing = await db.execute(stmt)
            if existing.scalar_one_or_none():
                return {"message": "Report already saved", "status": "success"}
            raise HTTPException(status_code=404, detail="Analysis job data not found")

        report_path = os.path.join(target_dir, "report.json")
        if not os.path.exists(report_path):
            raise HTTPException(status_code=404, detail="Report file not found")

        with open(report_path, "r", encoding="utf-8") as f:
            report_data = json.load(f)

        visual = report_data.get("visual_analysis", {})
        ai = report_data.get("ai_generation", {})

        module_scores = {
            "deepfake": visual.get("visual_deepfake_score", 0.0),
            "ai_gen": ai.get("ai_score", 0.0),
            "temporal": visual.get("temporal_inconsistency_score", 0.0),
        }

        module_explanations = {
            "overall": report_data.get("explanation", {}).get("text", ""),
            "keyframes": report_data.get("explanation", {}).get("keyframes", []),
            "ai_generation_prediction": ai.get("prediction"),
        }

        if report_data.get("fact_check") is not None:
            module_explanations["fact_check"] = report_data["fact_check"]

        audio_data = None
        audio_module = report_data.get("modules", {}).get("audio_spectra")
        if audio_module is not None:
            audio_data = {
                "prediction": audio_module.get("prediction", "Uncertain"),
                "confidence": audio_module.get("confidence", 0),
                "score": audio_module.get("score", 0),
                "available": audio_module.get("available", False),
                "flags": audio_module.get("flags", []),
                "metadata": audio_module.get("metadata", {}),
            }

        saved_report = SavedReport(
            job_id=request.job_id,
            user_id=request.user_id,
            video_url=report_data.get("video_url", "Unknown Source"),
            overall_score=report_data["overall_score"],
            module_scores=module_scores,
            module_explanations=module_explanations,
            fusion_flags=visual.get("flags", []),
            verdict=report_data.get("final_verdict", "Unknown"),
            user_readable_verdict=report_data.get("user_readable_verdict"),
            confidence_level=visual.get("confidence_level", "Medium"),
            thumbnail_url=report_data.get("thumbnail_url"),
            audio_analysis=audio_data,
            ai_explanation=report_data.get("ai_explanation"),
        )

        db.add(saved_report)

        await db.execute(
            update(Job).where(Job.job_id == request.job_id).values(status="saved")
        )
        await db.commit()

        # Cleanup non-essential files but keep thumbnail
        try:
            thumb_filename = None
            if report_data.get("thumbnail_url"):
                thumb_filename = report_data["thumbnail_url"].split('/')[-1]

            for item in os.listdir(target_dir):
                if item == thumb_filename:
                    continue
                item_path = os.path.join(target_dir, item)
                if os.path.isfile(item_path):
                    os.remove(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
        except Exception as e:
            print(f"[Save] Cleanup error for {request.job_id}: {str(e)}")

        return {"message": "Report saved and storage cleaned", "status": "success"}

    except Exception as e:
        print(f"Error saving report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/saved-reports")
async def get_saved_reports(user_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    try:
        stmt = select(SavedReport)
        if user_id:
            stmt = stmt.where(SavedReport.user_id == user_id)

        stmt = stmt.order_by(desc(SavedReport.created_at))
        result = await db.execute(stmt)
        reports = result.scalars().all()

        return [
            {
                "job_id": r.job_id,
                "video_url": r.video_url,
                "overall_score": r.overall_score,
                "verdict": r.verdict,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ]
    except Exception as e:
        print(f"Error fetching saved reports: {str(e)}")
        return []


@app.get("/saved/{job_id}")
async def get_saved_report(job_id: str, user_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    stmt = select(SavedReport).where(SavedReport.job_id == job_id)
    if user_id:
        stmt = stmt.where(SavedReport.user_id == user_id)

    result = await db.execute(stmt)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@app.delete("/saved/{job_id}")
async def delete_saved_report(job_id: str, user_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    stmt = select(SavedReport).where(SavedReport.job_id == job_id)
    if user_id:
        stmt = stmt.where(SavedReport.user_id == user_id)

    result = await db.execute(stmt)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    await db.delete(report)

    stmt_job = select(Job).where(Job.job_id == job_id)
    result_job = await db.execute(stmt_job)
    job = result_job.scalar_one_or_none()
    if job:
        await db.delete(job)

    await db.commit()
    return {"message": "Report and associated job data deleted successfully"}


@app.get("/analytics/daily")
async def get_daily_analytics(user_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    try:
        stmt = select(
            func.date(SavedReport.created_at).label("date"),
            func.count(SavedReport.id).label("count")
        )

        if user_id:
            stmt = stmt.where(SavedReport.user_id == user_id)

        stmt = stmt.group_by(func.date(SavedReport.created_at)).order_by("date")

        result = await db.execute(stmt)
        rows = result.all()

        return [{"date": str(row.date), "count": row.count} for row in rows]
    except Exception as e:
        print(f"Error fetching analytics: {str(e)}")
        return []


# ---------------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------------

class ReviewSubmitRequest(BaseModel):
    email: str
    rating: int
    comment: str


@app.get("/reviews/average")
async def get_reviews_average(db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(
            select(func.avg(Review.rating), func.count(Review.id))
        )
        row = result.one()
        avg_rating = float(row[0]) if row[0] else 0.0
        review_count = int(row[1]) if row[1] else 0
        return {
            "average": round(avg_rating, 1),
            "count": review_count,
        }
    except Exception as e:
        print(f"Error fetching review average: {str(e)}")
        return {"average": 0.0, "count": 0}


@app.get("/reviews")
async def get_reviews(page: int = 1, page_size: int = 10, db: AsyncSession = Depends(get_db)):
    try:
        page = max(1, page)
        page_size = max(1, min(50, page_size))

        count_result = await db.execute(select(func.count(Review.id)))
        total = count_result.scalar() or 0
        total_pages = max(1, math.ceil(total / page_size))

        offset = (page - 1) * page_size
        stmt = (
            select(Review)
            .order_by(desc(Review.created_at))
            .offset(offset)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        reviews = result.scalars().all()

        return {
            "reviews": [
                {
                    "id": r.id,
                    "rating": r.rating,
                    "comment": r.comment,
                    "name": r.name,
                    "created_at": r.created_at.isoformat(),
                }
                for r in reviews
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }
    except Exception as e:
        print(f"Error fetching reviews: {str(e)}")
        return {"reviews": [], "total": 0, "page": 1, "page_size": 10, "total_pages": 1}


@app.post("/reviews")
async def submit_review(
    request: ReviewSubmitRequest,
    req: Request,
    db: AsyncSession = Depends(get_db),
):
    uid = _get_uid_from_request(req)
    if not uid:
        raise HTTPException(status_code=401, detail="You must be logged in to submit a review.")

    # Look up the authenticated user
    user = (
        await db.execute(select(User).where(User.uid == uid))
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")

    # Validate the submitted email matches the authenticated user
    submitted_email = (request.email or "").strip().lower()
    if not submitted_email or "@" not in submitted_email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")
    if submitted_email != (user.email or "").strip().lower():
        raise HTTPException(status_code=403, detail="The email address does not match your account.")

    # Validate rating
    if not isinstance(request.rating, int) or request.rating < 1 or request.rating > 5:
        raise HTTPException(status_code=422, detail="Rating must be an integer between 1 and 5.")

    # Validate comment
    comment = (request.comment or "").strip()
    if not comment:
        raise HTTPException(status_code=422, detail="A comment is required.")
    if len(comment) > 2000:
        raise HTTPException(status_code=422, detail="Comment must be 2000 characters or fewer.")

    # Profanity / offensive content check
    is_clean, profanity_msg = check_profanity(comment)
    if not is_clean:
        raise HTTPException(status_code=422, detail=profanity_msg)

    review = Review(
        user_id=uid,
        email=submitted_email,
        name=user.name,
        rating=request.rating,
        comment=comment,
    )
    db.add(review)
    await db.commit()

    return {"message": "Review submitted successfully.", "status": "success"}
