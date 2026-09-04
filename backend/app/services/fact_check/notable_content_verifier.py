"""Verification of notable content (non-claim but important) via the LLM.

Unlike claim verification (SUPPORTED/REFUTED/MIXED/UNVERIFIABLE), notable
content deals with scripture, quotations, and references where the question is
not "is this true" but "is this text/attribution accurate". Verdicts:

- ACCURATE: the text/attribution matches the authoritative record.
- INACCURATE: the text is misquoted, the attribution is wrong, or the content
  is fabricated/misrepresented.
- NEEDS_CONTEXT: the text itself is accurate but is being used out of context
  or needs important context to be understood correctly.
- UNVERIFIABLE: no reliable independent source could be found.

This verifies textual/attributional accuracy, NOT theological or interpretive
truth. It is deliberately neutral across religions and content types.
"""
import json
from typing import List

from app.services.fact_check.llm_client import generate_json, LLMError

_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["ACCURATE", "INACCURATE", "NEEDS_CONTEXT", "UNVERIFIABLE"],
        },
        "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
        "explanation": {"type": "string"},
        "limitations": {"type": "string"},
        "key_evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source_title": {"type": "string"},
                    "source_domain": {"type": "string"},
                    "source_url": {"type": "string"},
                    "source_quality": {"type": "string", "enum": ["high", "medium", "low"]},
                    "relevance": {"type": "string"},
                },
                "required": ["source_title", "source_domain", "source_url", "source_quality", "relevance"],
            },
        },
    },
    "required": ["status", "confidence", "explanation", "limitations", "key_evidence"],
}

_STATUS_DEFINITIONS = """- ACCURATE: The text matches the authoritative/original source and the attribution (if any) is correct.
- INACCURATE: The text is misquoted or paraphrased inaccurately, the attribution is incorrect, or the content is fabricated/misattributed.
- NEEDS_CONTEXT: The text itself is accurate but is being used out of context, or substantial context is required for it to be understood correctly.
- UNVERIFIABLE: No reliable independent source could be found to confirm or refute the text/attribution."""

_PROMPT_TEMPLATE = """You are a careful content-verification analyst. You check whether notable content (scripture, quotations, poetry, references) is reproduced accurately and attributed correctly. You are strictly neutral across all religions, cultures, and topics.

CONTENT TYPE: {content_type}
CONTENT SUBTYPE: {content_subtype}
ATTRIBUTION (claimed source/author): {attribution}
TEXT: {text}
CONTEXT: {context}

SEARCH RESULTS (JSON):
{evidence_json}

STATUS DEFINITIONS:
{status_definitions}

IMPORTANT RULES:
1. Your task is to verify TEXTUAL AND ATTRIBUTIONAL ACCURACY, not theological, moral, or interpretive truth. Do not judge whether the content's message is "right"; only whether it is accurately quoted and attributed.
2. Base your assessment ONLY on the provided web-search evidence, not on your internal knowledge.
3. For religious scripture: check whether the text matches the canonical verse/passage and whether the book/surah/chapter/verse reference (if given) is correct. A verse can be ACCURATE even if you cannot personally confirm its meaning.
4. For attributed quotes: check whether the quote is genuinely attributed to the stated person in credible sources. Many famous quotes are misattributed — flag INACCURATE if the attribution is wrong or disputed.
5. For poetry/literature: check whether the lines match the known original and the stated author.
6. If the text is accurate but the speaker is using it in a way that is misleading or out of context, use NEEDS_CONTEXT and explain.
7. Prefer authoritative sources: official religious bodies, academic institutions, museums, publisher-verified editions, reputable reference works. Be cautious with anonymous blogs and social media.
8. NEVER invent evidence, sources, URLs, or quotations. Only cite sources that appear in the provided search results.
9. If evidence is insufficient or unreliable, use UNVERIFIABLE rather than guessing.
10. The explanation must clearly connect the evidence to the status.

For every cited source set source_quality to exactly one of: high | medium | low.

Return JSON:
{{"status": "ACCURATE|INACCURATE|NEEDS_CONTEXT|UNVERIFIABLE", "confidence": 0-100, "explanation": "...", "limitations": "...", "key_evidence": [{{"source_title": "...", "source_domain": "...", "source_url": "...", "source_quality": "high|medium|low", "relevance": "..."}}]}}
"""


async def verify_notable_content(item_meta: dict, search_results: List[dict], content_language: str = "English") -> dict:
    """Return a raw verification dict for one notable content item.

    ``item_meta`` is the notable-content dict produced by the extractor
    (fields: content_type, content_subtype, text, attribution, context).
    """
    prompt = _PROMPT_TEMPLATE
    prompt = prompt.replace("{content_type}", str(item_meta.get("content_type", "other")))
    prompt = prompt.replace("{content_subtype}", str(item_meta.get("content_subtype") or ""))
    prompt = prompt.replace("{attribution}", str(item_meta.get("attribution") or "None stated"))
    prompt = prompt.replace("{text}", str(item_meta.get("text", "")))
    prompt = prompt.replace("{context}", str(item_meta.get("context") or ""))
    prompt = prompt.replace("{evidence_json}", json.dumps(search_results, ensure_ascii=False, indent=2))
    prompt = prompt.replace("{status_definitions}", _STATUS_DEFINITIONS)

    data = await generate_json(prompt, _SCHEMA)

    status = str(data.get("status", "UNVERIFIABLE")).strip().upper()
    if status not in ("ACCURATE", "INACCURATE", "NEEDS_CONTEXT", "UNVERIFIABLE"):
        status = "UNVERIFIABLE"

    raw_confidence = data.get("confidence")
    try:
        confidence = int(raw_confidence)
    except (TypeError, ValueError):
        confidence = 0
    confidence = max(0, min(100, confidence))

    key_evidence = []
    for item in data.get("key_evidence") or []:
        if not isinstance(item, dict):
            continue
        url = (item.get("source_url") or "").strip()
        title = (item.get("source_title") or "").strip()
        if not url and not title:
            continue
        quality = str(item.get("source_quality", "medium")).strip().lower()
        if quality not in ("high", "medium", "low"):
            quality = "medium"
        domain = (item.get("source_domain") or "").strip()
        if not domain:
            try:
                from urllib.parse import urlparse
                host = urlparse(url).netloc
                domain = host[4:] if host.startswith("www.") else host
            except Exception:
                domain = ""
        key_evidence.append({
            "source_title": title,
            "source_domain": domain,
            "source_url": url,
            "source_quality": quality,
            "relevance": (item.get("relevance") or "").strip(),
        })

    return {
        "status": status,
        "confidence": confidence,
        "explanation": (data.get("explanation") or "").strip(),
        "limitations": (data.get("limitations") or "").strip(),
        "key_evidence": key_evidence,
    }
