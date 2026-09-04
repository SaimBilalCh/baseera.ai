import os
import torch
import numpy as np
import cv2

from ..base_detector import BaseDetector, DetectionResult
from ...core.config import settings


class AIDinoDetector(BaseDetector):

    def __init__(self):
        self._backbone = None
        self._classifier = None
        self._processor = None
        self._device = None

    @property
    def name(self) -> str:
        return "ai_generated"

    @property
    def is_loaded(self) -> bool:
        return self._backbone is not None

    def load(self, device: torch.device, config=None) -> None:
        if self._backbone is not None:
            return
        from transformers import AutoModel, AutoImageProcessor

        hf_base = settings.AI_DETECTOR_HF_BASE_DIR

        if not os.path.isdir(hf_base):
            raise FileNotFoundError(f"AI detector weights not found: {hf_base}")

        self._device = device
        self._processor = AutoImageProcessor.from_pretrained(hf_base)

        self._backbone = AutoModel.from_pretrained(hf_base)
        self._backbone.to(device).eval()

        self._load_classifier()

    def _load_classifier(self) -> None:
        ckpt_path = settings.AI_DETECTOR_CHECKPOINT_PATH
        if not ckpt_path or not os.path.isfile(ckpt_path):
            raise FileNotFoundError(
                f"AI detector classifier not found: {ckpt_path!r}. "
                "Train the classifier (train_classifier.py) and set "
                "AI_DETECTOR_CHECKPOINT_PATH in .env"
            )
        art = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        self._scaler_mean = np.asarray(art["scaler_mean"], dtype=np.float32)
        self._scaler_scale = np.asarray(art["scaler_scale"], dtype=np.float32)
        self._coef = np.asarray(art["coef"], dtype=np.float32)
        self._intercept = float(art["intercept"])
        print(f"[AI Detector] Loaded trained classifier from {ckpt_path}")

    def predict(
        self,
        video_path: str,
        frame_paths: list[str],
        face_frame_paths: list[str],
        metadata: dict | None = None,
        should_cancel: callable = lambda: False,
    ) -> DetectionResult:
        if not frame_paths:
            return DetectionResult(
                module_name=self.name,
                prediction="UNCERTAIN",
                confidence=0.0,
                score=0.0,
                available=False,
                metadata={"reason": "No frames available"},
            )

        self.load(self._device)

        per_frame_scores = []
        batch_size = 8

        for batch_start in range(0, len(frame_paths), batch_size):
            if should_cancel():
                raise RuntimeError("Analysis cancelled by user")
            batch_paths = frame_paths[batch_start:batch_start + batch_size]
            images = []
            for fp in batch_paths:
                img = cv2.imread(fp)
                if img is None:
                    continue
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                images.append(img_rgb)
            if not images:
                continue

            inputs = self._processor(images=images, return_tensors="pt")
            inputs = {k: v.to(self._device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self._backbone(**inputs)
                cls_tokens = outputs.last_hidden_state[:, 0, :].cpu().numpy()  # [B, 768]

            # Standardize and apply trained logistic classifier per frame.
            # z = (x - mean) / scale ; P(real) = sigmoid(z @ coef + intercept)
            z = (cls_tokens - self._scaler_mean) / np.maximum(self._scaler_scale, 1e-8)
            logits_real = z @ self._coef + self._intercept
            prob_real = 1.0 / (1.0 + np.exp(-logits_real))
            ai_probs = (1.0 - prob_real).tolist()  # P(fake / AI-generated)

            per_frame_scores.extend(ai_probs)

        if not per_frame_scores:
            return DetectionResult(
                module_name=self.name,
                prediction="UNCERTAIN",
                confidence=0.0,
                score=0.0,
                available=False,
                metadata={"reason": "Model inference produced no scores"},
            )

        arr = np.array(per_frame_scores)
        avg_score = float(np.mean(arr))
        threshold = 0.65
        ai_frame_ratio = float(np.mean(arr >= threshold))

        if avg_score >= threshold and ai_frame_ratio >= 0.5:
            prediction = "AI-Generated"
            confidence = min(avg_score, 0.95)
        elif avg_score >= threshold:
            prediction = "AI-Generated"
            confidence = min(avg_score * 0.85, 0.9)
        else:
            prediction = "Human"
            confidence = min(1.0 - avg_score, 0.95)

        return DetectionResult(
            module_name=self.name,
            prediction=prediction,
            confidence=round(confidence, 4),
            score=round(avg_score, 4),
            per_frame_scores=[round(s, 4) for s in per_frame_scores],
            metadata={
                "ai_threshold": threshold,
                "ai_frame_ratio": round(ai_frame_ratio, 4),
                "total_frames_analyzed": len(per_frame_scores),
                "model": "dinov2-vitb14",
            },
        )
