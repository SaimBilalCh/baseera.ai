# Fact Verification Pipeline

## 1. Purpose

The Fact Verification Pipeline evaluates the factual accuracy of spoken claims within video content. While the visual and audio detection modules address whether the media itself has been manipulated, the fact-checking pipeline addresses a complementary question: even if the video and audio are authentic, is the content truthful?

This module adds a "content truthfulness" dimension to the multimodal analysis, producing a comprehensive assessment that covers visual authenticity, audio authenticity, and factual accuracy.

## 2. Why Fact-Checking Was Considered

Deepfake detection identifies media manipulation but cannot determine whether the spoken content is truthful. A real video of a real person can contain false, misleading, or out-of-context claims. Fact-checking addresses this gap by:

1. Extracting factual claims from the transcription
2. Searching for corroborating or contradicting evidence
3. Producing a structured verdict with confidence scores

The integration of fact-checking completes the multimodal analysis framework:

| Dimension | Module | Addressed Question |
|---|---|---|
| Visual authenticity | Deepfake detector | Was the video face-swapped or manipulated? |
| AI generation | AI detector | Was the entire frame AI-generated? |
| Audio authenticity | Audio detector | Was the speech synthesized or cloned? |
| Content truthfulness | Fact-checking pipeline | Are the spoken claims factually accurate? |

## 3. Status: ✅ Implemented and Active

## 4. Architecture — 5-Stage Pipeline

The fact-checking pipeline consists of five sequential stages, each implemented as an independent module with well-defined inputs and outputs.

### Stage 1: Speech Transcription

**Module**: `services/fact_check/deepgram_transcriber.py`
**API**: Deepgram Nova-3

The pipeline begins by transcribing the video's audio track into text with word-level timestamps. This provides the raw textual input for claim extraction.

Full details on the transcription module, including language support, limitations, and error handling, are documented in `04_Speech_Transcription.md`.

### Stage 2: Content Extraction

**Module**: `services/fact_check/claim_extractor.py`
**Model**: Groq LLM (`openai/gpt-oss-120b` or `qwen/qwen3.8-27b`, configurable via `GROQ_MODEL`), a free + fast provider
**Temperature**: 0.0 (fully deterministic)

The content extraction stage processes the transcription text and identifies **two categories** of content in a single pass:

**Extraction optics**: LLM latency is proportional to input token count. Because the *full* transcript would make extraction slow for long videos, only a **rolling excerpt** is sent. The excerpt keeps the opening ~60% of the budget plus the most recent ~40% (joined by an explicit `[...]` marker reporting how much was omitted), rounded at word boundaries so words are never split. The budget is `FACT_CHECK_TRANSCRIPT_MAX_CHARS` (default 8000). This collapses long-transcript input cost to a bounded window while preserving the sections most likely to contain quoted/checkable claims. The pipeline still persists the **full** transcript (see the *Transcript Artifact* subsection); only the LLM extractor call sees the excerpt.

**A. Factual claims** — statements that can be verified against external evidence. The model extracts ONLY verifiable factual statements, explicitly filtering out:

- Opinions and subjective assessments
- Questions and rhetorical queries
- Jokes and humorous statements
- Predictions and speculative statements
- Emotional expressions

**B. Notable content** — non-claim content that is important to surface to the user even though it is not a verifiable factual claim. This includes religious scripture, attributed quotes, poetry, historical references, and legal citations. This addresses a key limitation of claim-only extraction: a video can contain a Quranic verse, a Bible passage, a famous quotation, or a cultural proverb that should not be silently dropped just because it is not a "verifiable factual claim."

**Notable content types detected** (religion-agnostic and domain-agnostic, for the general public):

| content_type | Examples |
|---|---|
| `religious_scripture` | Quranic verses, Bible verses, Vedic verses, prayers, supplications |
| `attributed_quote` | Quotes attributed to historical figures, philosophers, scientists |
| `poetry_literature` | Classical poetry, literary excerpts, well-known song lyrics |
| `historical_reference` | Citations of historical events or figures |
| `legal_regulatory` | References to specific laws or regulations |
| `cultural_proverb` | Well-known sayings or proverbs from any culture |
| `other` | Any other notable non-claim content |

**Output schema** (JSON) — now returns two arrays:

```json
{
  "claims": [
    {
      "claim": "string — the factual claim",
      "language": "string — ISO 639-1 language code",
      "search_query": "string — optimised web search query",
      "importance": "high | medium | low"
    }
  ],
  "notable_content": [
    {
      "content_type": "religious_scripture | attributed_quote | poetry_literature | historical_reference | legal_regulatory | cultural_proverb | other",
      "content_subtype": "string — optional, e.g. quranic_verse, bible_verse",
      "text": "string — the verbatim quotation",
      "attribution": "string — claimed author/source, or null",
      "context": "string — surrounding sentence",
      "language": "string — language of the content",
      "search_query": "string — query to verify accuracy/attribution",
      "importance": "high | medium | low"
    }
  ]
}
```

Both arrays can be empty independently. The pipeline proceeds if either contains content.

**Configuration**: Maximum 8 claims per video, enforced by `FACT_CHECK_MAX_CLAIMS`.

### Stage 3: Claim Ranking

Claims are prioritised by their assigned importance level:

| Importance | Weight | Selection Priority |
|---|---|---|
| High | 3 | Verified first |
| Medium | 2 | Verified second |
| Low | 1 | Verified last |

The top 8 claims (by importance ranking) are selected for verification. This ensures that the most consequential claims receive attention even when the total claim count exceeds the budget.

### Stage 4: Web Search + Claim Verification (parallel)

**Modules**: `services/fact_check/web_searcher.py`, `services/fact_check/verifier.py`
**API**: SerpApi Google Search; **Model**: Groq LLM (JSON structured output)

Each selected claim is searched and verified. This per-claim work runs **concurrently** via `asyncio.gather` (one async task per claim), so the total verification latency is roughly a single claim's round-trip time rather than the sum of all claims. This was a key optimisation: previously the loop was sequential, so N claims took roughly `N × (search + verify)` seconds.

| Parameter | Value |
|---|---|
| Results per claim | 5 (`FACT_CHECK_TOP_RESULTS`) |
| Locale | Mapped from detected language (see `04_Speech_Transcription.md`) |
| Retries | 3 attempts with exponential backoff |

The locale mapping ensures search results are from geographically and linguistically relevant sources. For example, Urdu claims trigger searches on `google.com.pk`, while Hindi claims search on `google.com.in`.

Each claim is evaluated against the retrieved search results to produce a structured verdict. The verifier is instructed to base its assessment exclusively on the provided search results — it does not draw on the model's own knowledge.

**Verdict categories**:

| Verdict | Definition |
|---|---|
| SUPPORTED | Search results corroborate the claim |
| REFUTED | Search results contradict the claim |
| MIXED | Evidence is partially supporting and partially contradicting |
| UNVERIFIABLE | Insufficient or irrelevant search results |

**Per-claim output**:

| Field | Type | Range |
|---|---|---|
| Verdict | String | SUPPORTED / REFUTED / MIXED / UNVERIFIABLE |
| Confidence | Integer | 0–100 |
| Source quality | Rating per source | high / medium / low |

### Stage 5b: Notable Content Verification

**Module**: `services/fact_check/notable_content_verifier.py`
**Model**: Groq LLM (JSON structured output)

Notable content (religious scripture, quotes, poetry, references) is verified **in parallel** with the factual-claim loop. Because notable content is not a factual claim, it uses a distinct verdict set that checks **textual and attributional accuracy** rather than truthfulness:

| Status | Definition |
|---|---|
| ACCURATE | The text matches the authoritative/original source and the attribution is correct |
| INACCURATE | The text is misquoted, the attribution is wrong, or the content is fabricated/misattributed |
| NEEDS_CONTEXT | The text is accurate but is used out of context or needs important context |
| UNVERIFIABLE | No reliable independent source could be found |

The verifier is explicitly instructed to be **religion- and culture-neutral** — it checks only whether content is accurately quoted and attributed, *never* whether its message is theologically or morally "true." It is also instructed to be alert to commonly misattributed quotes and out-of-context scripture use (a frequent misinformation vector).

**Configuration**: up to `NOTABLE_CONTENT_MAX_ITEMS` (default 10) items are verified, each using `NOTABLE_CONTENT_SEARCH_RESULTS` (default 5) search results. The feature can be disabled via `NOTABLE_CONTENT_ENABLED`.

Notable content verdicts are stored in the report under `fact_check.notable_content` and are **excluded** from the overall fact-verification aggregation (which reflects verifiable *claims* only). This keeps the overall verdict deterministic and claim-based while still surfacing important non-claim content to the user.

### Transcript Artifact & State Logging

**Transcript artifact**: the transcription is persisted to the analysis job folder alongside the source video and visual metadata, as two files:

| Artifact | Contents |
|---|---|
| `transcript.json` | Structured transcript payload (`text`, `language`, `duration_seconds`, `words[]`, `segments[]`, `source_model`) |
| `transcript.txt` | Plain-text transcript for easy reading / reuse |

This makes the transcript a durable, inspectable job artifact (mirroring how frames and `metadata.json` are already saved per video) rather than an ephemeral in-memory value.

**State logging**: the pipeline logs a structured, timestamped `[FactCheck] stage=… state=…` line at every major transition. Observed stages: `pipeline`, `transcription`, `extraction`, `verification`. Observed states include `start`, `running`, `starting`, `done`, `completed`. These logs give operators a real-time, greppable view of where each job is in the pipeline and what it produced (claim counts, verdict tallies, notable-content counts).

### Overall Aggregation

**Module**: `services/fact_check/pipeline.py`

The per-claim verdicts are aggregated into an overall fact-verification status using importance-weighted computation:

```
weighted_supported = Σ(importance_weight × claim_confidence) for SUPPORTED claims
weighted_refuted   = Σ(importance_weight × claim_confidence) for REFUTED claims
weighted_mixed     = Σ(importance_weight × claim_confidence) for MIXED claims
weighted_unverifiable = Σ(importance_weight × claim_confidence) for UNVERIFIABLE claims
```

**Status categories**:

| Status | Condition |
|---|---|
| MOSTLY SUPPORTED | weighted_supported ≥ 0.6 AND (weighted_refuted + weighted_mixed) ≤ 0.2 |
| MOSTLY REFUTED | weighted_refuted ≥ 0.5 AND weighted_refuted > weighted_supported |
| INSUFFICIENT EVIDENCE | weighted_unverifiable ≥ 0.6 AND (weighted_supported + weighted_refuted) < 0.4 |
| MIXED / PARTIALLY MISLEADING | All other cases |

## 5. Input/Output

### Input

- Video file (URL or uploaded file)
- Supported formats: MP4, WebM, MOV, MKV, MP3, WAV, and others

### Output

The pipeline produces a `FactCheckReport` containing:

| Field | Description |
|---|---|
| Transcription text | Full speech-to-text output |
| Detected language | ISO 639-1 language code |
| Claims list | Extracted claims with individual verdicts |
| Notable content list | Verified notable (non-claim) items with ACCURATE / INACCURATE / NEEDS_CONTEXT / UNVERIFIABLE status |
| Overall status | MOSTLY SUPPORTED / MOSTLY REFUTED / INSUFFICIENT EVIDENCE / MIXED |
| Confidence scores | Per-claim and overall confidence values |
| Evidence sources | Search results with quality ratings |
| Transcript artifact | `transcript.json` + `transcript.txt` persisted to the job folder |

## 6. API and Dependency Requirements

The fact-checking pipeline requires three external API keys and an active internet connection:

| API | Provider | Purpose | Configuration |
|---|---|---|---|
| Speech-to-text | Deepgram | Transcription (Stage 1) | `DEEPGRAM_API_KEY` |
| Large language model | Groq | Content extraction: claims + notable content (Stage 2) + verification (Stages 5 & 5b) | `GROQ_API_KEY` |
| Web search | SerpApi | Evidence retrieval (Stages 4 & 5b) | `SERPAPI_API_KEY` |

All three APIs are orchestrated within the pipeline. A failure in any stage propagates downstream: failed transcription produces empty content; failed extraction produces empty verification; failed search produces UNVERIFIABLE verdicts. Per-claim verification and notable-content verification run **concurrently** via `asyncio.gather`, so the pipeline degrades independently per item — a single search or verification failure never aborts the whole job, and it does not affect the sibling items' verdicts.

> **Provider note**: The LLM is served by **Groq** (free, no credit card, very fast — hundreds of tokens/sec), via an OpenAI-compatible endpoint. This replaced the earlier Google Gemini integration, which was slower on its free tier and caused fact-check runs to take minutes. The default model is `qwen/qwen3.8-27b` (fast, reliable JSON); `openai/gpt-oss-120b` is a higher-capacity alternative (set via `GROQ_MODEL`). For guaranteed schema compliance, set `GROQ_MODEL=openai/gpt-oss-20b` or `openai/gpt-oss-120b` (these support strict JSON-schema mode).

## 7. Confidence and Reliability

Each claim receives an individual confidence score (0–100) based on the strength and consistency of the evidence retrieved. The overall status uses importance-weighted aggregation to ensure that high-importance claims disproportionately influence the final verdict.

The evidence-based verification approach — using search results rather than model knowledge — provides a degree of grounding that纯 LLM-based fact-checking lacks. However, the approach is constrained by the quality and coverage of web search results, which may not cover all claims (particularly recent events, niche topics, or non-English content).

Source quality ratings (high/medium/low) provide additional context for interpreting confidence scores, though these ratings are not currently used in the aggregation logic.

## 8. Limitations

1. **Triple API dependency**: The pipeline requires three separate API keys (Deepgram, Groq, SerpApi), each with independent authentication and rate limits.

2. **API costs**: Processing costs scale with video duration (Deepgram) and search volume (SerpApi). The Groq LLM is currently **free** (no credit card required, generous rate limits), so per-video LLM costs are $0. Long videos incur proportionally higher Deepgram transcription costs; many claims incur proportionally higher SerpApi search costs.

3. **Transcription dependency**: All downstream stages depend on transcription accuracy. Errors in Stage 1 propagate through claim extraction, search, and verification.

4. **Search coverage gaps**: Web search results may not cover all claims, particularly for:
   - Recent events (temporal lag in indexing)
   - Niche or specialised topics
   - Non-English content (limited index coverage)
   - Region-specific claims

5. **LLM interpretation errors**: The verification model may misinterpret search results, particularly when results contain nuanced or context-dependent information.

6. **Language coverage**: Transcription quality varies by language (see `04_Speech_Transcription.md`), and SerpApi locale coverage is incomplete.

7. **Visual claims unsupported**: The pipeline processes only spoken/written claims extracted from audio transcription. Visual claims (e.g., "look at this image") are not verifiable.

8. **Processing latency**: The full fact-check pipeline adds roughly 10–30 seconds to total analysis time beyond the detection pipeline (down from minutes with the previous Gemini provider). Per-claim verification is parallelized (see Stage 4) and runs on Groq's fast LLM, so additional claims add modest latency rather than a full search+verify round-trip each; the pipeline is still latency-bound by Deepgram transcription and SerpApi search round-trips.

9. **Claim limit**: Maximum 8 claims per video, configurable via `FACT_CHECK_MAX_CLAIMS`. Videos with extensive factual content may have important claims excluded.

10. **Notable-content verification is textual only**: Notable content (e.g., a Quranic verse) is checked for accurate quotation and attribution, not for the veracity of its message or theological interpretation. `NEEDS_CONTEXT` flags out-of-context usage but does not judge the content's meaning.

11. **Notable-content search dependency**: Verifying less common quotes, poetry, or non-English scripture depends on web-search coverage, which can be sparse for niche or low-resource languages, leading to `UNVERIFIABLE` outcomes.

12. **Notable-content cost**: Each verified notable content item adds one SerpApi search and one Groq LLM call, increasing per-video cost (free for the LLM, but SerpApi is rate-limited) and latency proportionally to `NOTABLE_CONTENT_MAX_ITEMS`.

## 9. Problems Encountered

### LLM Output Formatting
Groq LLM (like other providers) occasionally produces markdown-fenced JSON (wrapping JSON in ```json blocks) rather than raw JSON. This is handled with string cleanup in the `llm_client.py` module (`_coerce_json`).

### SerpApi Rate Limits
The SerpApi free tier imposes request limits that constrain throughput during batch processing. Exponential backoff mitigates transient failures but does not address sustained rate-limit pressure. Concurrency for notable-content verification is handled by reusing a single persistent `httpx.AsyncClient` (connection pooling) in `web_searcher.py`, eliminating the per-request TLS/connection-setup overhead that previously made each parallel search slower during the batch phase.

### Sequential Claim Verification Bottleneck
The claim verification loop originally ran sequentially: for each of up to 8 claims, it awaited a SerpApi search *then* an LLM verification before starting the next claim. With ~1–3s per call this added several seconds per claim, making total fact-check time scale directly with claim count. This was the dominant, easily-removed bottleneck. The loop was rewritten to run each claim's search+verify as an independent async task gathered together with `asyncio.gather(..., return_exceptions=True)` (like the notable-content path already did), collapsing the effective latency to roughly one slowest claim. A regression test (mocked 1s search + 1s verify, 4 claims + 1 notable item) confirmed the elapsed time dropped from ~9s (sequential) to ~4s (parallel).

### Transcript Was Not Retained as an Artifact
Earlier the transcription existed only in memory and inside the returned report; it was not persisted alongside the video's other job artifacts (frames, `metadata.json`). This made the raw transcript hard to audit or reuse. The pipeline now accepts a `job_dir` and writes `transcript.json` (structured: text, language, duration, words, segments, source model) and `transcript.txt` into that folder, matching how the visual pipeline persists its artifacts. The main analysis flow passes `video_dir` through to the pipeline call sites.

### Transcription Quality on Social-Media Audio
Background noise, music, and audio compression in social-media content degrade transcription accuracy, which reduces the quality of extracted claims and downstream verification.

### Vague or Opinion-Based Claims
Some transcribed content consists of opinions, rhetorical questions, or vague statements that the claim extractor correctly filters out but that may represent important context for understanding the video's message. The notable-content stage (Stage 2b/5b) recovers much of this: scripture, quotations, poetry, and referenced content are now surfaced and checked for accuracy even though they are not verifiable factual claims. Pure opinions and subjective preferences remain intentionally out of scope.

### Non-English Transcription Quality
Languages with limited Deepgram support produce lower-quality transcriptions, reducing claim extraction accuracy and potentially introducing translation errors.

## 10. Integration with System

The fact-checking pipeline operates as an integrated component of the Baseera AI analysis workflow:

1. **Execution order**: Runs after visual detection begins (Stage 3/4 of the overall pipeline), in parallel with audio detection
2. **Streaming**: Results are streamed to the frontend via WebSocket progress events during processing
3. **Storage**: Results are stored in `module_explanations.fact_check` within the report JSON, including the `notable_content` array
4. **Frontend display**: Results are rendered via the `FactCheckSection` component, showing individual claim verdicts, a **Notable Content** section for scripture/quotes/poetry accuracy, and the overall fact-verification status
5. **PDF report**: Fact-check results are included in the downloadable PDF report

The parallel execution with audio detection reduces overall latency, as the fact-check pipeline (15–30 seconds) and audio detection run concurrently.

---

*See also: `04_Speech_Transcription.md` for the transcription module that provides input to Stage 1, `03_Audio_Deepfake_Detection.md` for audio authenticity analysis, and `07_CrossModal_Fusion.md` for how all module results are combined into the final verdict.*
