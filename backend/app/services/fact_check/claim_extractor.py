"""Factual claim and notable content extraction from a transcript via the LLM.

Extracts two categories of content:

1. **Factual claims** — statements that can be verified against external evidence.
   Opinions, preferences, questions, predictions, jokes, sarcasm, greetings,
   emotional statements, or overly vague statements are excluded. Multi-claim
   sentences are split.

2. **Notable content** — non-claim content that is important to surface:
   religious scripture, attributed quotes, poetry, historical references,
   legal citations, proverbs, etc. This content cannot be fact-checked as a
   claim, but may be misquoted, misattributed, or used out of context.

The search query is optimised for SerpApi. All text is preserved verbatim.
"""
from typing import List

from app.core.config import settings
from app.services.fact_check.llm_client import generate_json, LLMError

_SCHEMA = {
    "type": "object",
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim": {"type": "string"},
                    "language": {"type": "string"},
                    "search_query": {"type": "string"},
                    "importance": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["claim", "language", "search_query", "importance"],
            },
        },
        "notable_content": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "content_type": {
                        "type": "string",
                        "enum": [
                            "religious_scripture",
                            "attributed_quote",
                            "poetry_literature",
                            "historical_reference",
                            "legal_regulatory",
                            "cultural_proverb",
                            "other",
                        ],
                    },
                    "content_subtype": {"type": "string"},
                    "text": {"type": "string"},
                    "attribution": {"type": "string"},
                    "context": {"type": "string"},
                    "language": {"type": "string"},
                    "search_query": {"type": "string"},
                    "importance": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["content_type", "text", "language", "search_query", "importance"],
            },
        },
    },
    "required": ["claims", "notable_content"],
}

_PROMPT_TEMPLATE = """You are a professional content analyst. Analyse the video transcript below and extract TWO categories of content.

NOTE: The transcript may be an excerpt of a longer recording (middle portions may be omitted and replaced by an "[...]" marker). Extract claims and notable content only from the text that is present; do not invent content from omitted parts.

=== CATEGORY 1: FACTUAL CLAIMS ===
Extract statements that can be verified against external evidence.

RULES:
1. Extract ONLY statements that can reasonably be verified against external evidence.
2. Do NOT extract: opinions, personal preferences, questions, predictions, jokes, sarcasm, greetings, emotional statements, or statements too vague to verify.
3. If ONE sentence contains multiple independent factual claims, split them into separate claims.
4. Preserve the ORIGINAL wording of each claim in its original language. Do NOT translate, paraphrase to correct, or "fix" the claim using your own knowledge.
5. For every claim generate:
   - claim: the original claim text (or a faithful verbatim fragment of it)
   - language: the language of the claim (e.g. English, Urdu, Hindi, Arabic, Punjabi)
   - search_query: a search-engine-optimised query (in the claim's language or English) containing the important entities, dates, locations, numbers, organizations and events needed to find reliable evidence. Do not invent facts not present in the claim.
   - importance: high (specific, verifiable, consequential, controversial, likely to contain misinformation) | medium | low
6. Prioritise claims that are specific, verifiable, consequential, controversial, or likely to contain misinformation.
7. If there are no fact-checkable claims, return an empty claims array.

=== CATEGORY 2: NOTABLE CONTENT ===
Detect content that is NOT a factual claim but IS important to surface to the user. This includes:

A. Religious scripture (any religion):
   - Quranic verses (with surah/ayah reference if identifiable)
   - Bible verses (with book/chapter/verse)
   - Vedic verses, Torah passages, Buddhist sutras, etc.
   - Religious prayers, supplications, or invocations

B. Attributed quotes:
   - Famous quotes attributed to historical figures, leaders, philosophers, scientists
   - Proverbs or sayings attributed to specific people
   - "As X once said..." or similar attributions

C. Poetry and literature:
   - Classical poetry (Ghalib, Rumi, Shakespeare, etc.)
   - Modern poetry or literary excerpts
   - Song lyrics (if well-known)

D. Historical references:
   - References to specific historical events
   - Citations of historical figures

E. Legal/regulatory citations:
   - References to specific laws, regulations, or legal codes

F. Cultural proverbs:
   - Well-known sayings or proverbs from any culture

RULES FOR NOTABLE CONTENT:
1. Preserve the EXACT original wording. Do NOT correct, translate, or paraphrase.
2. If someone is ATTRIBUTING content to a source (e.g., "the Quran says..." or "Einstein said..."), extract it even if the attribution may be incorrect — the verification step will check accuracy.
3. For each item generate:
   - content_type: one of the categories above (religious_scripture | attributed_quote | poetry_literature | historical_reference | legal_regulatory | cultural_proverb | other)
   - content_subtype: more specific classification (e.g., "quranic_verse", "bible_verse", "classical_poetry", "proverb")
   - text: the verbatim text
   - attribution: the claimed author/source (if any)
   - context: the surrounding sentence or context
   - language: the language
   - search_query: a search query to verify the accuracy/attribution of this content
   - importance: high (widely shared, likely to be misquoted, high emotional significance) | medium | low
4. If there is no notable content, return an empty notable_content array.

TRANSCRIPT:
{transcript}

Return the response as valid JSON in this exact shape:
{{"claims": [...], "notable_content": [...]}}

OUTPUT LIMIT: Return AT MOST 4 claims and AT MOST 4 notable_content items,
prioritised by importance. Never exceed these counts.
"""

_NOTE_MARKER = "\n\n[... transcript excerpt continues; omitted further content ...] "


def _rolling_excerpt(text: str, max_chars: int) -> tuple:
    """Return a ``(excerpt, omitted_chars)`` rolling window of ``text``.

    When ``text`` fits within ``max_chars`` the full text is returned unchanged and
    ``omitted_chars`` is 0. When it is longer, an excerpt is produced that keeps the
    opening ~60% of the budget (rounded back to the nearest word boundary) plus the
    closing ~40% (the most recent speech, which is often what is being discussed),
    dropping the middle. Splitting at word boundaries avoids cutting a word in half.
    """
    text = text or ""
    if max_chars <= 0 or len(text) <= max_chars:
        return text, 0

    head_budget = int(max_chars * 0.6)
    tail_budget = max(int(max_chars * 0.4), 0)

    # Head: up to head_budget chars, backed off to the last whitespace boundary.
    head = text[:head_budget]
    head = _cut_at_word_boundary(head)

    # Tail: the last tail_budget chars, advanced to the next whitespace boundary
    # so it starts at a word start.
    tail_start = max(len(text) - tail_budget, len(head))
    tail = text[tail_start:]
    tail = _advance_to_word_start(tail)

    excerpt = (head + "\n...\n" + tail).strip()
    omitted = len(text) - len(head) - len(tail)
    return excerpt, max(omitted, 0)


def _cut_at_word_boundary(s: str) -> str:
    """Trim ``s`` back to the previous whitespace so it ends a full word."""
    import re
    m = re.search(r"\s", s[::-1])
    if m:
        cut = len(s) - m.start()
        if cut < len(s):
            return s[:cut].rstrip()
    return s


def _advance_to_word_start(s: str) -> str:
    """Trim leading whitespace from ``s`` so it begins at a word start."""
    return s.lstrip()


async def extract_claims(transcript_text: str) -> dict:
    """Extract fact-checkable claims and notable content from the transcript text.

    Returns a dict with two keys:
    - ``claims``: list of raw claim dicts (without ``claim_id``); the orchestrator
      assigns ``C1..Cn`` ids in order.
    - ``notable_content``: list of raw notable content dicts (without ``content_id``);
      the orchestrator assigns ``N1..Nn`` ids in order.

    Only a rolling excerpt of the transcript is sent to the LLM (whose latency is
    proportional to input token count), so long transcripts do not slow extraction
    linearly. The excerpt keeps the opening section plus the most recent speech,
    joined by an explicit truncation marker that reports the omitted char count.

    Raises :class:`LLMError` on failure or empty lists when nothing is found.
    """
    excerpt, omitted = _rolling_excerpt(
        transcript_text or "", settings.FACT_CHECK_TRANSCRIPT_MAX_CHARS
    )
    if omitted > 0:
        excerpt = excerpt.rstrip() + _NOTE_MARKER + f"{omitted} "
    prompt = _PROMPT_TEMPLATE.replace("{transcript}", excerpt)

    data = await generate_json(prompt, _SCHEMA)

    # --- Clean claims ---
    raw_claims = data.get("claims") or []
    claims = []
    for c in raw_claims:
        if not isinstance(c, dict):
            continue
        claim_text = (c.get("claim") or "").strip()
        if not claim_text:
            continue
        importance = str(c.get("importance", "medium")).strip().lower()
        if importance not in ("high", "medium", "low"):
            importance = "medium"
        claims.append({
            "claim": claim_text,
            "language": (c.get("language") or "Unknown").strip() or "Unknown",
            "search_query": (c.get("search_query") or "").strip(),
            "importance": importance,
        })

    # --- Clean notable content ---
    raw_notable = data.get("notable_content") or []
    valid_types = {
        "religious_scripture", "attributed_quote", "poetry_literature",
        "historical_reference", "legal_regulatory", "cultural_proverb", "other",
    }
    notable = []
    for n in raw_notable:
        if not isinstance(n, dict):
            continue
        text = (n.get("text") or "").strip()
        if not text:
            continue
        content_type = (n.get("content_type") or "other").strip().lower()
        if content_type not in valid_types:
            content_type = "other"
        importance = str(n.get("importance", "medium")).strip().lower()
        if importance not in ("high", "medium", "low"):
            importance = "medium"
        notable.append({
            "content_type": content_type,
            "content_subtype": (n.get("content_subtype") or "").strip() or None,
            "text": text,
            "attribution": (n.get("attribution") or "").strip() or None,
            "context": (n.get("context") or "").strip(),
            "language": (n.get("language") or "Unknown").strip() or "Unknown",
            "search_query": (n.get("search_query") or "").strip(),
            "importance": importance,
        })

    return {"claims": claims, "notable_content": notable}