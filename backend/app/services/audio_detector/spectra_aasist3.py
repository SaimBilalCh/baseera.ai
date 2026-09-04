import os
import subprocess
import tempfile
import math
import numpy as np
import soundfile as sf

from ..base_detector import BaseDetector, DetectionResult

# onnxruntime is imported lazily in load() so the module imports even if the
# dependency/weights are not yet present.
try:
    import onnxruntime as ort
except Exception:  # pragma: no cover - dependency resolution at runtime
    ort = None


# Number of samples in the model's native ~4.04s window @16kHz. The ONNX export
# was built with a fixed time axis so every input must be exactly this length
# (matching the source `pad(..., 64600)` used for the 4s test mode).
WINDOW_SAMPLES = 64600
SAMPLE_RATE = 16000

# Preemphasis coefficient applied to the full waveform before windowing, as in
# the model's official eval pipeline. This step lives *outside* the ONNX graph
# (the graph is the network only), so it must be reproduced in the wrapper.
PREEMPHASIS = 0.97

# Compute budget on CPU. Running the ~319M-param XLS-R SSL front-end for four
# seconds of audio takes tens of seconds per window, so we cap the number of
# windows we score for longer clips (spread evenly across the whole clip).
MAX_AUDIO_WINDOWS = 4

# Clips at or below this duration get the model's intended single deterministic
# first-window treatment; longer clips are scanned with sliding windows.
SINGLE_WINDOW_MAX_SEC = 6.0

# Decision band in logit space: the model's bonafide logit (index 1) sits near
# 0 at its operating point; a small band around 0 avoids committing when the
# model is genuinely split between classes.
UNCERTAIN_MARGIN = 0.15


class SpectraAASIST3AudioDetector(BaseDetector):
    """
    Spectra-AASIST3 audio-deepfake detector (XLS-R-300m SSL front-end + KAN-
    enhanced AASIST back-end) loaded from a self-contained ONNX export.

    Scoring contract (model card / source repo): the wrapper applies preemphasis
    0.97 to the full 16kHz waveform, takes a deterministic first-64,600-sample
    window (tile-repeat if shorter), runs the network, and returns
    ``logits[:, 1]`` (bona-fide logit) as the score — higher = more bona fide,
    lower = more spoof. Short clips use that single deterministic window; longer
    clips are covered by up to ``MAX_AUDIO_WINDOWS`` evenly-spaced windows whose
    logits are averaged. The final verdict is made in logit space with an
    uncertain band around 0.
    """

    def __init__(self):
        self._session = None
        self._so = None
        self._input_name = None
        self._output_name = None

    @property
    def name(self) -> str:
        return "audio_spectra"

    @property
    def is_loaded(self) -> bool:
        return self._session is not None

    def load(self, device=None, config=None) -> None:
        if self._session is not None:
            return
        if ort is None:
            raise RuntimeError("onnxruntime is not installed; run `pip install onnxruntime`")

        weights_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../../../data/weights/spectra_aasist3")
        )
        candidates = ["spectra-aasist3.onnx", "aasist3.onnx"]
        model_path = next(
            (os.path.join(weights_dir, c) for c in candidates if os.path.isfile(os.path.join(weights_dir, c))),
            None,
        )
        if model_path is None:
            raise FileNotFoundError(
                f"Spectra-AASIST3 ONNX weights not found in: {weights_dir}. "
                f"Place the ~1.28GB `spectra-aasist3.onnx` file there (download: "
                f"https://huggingface.co/lab260/Spectra-AASIST3)."
            )

        # Optimize for CPU. Cap intra-op threads to roughly the physical core
        # count so a single inference doesn't thrash the whole app.
        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = 4
        self._session = ort.InferenceSession(
            model_path,
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )

        # Input/output names are read dynamically so the detector is tolerant of
        # any ONNX export naming.
        self._input_name = self._session.get_inputs()[0].name
        self._output_name = self._session.get_outputs()[0].name
        print(f"[Audio Spectra-AASIST3] Loaded ONNX model from {model_path} (CPU)")

    def _extract_and_preprocess_audio(self, input_path: str) -> tuple[np.ndarray, int, float, str]:
        """Extract 16kHz mono audio via ffmpeg. Returns
        (audio_samples, sample_rate, duration_sec, temp_wav_path)."""
        temp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_wav_path = temp_wav.name
        temp_wav.close()

        cmd = [
            "ffmpeg",
            "-y",
            "-i", input_path,
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            "-f", "wav",
            temp_wav_path,
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 or not os.path.exists(temp_wav_path) or os.path.getsize(temp_wav_path) == 0:
            if os.path.exists(temp_wav_path):
                try:
                    os.unlink(temp_wav_path)
                except Exception:
                    pass
            raise RuntimeError(f"FFmpeg failed to extract audio from {input_path}: {res.stderr}")

        audio, sr = sf.read(temp_wav_path)
        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)
        duration = len(audio) / sr
        return audio, sr, duration, temp_wav_path

    def _preemphasize(self, x: np.ndarray, coeff: float = PREEMPHASIS) -> np.ndarray:
        """Apply first-order pre-emphasis y[n] = x[n] - coeff * x[n-1]."""
        y = x.copy()
        if x.shape[0] > 1:
            y[1:] = x[1:] - coeff * x[:-1]
        return y

    def _pad_audio(self, x: np.ndarray, max_len: int = WINDOW_SAMPLES) -> np.ndarray:
        """Tile-repeat (or truncate) audio to max_len samples, matching the
        model's reference eval pipeline for clips shorter than one window."""
        x_len = x.shape[0]
        if x_len >= max_len:
            return x[:max_len]
        repeats = int(math.ceil(max_len / x_len))
        return np.tile(x, repeats)[:max_len]

    def _collect_windows(self, audio: np.ndarray, max_len: int) -> tuple[list[int], list[np.ndarray]]:
        """Evenly-space up to ``MAX_AUDIO_WINDOWS`` fixed-length windows across
        the whole clip so every part of the audio is represented (the last
        window reaches the end). Returns ``(start_indices, windows)``."""
        total = len(audio)
        if total <= max_len:
            return [0], [audio]
        last_start = max(0, total - max_len)
        n = min(MAX_AUDIO_WINDOWS, max(1, last_start))
        if n <= 1:
            starts = [0]
        else:
            starts = [round(i * last_start / (n - 1)) for i in range(n)]
        windows = [audio[s : s + max_len] for s in starts]
        return starts, windows

    def _evaluate_window(self, window: np.ndarray) -> tuple[float, float, float]:
        """Run one fixed-length window. Returns
        (bonafide_logit, bonafide_prob, spoof_prob).

        The ONNX head emits ``[batch, 2]`` logits where index 1 is the bonafide
        class and index 0 is the spoof class (same layout as the source repo).
        """
        padded = self._pad_audio(window, WINDOW_SAMPLES)
        tensor = np.ascontiguousarray(padded.astype(np.float32).reshape(1, -1))
        outputs = self._session.run([self._output_name], {self._input_name: tensor})
        logits = np.asarray(outputs[0]).reshape(-1)  # [spoof_logit, bonafide_logit]
        # softmax over the two classes for probabilities in [0, 1]
        logits = logits.astype(np.float64)
        exp = np.exp(logits - np.max(logits))
        probs = exp / exp.sum()
        return float(logits[1]), float(probs[1]), float(probs[0])

    def predict(
        self,
        video_path: str,
        frame_paths: list[str] = None,
        face_frame_paths: list[str] = None,
        metadata: dict | None = None,
        should_cancel: callable = lambda: False,
    ) -> DetectionResult:
        if not self.is_loaded:
            self.load()

        if should_cancel():
            raise RuntimeError("Analysis cancelled by user")

        temp_wav_path = None
        try:
            audio, sr, duration, temp_wav_path = self._extract_and_preprocess_audio(video_path)
        except Exception as extract_err:
            print(f"[Audio Spectra-AASIST3] Audio extraction failed for {video_path}: {extract_err}")
            return DetectionResult(
                module_name=self.name,
                prediction="Uncertain",
                confidence=0.0,
                score=0.0,
                metadata={
                    "reason": f"Could not extract audio stream: {extract_err}",
                    "is_inconclusive": True,
                },
                flags=["no_audio_stream"],
                available=False,
            )

        try:
            if duration < 0.5:
                return DetectionResult(
                    module_name=self.name,
                    prediction="Uncertain",
                    confidence=0.5,
                    score=0.5,
                    metadata={
                        "duration": round(duration, 2),
                        "reason": "Audio duration is too short (< 0.5 seconds)",
                        "is_inconclusive": True,
                    },
                    flags=["short_audio"],
                    available=True,
                )

            # Preemphasis is applied to the *full* waveform before windowing,
            # exactly as in the reference score_batch pipeline.
            audio = self._preemphasize(audio)

            # Hybrid windowing: the model's intended single deterministic
            # first-window for short clips; evenly-spaced sweeps across the whole
            # clip for longer clips so every part of the audio is represented.
            if len(audio) <= int(SINGLE_WINDOW_MAX_SEC * sr):
                window_starts = [0]
                windows = [audio[:WINDOW_SAMPLES]]
                window_strategy = "deterministic_first_window"
            else:
                window_starts, windows = self._collect_windows(audio, WINDOW_SAMPLES)
                window_strategy = "evenly_spaced"

            window_logits: list[float] = []
            window_scores: list[dict] = []
            for i, win in enumerate(windows):
                if should_cancel():
                    raise RuntimeError("Analysis cancelled by user")
                logit, bonafide_prob, spoof_prob = self._evaluate_window(win)
                window_logits.append(logit)
                start_sec = window_starts[i] / sr
                window_scores.append(
                    {
                        "window": i + 1,
                        "start_sec": round(start_sec, 2),
                        "logit": round(logit, 4),
                        "bonafide_score": round(bonafide_prob, 4),
                        "spoof_score": round(spoof_prob, 4),
                    }
                )

            mean_logit = float(np.mean(window_logits))

            # Classify each window with the same uncertain band. When clear-cut
            # Authentic and Manipulated windows both appear, the model is not
            # internally consistent for this clip (e.g. music/ambient stretches
            # that XLS-R back-ends can spuriously score as bona fide), so the
            # honest aggregate is "Uncertain" instead of whichever extreme the
            # raw logit average happens to land on.
            def _window_verdict(logit: float) -> str:
                if logit >= UNCERTAIN_MARGIN:
                    return "Likely Authentic"
                if logit <= -UNCERTAIN_MARGIN:
                    return "Likely Manipulated"
                return "Uncertain"

            window_verdicts = [
                {
                    "window": s["window"],
                    "start_sec": s["start_sec"],
                    "verdict": _window_verdict(l),
                    "logit": s["logit"],
                }
                for s, l in zip(window_scores, window_logits)
            ]
            conflicting = any(v["verdict"] == "Likely Authentic" for v in window_verdicts) and any(
                v["verdict"] == "Likely Manipulated" for v in window_verdicts
            )
            n_authentic = sum(v["verdict"] == "Likely Authentic" for v in window_verdicts)
            n_manipulated = sum(v["verdict"] == "Likely Manipulated" for v in window_verdicts)
            total_clear = n_authentic + n_manipulated
            agreement_ratio = (max(n_authentic, n_manipulated) / total_clear) if total_clear else 0.5

            # The ONNX head emits an uncalibrated raw bonafide logit (class 1).
            # We keep the raw logit as the score (the model's native output,
            # which is what the source pipeline consumes) and report confidence
            # via sigmoid(logit) so it stays smoothly in (0, 1) instead of
            # saturating to ~1.0 / ~0.0.
            bonafide_prob = 1.0 / (1.0 + math.exp(-mean_logit))
            spoof_prob = 1.0 - bonafide_prob

            flags = []
            # Verdict by majority of clearly-classified windows. A tie (or no
            # clear windows) means the model is internally split: honest answer
            # is "Uncertain" with confidence 0.5, which sits below the 0.55
            # cross-modal blend gate so audio cannot push the overall verdict.
            if n_authentic > n_manipulated:
                prediction = "Likely Authentic"
                confidence = bonafide_prob
            elif n_manipulated > n_authentic:
                prediction = "Likely Manipulated"
                confidence = spoof_prob
            else:
                prediction = "Uncertain"
                confidence = 0.5
            if conflicting:
                # Windows disagree; keep the majority label but scale confidence
                # by the agreement ratio (e.g. 3:1 -> x0.75) so an internally
                # inconsistent result is de-ranked and typically stays below the
                # 0.55 blend gate. Ties keep their flat 0.5.
                flags = ["conflicting_windows"]
                if prediction != "Uncertain":
                    confidence *= agreement_ratio
            duration_confidence_scale = 1.0
            if duration < 2.0:
                flags.append("short_audio_warning")
                duration_confidence_scale = max(0.5, min(1.0, duration / 2.0))
                confidence *= duration_confidence_scale
            elif duration < 4.0:
                duration_confidence_scale = 0.85 + 0.15 * (duration / 4.0)
                confidence *= duration_confidence_scale

            return DetectionResult(
                module_name=self.name,
                prediction=prediction,
                confidence=round(float(confidence), 4),
                score=round(mean_logit, 4),
                per_frame_scores=[w["logit"] for w in window_scores],
                metadata={
                    "duration": round(duration, 2),
                    "model": "Spectra-AASIST3 (XLS-R-300m + KAN-AASIST)",
                    "preemphasis": float(PREEMPHASIS),
                    "window_strategy": window_strategy,
                    "bonafide_score": round(float(bonafide_prob), 4),
                    "spoof_score": round(float(spoof_prob), 4),
                    "logit_bonafide": round(mean_logit, 4),
                    "logit_threshold": float(UNCERTAIN_MARGIN),
                    "num_windows": len(windows),
                    "window_count": len(windows),
                    "window_hop_sec": 0.0,
                    "window_scores": window_scores,
                    "window_verdicts": window_verdicts,
                    "window_verdict_counts": {
                        "authentic": n_authentic,
                        "manipulated": n_manipulated,
                    },
                    "agreement_ratio": round(float(agreement_ratio), 4),
                    "conflicting_windows": bool(conflicting),
                    "confidence_scale": round(duration_confidence_scale, 4),
                },
                flags=flags,
                available=True,
            )
        except Exception as e:
            print(f"[Audio Spectra-AASIST3] Error processing {video_path}: {e}")
            raise e
        finally:
            if temp_wav_path and os.path.exists(temp_wav_path):
                try:
                    os.unlink(temp_wav_path)
                except Exception:
                    pass