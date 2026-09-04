# Speech Transcription

## 1. Purpose

The Speech Transcription module converts spoken content in video audio tracks into text with word-level timestamps. Its primary function within the Baseera AI system is to provide textual input for the fact-checking pipeline, enabling automated verification of factual claims made in video content.

Transcription was originally considered as a multimodal evidence source for the deepfake detection pipeline. However, this application was not retained, as the content of speech (what is said) does not indicate the authenticity of speech (whether it was spoken by a real person or synthesized). The module is retained exclusively as a preprocessing step for fact-checking.

## 2. Status: ⚠️ Experimental Component — Retained Only for Fact-Checking

Transcription was originally evaluated as part of the multimodal detection pipeline, under the hypothesis that textual analysis might provide supplementary evidence for deepfake detection. This hypothesis was not substantiated:

- Deepfake audio may contain perfectly accurate transcriptions — the authenticity of speech is independent of its content
- Transcription quality on social-media audio is insufficiently reliable for detection purposes
- The added latency and external API dependency did not improve detection accuracy

The module was therefore removed from the detection pipeline and retained solely as a preprocessing step for the fact-checking pipeline. See `05_Fact_Checking.md` for its role in claim extraction and verification.

## 3. Model Used

| Property | Value |
|---|---|
| API | Deepgram REST API |
| Model identifier | `nova-3` |
| Endpoint | `https://api.deepgram.com/v1/listen` |
| Configuration | `DEEPGRAM_MODEL` environment variable (default: `nova-3`) |

### Capabilities

- Automatic language detection
- Word-level timestamps
- Utterance segmentation
- Smart formatting (number normalisation, punctuation, capitalisation)

## 4. Why Deepgram Instead of Whisper

OpenAI's Whisper (local inference) was considered but not adopted. The rationale for selecting Deepgram is as follows:

| Consideration | Deepgram | Whisper (local) |
|---|---|---|
| Inference latency | Low (cloud API) | High (local CPU) |
| GPU requirement | None | Recommended |
| Infrastructure | Managed cloud service | Self-hosted |
| Multilingual support | Via API | Via local model |
| Word-level timestamps | Native | Available but less reliable |
| Cost model | Per-minute API pricing | Free (self-hosted) |
| Dependency | Internet + API key | Local compute |

The primary advantage of Deepgram is the absence of GPU requirements, consistent with the Baseera AI deployment target of CPU-only operation. The trade-off is an external API dependency requiring an internet connection and valid API key.

## 5. Processing Pipeline

### Extraction and API Call

1. Audio is extracted from the input video file
2. Audio data is sent to the Deepgram REST API with the following parameters:

| Parameter | Value | Purpose |
|---|---|---|
| `detect_language` | `true` | Automatic language identification |
| `timestamps` | `true` | Word-level timing information |
| `utterances` | `true` | Sentence/utterance segmentation |
| `smart_format` | `true` | Number formatting, punctuation |

3. The API returns a JSON response containing transcription text, word-level timestamps, and detected language

### Error Handling

- Retries: 3 attempts on transient errors (network timeouts, 5xx responses)
- Backoff: Exponential backoff between retry attempts
- Persistent failures: The pipeline continues with an empty transcription, and fact-checking produces an "insufficient evidence" result

## 6. Input/Output

### Input

- Video file in any supported format: MP4, WebM, MOV, MKV, MP3, WAV, and others
- Audio track is extracted automatically; no manual audio preprocessing is required

### Output

The module produces a `TranscriptionResult` data structure containing:

| Field | Type | Description |
|---|---|---|
| `text` | String | Full transcription text |
| `language` | String | Detected language code (ISO 639-1) |
| `words` | List | Word-level timestamps (word, start time, end time) |
| `utterances` | List | Segmented utterances with timing |

## 7. Language and Multilingual Considerations

The module supports multiple languages through Deepgram's language detection. For downstream web search localisation in the fact-checking pipeline, detected languages are mapped to appropriate Google search locales:

| Language | Locale Code | Google Domain |
|---|---|---|
| Urdu | `ur` | `pk` |
| Hindi | `hi` | `in` |
| Punjabi | `pa` | `in` |
| Arabic | `ar` | — |
| Bengali | `bn` | `bd` |
| English | `en` | `us` |

Transcription accuracy varies by language and audio quality. Languages with less training data in the Deepgram model may produce lower-quality transcriptions, which propagate errors to downstream claim extraction and verification stages.

## 8. Performance and Latency

- **Latency**: Primarily determined by Deepgram API response time, typically 2–5 seconds for videos under 60 seconds
- **Throughput**: Limited by API rate limits on the Deepgram subscription tier
- **Retry overhead**: Up to 3 retries on transient failures; exponential backoff adds latency on consecutive failures
- **Audio quality dependency**: Background noise, music, and audio compression degrade transcription accuracy, which may produce incomplete or inaccurate transcripts

## 9. Problems Encountered

### External API Dependency
The module requires an active internet connection and a valid Deepgram API key. Deployment in air-gapped or network-restricted environments is not supported.

### API Rate Limits
The Deepgram free tier imposes rate limits that constrain throughput during batch processing or high-concurrency scenarios.

### Audio Quality Degradation
Social-media audio undergoes aggressive platform-specific compression (AAC, Opus codecs) that reduces spectral fidelity and degrades transcription accuracy. This is particularly problematic for:
- Low-bitrate audio common on social-media platforms
- Audio with background music overlapping speech
- Multi-speaker scenarios with overlapping dialogue

### Non-Speech Audio
Videos containing primarily music, sound effects, or ambient noise produce empty or garbled transcripts. The pipeline does not currently detect or gracefully handle this case; the empty transcription propagates to fact-checking, which produces an empty claim set.

### Non-English Quality
Transcription quality for non-English languages varies significantly. Languages with limited training data in the Deepgram model produce less reliable results, affecting downstream claim extraction accuracy.

## 10. Why Not Retained for Detection

The hypothesis that transcription text could supplement deepfake detection was evaluated and rejected for the following reasons:

1. **Content ≠ Authenticity**: Deepfake audio may contain perfectly accurate transcriptions of real or fabricated statements. The textual content provides no signal about whether the speech was synthesized.

2. **Added latency without accuracy gain**: Deepgram API calls add 2–5 seconds of latency per video without improving detection metrics.

3. **External dependency**: Adding an API dependency to the detection pipeline increases system fragility without commensurate benefit.

4. **Error propagation**: Transcription errors (due to audio quality, language limitations, or API failures) would propagate false signals into the detection pipeline, potentially degrading overall accuracy.

The module was therefore removed from the detection pipeline and retained exclusively for fact-checking, where text input is a prerequisite.

## 11. Relationship with Fact-Checking

Speech transcription is Stage 1 of the 5-stage fact-checking pipeline. The transcription text and word-level timestamps are passed to the claim extraction stage (Stage 2), which uses a large language model to identify verifiable factual statements.

The complete fact-verification workflow is documented in `05_Fact_Checking.md`.

---

*See also: `05_Fact_Checking.md` for the fact-verification pipeline that consumes transcription output, and `03_Audio_Deepfake_Detection.md` for the audio authenticity detection module that operates independently of transcription.*
