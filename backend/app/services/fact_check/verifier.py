"""Evidence-based claim verification via the LLM.

Each claim is evaluated ONLY in light of the supplied SerpApi search results —
never bug freewheeling from the model's internal knowledge. Exactly four
verdicts are allowed. The confidence score reflects confidence in the VERDICT
based on the quality and consistency of the available evidence (0-100).
"""
import json
from typing import List

from app.services.fact_check.llm_client import generate_json, LLMError

_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {
            "type": "string",
            "enum": ["SUPPORTED", "REFUTED", "MIXED", "UNVERIFIABLE"],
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
    "required": ["verdict", "confidence", "explanation", "limitations", "key_evidence"],
}

_VERDICT_DEFINITIONS = """- SUPPORTED: The evidence directly supports the claim or establishes that it is substantially true.
- REFUTED: Reliable evidence directly contradicts the claim.
- MIXED: The claim contains both accurate and inaccurate elements, is partially true, or requires important context that makes a simple true/false verdict inappropriate.
- UNVERIFIABLE: There is insufficient reliable evidence to determine whether the claim is true or false."""

_PROMPT_TEMPLATE = """You are a professional fact-checker. Evaluate the claim below ONLY in light of the provided web-search evidence.

CLAIM:
{claim}

SEARCH RESULTS (JSON):
{evidence_json}

VERDICT DEFINITIONS:
{verdict_definitions}

IMPORTANT RULES:
1. Do not rely solely on your internal knowledge. Base the verdict on the external evidence provided.
2. Prefer authoritative and primary sources: government websites, official organizations, academic institutions, peer-reviewed research, official statistics, original documents, and reputable news organizations.
3. Be cautious with blogs, anonymous websites, social-media posts, and unsourced articles.
4. Do not assume a claim is true simply because a search result says so.
5. Consider publication dates for time-sensitive claims.
6. Carefully verify names, dates, numbers, percentages, locations, and quotations.
7. If reliable sources disagree, explain the disagreement and consider using MIXED.
8. If important context is missing from the claim, consider MIXED.
9. If evidence is insufficient, use UNVERIFIABLE rather than guessing.
10. NEVER invent evidence, sources, URLs, quotations, or statistics. Only cite sources that appear in the provided search results.
11. The explanation must clearly connect the evidence to the verdict.

For every cited source set source_quality to exactly one of: high | medium | low.

Return JSON:
{{"verdict": "SUPPORTED|REFUTED|MIXED|UNVERIFIABLE", "confidence": 0-100, "explanation": "...", "limitations": "...", "key_evidence": [{{"source_title": "...", "source_domain": "...", "source_url": "...", "source_quality": "high|medium|low", "relevance": "..."}}]}}
"""


async def verify_claim(claim_text: str, search_results: List[dict], claim_language: str = "English") -> dict:
    """Return a raw verification dict for one claim using the given evidence."""
    prompt = _PROMPT_TEMPLATE.replace("{claim}", claim_text)
    prompt = prompt.replace("{evidence_json}", json.dumps(search_results, ensure_ascii=False, indent=2))
    prompt = prompt.replace("{verdict_definitions}", _VERDICT_DEFINITIONS)

    data = await generate_json(prompt, _SCHEMA)

    verdict = str(data.get("verdict", "UNVERIFIABLE")).strip().upper()
    if verdict not in ("SUPPORTED", "REFUTED", "MIXED", "UNVERIFIABLE"):
        verdict = "UNVERIFIABLE"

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
        "verdict": verdict,
        "confidence": confidence,
        "explanation": (data.get("explanation") or "").strip(),
        "limitations": (data.get("limitations") or "").strip(),
        "key_evidence": key_evidence,
    }