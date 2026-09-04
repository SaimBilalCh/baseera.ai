"""Fact verification pipeline orchestrator.

Media file -> Deepgram transcript -> Groq LLM claim extraction -> SerpApi search
-> Groq LLM evidence-based verification -> structured verdicts -> overall result.

Also detects and verifies notable content (religious scripture, attributed
quotes, poetry, historical references) that are not factual claims but are
important to surface to the user.

Design notes:
- Every external call is isolated; failure of one service NEVER fabricates a
  verdict. Search/verify failures for a claim degrade to ``UNVERIFIABLE`` with
  a clear ``limitations`` note; hard pipeline failures return a non-available
  module with ``state`` + ``reason``.
- Only high/medium importance claims are searched/verified first, capped at
  ``FACT_CHECK_MAX_CLAIMS``.
- Notable content is verified in parallel with claims (up to
  ``NOTABLE_CONTENT_MAX_ITEMS``).
- The overall result is computed deterministically from claim outcomes so it
  stays transparent and explainable (no LLM variability).
"""
import asyncio
import json
import logging
import os
from typing import Callable, List, Optional

from app.core.config import settings
from app.services.fact_check.schemas import (
    FactCheckReport,
    NotableContentVerdict,
    OverallResult,
    VerdictItem,
)
from app.services.fact_check.deepgram_transcriber import transcribe
from app.services.fact_check.claim_extractor import extract_claims
from app.services.fact_check.web_searcher import search
from app.services.fact_check.verifier import verify_claim
from app.services.fact_check.notable_content_verifier import verify_notable_content

logger = logging.getLogger(__name__)

_IMPORTANCE_WEIGHT = {"high": 3, "medium": 2, "low": 1}

StatusLabels = {
    "MOSTLY SUPPORTED": "MOSTLY SUPPORTED",
    "MOSTLY REFUTED": "MOSTLY REFUTED",
    "MIXED / PARTIALLY MISLEADING": "MIXED / PARTIALLY MISLEADING",
    "INSUFFICIENT EVIDENCE": "INSUFFICIENT EVIDENCE",
    "NO FACT-CHECKABLE CLAIMS": "NO FACT-CHECKABLE CLAIMS",
}


async def run_fact_check(
    media_path: str,
    progress_callback: Optional[Callable[[str, int], None]] = None,
    job_dir: Optional[str] = None,
) -> dict:
    """Run the full pipeline and return a ``FactCheckReport`` dict (never raises).

    When ``job_dir`` is supplied, the transcript is saved alongside the other
    job artifacts as ``transcript.json`` (and a plain-text ``transcript.txt``).
    """
    def _progress(step: str, pct: int):
        if progress_callback is not None:
            try:
                progress_callback(step, int(max(0, min(100, pct))))
            except Exception:
                pass

    def _state(stage: str, state: str, detail: str = ""):
        import time as _time
        ts = _time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[FactCheck] {ts} stage={stage} state={state} {detail}".rstrip())

    _state("pipeline", "start", f"media={os.path.basename(media_path) if media_path else ''}")

    if not settings.DEEPGRAM_API_KEY.strip():
        _state("transcription", "error", "DEEPGRAM_API_KEY not configured")
        return FactCheckReport(
            available=False, state="error", stage="transcription",
            reason="DEEPGRAM_API_KEY is not configured",
        ).model_dump()

    # ---- Step 1: Transcription (Deepgram) --------------------------------
    _progress("Fact check: transcribing speech (Deepgram)", 45)
    _state("transcription", "running", "calling Deepgram")
    try:
        transcription = await transcribe(media_path)
    except Exception as e:
        logger.warning("[FactCheck] Transcription failed: %s", e)
        _state("transcription", "failed", str(e))
        return FactCheckReport(
            available=False, state="transcription_failed", stage="transcription",
            reason=str(e),
        ).model_dump()
    _state("transcription", "done",
           f"language={transcription.get('language')} "
           f"duration={transcription.get('duration_seconds')}s "
           f"text_len={len((transcription.get('text') or '').strip())}")

    if job_dir:
        _save_transcript(job_dir, transcription)

    transcript_text = transcription.get("text", "")
    if not transcript_text.strip():
        _state("extraction", "empty", "no speech detected")
        return FactCheckReport(
            available=True, state="empty_transcript", stage="transcription",
            transcript="", language=transcription.get("language"),
            duration_seconds=transcription.get("duration_seconds"),
            overall_result=OverallResult(
                status=StatusLabels["NO FACT-CHECKABLE CLAIMS"],
                explanation="The audio track contained no detectable speech, so there were no factual claims to verify.",
                claims_checked=0, supported=0, refuted=0, mixed=0, unverifiable=0,
            ),
        ).model_dump()

    # ---- Step 2: Claim + notable content extraction (Groq LLM) ---------------
    _progress("Fact check: extracting factual claims", 52)
    _state("extraction", "running", "calling Groq")
    try:
        extraction = await extract_claims(transcript_text)
    except Exception as e:
        logger.warning("[FactCheck] Claim extraction failed: %s", e)
        _state("extraction", "failed", str(e))
        return FactCheckReport(
            available=False, state="claim_extraction_failed", stage="claim_extraction",
            reason=str(e), transcript=transcript_text,
            language=transcription.get("language"),
            duration_seconds=transcription.get("duration_seconds"),
        ).model_dump()

    extracted_claims = extraction.get("claims") or []
    extracted_notable = extraction.get("notable_content") or []
    _state("extraction", "done",
           f"claims={len(extracted_claims)} notable={len(extracted_notable)}")

    has_claims = len(extracted_claims) > 0
    has_notable = len(extracted_notable) > 0

    if not has_claims and not has_notable:
        _state("extraction", "no_content", "no claims and no notable content")
        return FactCheckReport(
            available=True, state="no_claims", stage="claim_extraction",
            transcript=transcript_text,
            language=transcription.get("language"),
            duration_seconds=transcription.get("duration_seconds"),
            overall_result=OverallResult(
                status=StatusLabels["NO FACT-CHECKABLE CLAIMS"],
                explanation="The speech contained no reasonably verifiable factual claims and no notable content (religious scripture, attributed quotes, poetry, etc.).",
                claims_checked=0, supported=0, refuted=0, mixed=0, unverifiable=0,
            ),
        ).model_dump()

    # ---- Step 3: Rank claims (high -> medium -> low) and cap the workload --
    order = {"high": 0, "medium": 1, "low": 2}
    extracted_claims.sort(key=lambda c: (order.get(c.get("importance", "medium"), 1), 0))
    capped_claims = extracted_claims[: settings.FACT_CHECK_MAX_CLAIMS]

    # Cap notable content
    extracted_notable.sort(key=lambda n: (order.get(n.get("importance", "medium"), 1), 0))
    capped_notable = extracted_notable[: settings.NOTABLE_CONTENT_MAX_ITEMS]

    _state("verification", "starting",
           f"claims_to_verify={len(capped_claims)} notable_to_verify={len(capped_notable)}")

    _progress("Fact check: searching for evidence", 55)

    # ---- Step 4: Search + verify claims IN PARALLEL ------------------------
    # Each claim is one SerpApi search + one Groq LLM verification. Running these
    # concurrently (like notable content) collapses N sequential round-trips into
    # roughly a single round-trip's latency, which is the dominant fact-check cost.
    claim_tasks = [
        _verify_claim_parallel(claim_meta, f"C{i + 1}")
        for i, claim_meta in enumerate(capped_claims)
    ]
    claim_results = await asyncio.gather(*claim_tasks, return_exceptions=True)
    verdicts: list[VerdictItem] = []
    for r in claim_results:
        if isinstance(r, Exception):
            logger.warning("[FactCheck] Claim verification failed: %s", r)
            continue
        if r is not None:
            verdicts.append(r)

    # ---- Step 5: Notable content verification (parallel) ------------------
    notable_verdicts: list[NotableContentVerdict] = []
    if has_notable and settings.NOTABLE_CONTENT_ENABLED:
        _progress("Fact check: verifying notable content", 80)
        tasks = []
        for idx, item_meta in enumerate(capped_notable):
            content_id = f"N{idx + 1}"
            tasks.append(_verify_notable(item_meta, content_id))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, Exception):
                logger.warning("[FactCheck] Notable content verification failed: %s", r)
                continue
            if r is not None:
                notable_verdicts.append(r)

    # ---- Step 6: Overall result (deterministic) --------------------------
    _progress("Fact check: computing overall result", 88)
    overall = _compute_overall(verdicts)
    _state("verification", "done",
           f"verified_claims={len(verdicts)} "
           f"supported={overall.supported} refuted={overall.refuted} "
           f"mixed={overall.mixed} unverifiable={overall.unverifiable} | "
           f"notable_verified={len(notable_verdicts)}")
    _state("pipeline", "completed", f"overall_status={overall.status}")

    return FactCheckReport(
        available=True, state="completed", stage="completed",
        transcript=transcript_text,
        language=transcription.get("language"),
        duration_seconds=transcription.get("duration_seconds"),
        claims=[v for v in verdicts],
        overall_result=overall,
        notable_content=notable_verdicts,
    ).model_dump()


async def _verify_claim_parallel(claim_meta: dict, claim_id: str) -> Optional[VerdictItem]:
    """Search + verify a single claim, degrading gracefully (used in parallel)."""
    claim_text = claim_meta.get("claim", "")
    language = claim_meta.get("language", "English")
    search_query = claim_meta.get("search_query") or claim_text

    results: list = []
    search_failed_reason: Optional[str] = None
    try:
        results = await search(search_query, language)
    except Exception as e:
        search_failed_reason = str(e)
        logger.warning("[FactCheck] Search failed for %s: %s", claim_id, e)

    if search_failed_reason is not None:
        return _unverifiable_claim(
            claim_id, claim_meta,
            explanation="Could not retrieve independent web evidence for this claim, so it could not be verified.",
            limitations=f"Web search failed: {search_failed_reason}",
        )

    if not results:
        return _unverifiable_claim(
            claim_id, claim_meta,
            explanation="No useful web search results were found for this claim, so there is insufficient evidence to verify it.",
            limitations="Search returned no relevant results; try again later or provide a different phrasing.",
        )

    try:
        verification = await verify_claim(claim_text, results, language)
    except Exception as e:
        logger.warning("[FactCheck] Verification failed for %s: %s", claim_id, e)
        return _unverifiable_claim(
            claim_id, claim_meta,
            explanation="The claim could not be verified because the evidence-evaluation step failed.",
            limitations=f"Evidence evaluation failed: {e}",
        )

    return VerdictItem(
        claim_id=claim_id,
        claim=claim_text,
        language=language,
        search_query=search_query,
        importance=claim_meta.get("importance", "medium"),
        verdict=verification.get("verdict", "UNVERIFIABLE"),
        confidence=verification.get("confidence", 0),
        explanation=verification.get("explanation", ""),
        key_evidence=verification.get("key_evidence", []),
        limitations=verification.get("limitations", ""),
    )


def _save_transcript(job_dir: str, transcription: dict) -> None:
    """Persist the transcript as a job artifact alongside video/metadata/frames."""
    try:
        os.makedirs(job_dir, exist_ok=True)
        text = (transcription.get("text") or "").strip()
        payload = {
            "text": text,
            "language": transcription.get("language"),
            "duration_seconds": transcription.get("duration_seconds"),
            "words": transcription.get("words") or [],
            "segments": transcription.get("segments") or [],
            "source_model": settings.DEEPGRAM_MODEL,
        }
        json_path = os.path.join(job_dir, "transcript.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        txt_path = os.path.join(job_dir, "transcript.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(text)

        print(f"[FactCheck] Saved transcript artifact: {json_path} "
              f"({len(text)} chars, {len(payload['words'])} words)")
    except Exception as e:
        logger.warning("[FactCheck] Failed to save transcript artifact to %s: %s", job_dir, e)
        print(f"[FactCheck] WARN: could not save transcript artifact: {e}")


async def _verify_notable(item_meta: dict, content_id: str) -> Optional[NotableContentVerdict]:
    """Search + verify a single notable content item, degrading gracefully."""
    text = item_meta.get("text", "")
    search_query = item_meta.get("search_query") or text
    language = item_meta.get("language", "English")

    try:
        results = await search(search_query, language)
    except Exception as e:
        logger.warning("[FactCheck] Notable content search failed for %s: %s", content_id, e)
        return _notable_unverifiable(
            content_id, item_meta,
            explanation="Could not retrieve independent web evidence to check this content.",
            limitations=f"Web search failed: {e}",
        )

    if not results:
        return _notable_unverifiable(
            content_id, item_meta,
            explanation="No useful web search results were found to verify this content.",
            limitations="Search returned no relevant results; try again later or provide a different phrasing.",
        )

    try:
        verification = await verify_notable_content(item_meta, results, language)
    except Exception as e:
        logger.warning("[FactCheck] Notable content verification failed for %s: %s", content_id, e)
        return _notable_unverifiable(
            content_id, item_meta,
            explanation="This content could not be verified because the evaluation step failed.",
            limitations=f"Evaluation failed: {e}",
        )

    return NotableContentVerdict(
        content_id=content_id,
        content_type=item_meta.get("content_type", "other"),
        content_subtype=item_meta.get("content_subtype"),
        text=text,
        attribution=item_meta.get("attribution"),
        status=verification.get("status", "UNVERIFIABLE"),
        confidence=verification.get("confidence", 0),
        explanation=verification.get("explanation", ""),
        key_evidence=verification.get("key_evidence", []),
        limitations=verification.get("limitations", ""),
    )


def _notable_unverifiable(content_id: str, item_meta: dict, *, explanation: str, limitations: str) -> NotableContentVerdict:
    return NotableContentVerdict(
        content_id=content_id,
        content_type=item_meta.get("content_type", "other"),
        content_subtype=item_meta.get("content_subtype"),
        text=item_meta.get("text", ""),
        attribution=item_meta.get("attribution"),
        status="UNVERIFIABLE",
        confidence=50,
        explanation=explanation,
        key_evidence=[],
        limitations=limitations,
    )


def _unverifiable_claim(claim_id: str, claim_meta: dict, *, explanation: str, limitations: str) -> VerdictItem:
    return VerdictItem(
        claim_id=claim_id,
        claim=claim_meta.get("claim", ""),
        language=claim_meta.get("language", "Unknown"),
        search_query=claim_meta.get("search_query", ""),
        importance=claim_meta.get("importance", "medium"),
        verdict="UNVERIFIABLE",
        confidence=50,
        explanation=explanation,
        key_evidence=[],
        limitations=limitations,
    )


def _compute_overall(verdicts: list[VerdictItem]) -> OverallResult:
    """Aggregate claim outcomes into a single verdict label + explanation."""
    counts = {"SUPPORTED": 0, "REFUTED": 0, "MIXED": 0, "UNVERIFIABLE": 0}
    weights = {"SUPPORTED": 0.0, "REFUTED": 0.0, "MIXED": 0.0, "UNVERIFIABLE": 0.0}
    total_weight = 0.0
    important_supported = 0
    important_refuted = 0

    for v in verdicts:
        label = v.verdict if v.verdict in counts else "UNVERIFIABLE"
        counts[label] += 1
        w = _IMPORTANCE_WEIGHT.get(v.importance, 1)
        weights[label] += w
        total_weight += w
        if v.importance == "high":
            if label == "SUPPORTED":
                important_supported += 1
            elif label == "REFUTED":
                important_refuted += 1

    supported = counts["SUPPORTED"]
    refuted = counts["REFUTED"]
    mixed = counts["MIXED"]
    unverifiable = counts["UNVERIFIABLE"]
    checked = len(verdicts)

    if checked == 0 or total_weight == 0:
        return OverallResult(
            status=StatusLabels["NO FACT-CHECKABLE CLAIMS"],
            explanation="No factual claims were available to verify.",
            claims_checked=checked, supported=supported, refuted=refuted,
            mixed=mixed, unverifiable=unverifiable,
        )

    ws = weights["SUPPORTED"] / total_weight
    wr = weights["REFUTED"] / total_weight
    wm = weights["MIXED"] / total_weight
    wu = weights["UNVERIFIABLE"] / total_weight

    status = StatusLabels["MIXED / PARTIALLY MISLEADING"]
    if supported >= 1 and ws >= 0.6 and wr + wm <= 0.2:
        status = StatusLabels["MOSTLY SUPPORTED"]
    elif refuted >= 1 and wr >= 0.5 and wr > ws:
        status = StatusLabels["MOSTLY REFUTED"]
    elif wu >= 0.6 and ws + wr < 0.4:
        status = StatusLabels["INSUFFICIENT EVIDENCE"]
    elif supported >= 1 and ws >= 0.5 and refuted == 0 and wm <= 0.3:
        status = StatusLabels["MOSTLY SUPPORTED"]

    parts = [f"{checked} claim{'s' if checked != 1 else ''} were checked: "
             f"{supported} supported, {refuted} refuted, {mixed} mixed, {unverifiable} unverifiable."]
    if status == StatusLabels["MOSTLY SUPPORTED"]:
        parts.append("The balance of reliable evidence supports the video's factual statements.")
    elif status == StatusLabels["MOSTLY REFUTED"]:
        parts.append("The reliable evidence contradicts the video's key factual statements.")
    elif status == StatusLabels["INSUFFICIENT EVIDENCE"]:
        parts.append("Most claims could not be confirmed or contradicted due to a lack of reliable independent evidence.")
    else:
        parts.append("The video contains a mixture of accurate, inaccurate and unverifiable statements and should not be treated as fully reliable.")

    if important_supported and important_refuted:
        parts.append(f"Note: {important_supported} high-importance claim(s) were supported while {important_refuted} high-importance claim(s) were refuted.")

    return OverallResult(
        status=status,
        explanation=" ".join(parts),
        claims_checked=checked,
        supported=supported, refuted=refuted, mixed=mixed, unverifiable=unverifiable,
    )