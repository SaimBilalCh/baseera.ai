"""Data models for the Fact Verification pipeline.

These mirror the structured JSON contract documented for the Baseera AI fact
checking module so the response shape stays stable for the frontend.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class TranscriptionResult(BaseModel):
    """Normalised output of the Deepgram transcription step."""
    text: str = ""
    language: Optional[str] = None
    duration_seconds: Optional[float] = None
    words: List[dict] = Field(default_factory=list)
    segments: List[dict] = Field(default_factory=list)


class ClaimItem(BaseModel):
    """A single factual claim extracted from the transcript."""
    claim_id: str
    claim: str
    language: str
    search_query: str
    importance: str = "medium"


class EvidenceSource(BaseModel):
    """A cited evidence source backing a verdict."""
    source_title: str
    source_domain: str
    source_url: str
    source_quality: str = "medium"
    relevance: str = ""


class VerdictItem(BaseModel):
    """Evidence-based verdict returned for one claim."""
    claim_id: str
    claim: str
    language: str = "Unknown"
    search_query: str = ""
    importance: str = "medium"
    verdict: str
    confidence: int = Field(ge=0, le=100)
    explanation: str = ""
    key_evidence: List[EvidenceSource] = Field(default_factory=list)
    limitations: str = ""


class OverallResult(BaseModel):
    """Overall assessment of the video's factual content."""
    status: str
    explanation: str = ""
    claims_checked: int = 0
    supported: int = 0
    refuted: int = 0
    mixed: int = 0
    unverifiable: int = 0


class NotableContentItem(BaseModel):
    """Notable content detected in transcript (not a factual claim).

    This captures religious scripture, attributed quotes, poetry, historical
    references, and other non-claim content that is important to surface
    to the user. Each item is verified independently for accuracy.
    """
    content_id: str
    content_type: str  # religious_scripture | attributed_quote | poetry_literature | historical_reference | legal_regulatory | cultural_proverb | other
    content_subtype: Optional[str] = None  # e.g., quranic_verse, bible_verse, classical_poetry
    text: str  # verbatim text
    attribution: Optional[str] = None  # claimed author/source
    context: str = ""  # surrounding sentence
    language: str = "Unknown"
    search_query: str = ""
    importance: str = "medium"


class NotableContentVerdict(BaseModel):
    """Verification result for notable content.

    Unlike factual claims (SUPPORTED/REFUTED), notable content uses
    ACCURATE/INACCURATE to reflect that we're checking textual accuracy,
    not truthfulness of a claim.
    """
    content_id: str
    content_type: str
    content_subtype: Optional[str] = None
    text: str
    attribution: Optional[str] = None
    status: str  # ACCURATE | INACCURATE | UNVERIFIABLE | NEEDS_CONTEXT
    confidence: int = Field(ge=0, le=100)
    explanation: str = ""
    key_evidence: List[EvidenceSource] = Field(default_factory=list)
    limitations: str = ""


class FactCheckReport(BaseModel):
    """Full fact-check payload attached to the analysis report.

    ``available`` marks whether the pipeline produced usable results. When an
    external service fails we return ``available=False`` with a ``state`` and
    ``reason`` instead of fabricating a verdict.
    """
    available: bool = False
    state: str = "not_run"
    stage: str = ""
    reason: Optional[str] = None

    transcript: str = ""
    language: Optional[str] = None
    duration_seconds: Optional[float] = None

    claims: List[VerdictItem] = Field(default_factory=list)
    overall_result: Optional[OverallResult] = None

    notable_content: List[NotableContentVerdict] = Field(default_factory=list)