"""Web evidence retrieval via SerpApi (Google search).

For a given ``search_query`` we fetch the top organic results and normalise them
to ``{title, url, domain, snippet, position}``. Ranking itself is NOT treated as
evidence of truth — that decision is left to the verification step, which judges
source quality on its own terms.
"""
import asyncio
from typing import List, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import settings

# A single persistent, pooled HTTP client shared across all searches. Creating a
# fresh AsyncClient per request adds TLS/connection-setup latency to every call;
# reusing one client keeps connections alive across the whole fact-check run.
_client: Optional[httpx.AsyncClient] = None
_client_lock = asyncio.Lock()


async def _get_client() -> httpx.AsyncClient:
    """Return a lazily-created, shared AsyncClient (process-wide)."""
    global _client
    async with _client_lock:
        if _client is None:
            timeout_s = settings.FACT_CHECK_REQUEST_TIMEOUT
            _client = httpx.AsyncClient(
                timeout=timeout_s,
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=20),
            )
        return _client


# Claim language -> {hl, gl} so searches run against the correct locale.
_LOCALE = {
    "ur": ("ur", "pk"),
    "hi": ("hi", "in"),
    "pa": ("pa", "in"),
    "ar": ("ar", None),
    "bn": ("bn", "bd"),
    "en": ("en", "us"),
}


class SearchError(Exception):
    """Raised when SerpApi cannot return results (after retries)."""
    def __init__(self, message: str, *, code: str = "search_failed"):
        super().__init__(message)
        self.code = code


def _language_hints(language: str) -> Optional[dict]:
    lang_key = (language or "").strip().lower()
    if lang_key in _LOCALE:
        hl, gl = _LOCALE[lang_key]
        out = {"hl": hl}
        if gl:
            out["gl"] = gl
        return out
    for short, (hl, gl) in _LOCALE.items():
        if lang_key.startswith(short):
            out = {"hl": hl}
            if gl:
                out["gl"] = gl
            return out
    return None


def _normalize(results_list: list, query: str) -> List[dict]:
    normalized = []
    seen = set()
    for item in results_list or []:
        if not isinstance(item, dict):
            continue
        link = (item.get("link") or "").strip()
        if not link or not link.startswith("http"):
            continue
        if link in seen:
            continue
        seen.add(link)
        try:
            host = urlparse(link).netloc
            domain = host[4:] if host.startswith("www.") else host
        except Exception:
            domain = ""
        normalized.append({
            "title": (item.get("title") or "").strip(),
            "url": link,
            "domain": domain,
            "snippet": (item.get("snippet") or "").strip(),
            "position": int(item.get("position") or len(normalized) + 1),
            "query": query,
        })
    return normalized[: settings.FACT_CHECK_TOP_RESULTS]


async def search(query: str, language: str = "English") -> List[dict]:
    """Search the web via SerpApi and return up to ``FACT_CHECK_TOP_RESULTS`` results."""
    api_key = settings.SERP_API_KEY.strip()
    if not api_key:
        raise SearchError("SERP_API_KEY is not configured", code="missing_api_key")
    if not query.strip():
        raise SearchError("Empty search query", code="empty_query")

    params = {
        "engine": "google",
        "api_key": api_key,
        "q": query.strip(),
        "num": str(settings.FACT_CHECK_TOP_RESULTS),
    }
    hints = _language_hints(language)
    if hints:
        params.update(hints)

    url = "https://serpapi.com/search.json"
    client = await _get_client()

    last_error: Optional[Exception] = None
    for attempt in range(3):
        try:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                organic = data.get("organic_results") or []
                return _normalize(organic, query)
            if resp.status_code in (429, 500, 502, 503, 504):
                if attempt == 2:
                    raise SearchError(
                        f"SerpApi request failed after retries (HTTP {resp.status_code})",
                        code="rate_limit" if resp.status_code == 429 else "search_failed",
                    )
                await asyncio.sleep(2 ** attempt)
                continue
            raise SearchError(
                f"SerpApi request failed (HTTP {resp.status_code}): {resp.text[:200]}",
                code="search_failed",
            )
        except SearchError:
            raise
        except Exception as e:
            last_error = e
            if attempt == 2:
                raise SearchError(
                    f"SerpApi request failed: {e}", code="search_failed"
                ) from e
            await asyncio.sleep(2 ** attempt)

    raise SearchError(f"SerpApi request failed: {last_error}", code="search_failed")