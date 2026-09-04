import os
import torch
import torch.nn.functional as F
import numpy as np
import cv2
from torchvision import transforms

from ..base_detector import BaseDetector, DetectionResult
from ...detection_pipeline.model import DeepfakeDetector
from ...core.config import settings


class DeepfakeEfficientNetDetector(BaseDetector):

    def __init__(self):
        self._model = None
        self._device = None
        self._transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])

    @property
    def name(self) -> str:
        return "deepfake"

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self, device: torch.device, config=None) -> None:
        if self._model is not None:
            return
        model_path = config or settings.DEEPFAKE_MODEL_PATH
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"Deepfake model not found: {model_path}")
        self._device = device
        checkpoint = torch.load(model_path, map_location="cpu", weights_only=False)
        backbone = "efficientnet_b0"
        if isinstance(checkpoint, dict):
            ck_cfg = checkpoint.get("config")
            if isinstance(ck_cfg, dict):
                backbone = str(ck_cfg.get("backbone", backbone))
            for key in ("model_state_dict", "state_dict"):
                if key in checkpoint:
                    checkpoint = checkpoint[key]
                    break
        model = DeepfakeDetector(pretrained=False, backbone=backbone)
        state = checkpoint
        # Remap checkpoint keys: features.* -> backbone.*, classifier.1.* -> fc.*
        remapped = {}
        for k, v in state.items():
            if k.startswith("features."):
                remapped["backbone." + k[len("features."):]] = v
            elif k.startswith("classifier.1."):
                remapped["fc." + k[len("classifier.1."):]] = v
            elif k.startswith("classifier."):
                continue
            else:
                remapped[k] = v
        model.load_state_dict(remapped, strict=True)
        model.to(device).eval()
        self._model = model

    def predict(
        self,
        video_path: str,
        frame_paths: list[str],
        face_frame_paths: list[str],
        metadata: dict | None = None,
        should_cancel: callable = lambda: False,
    ) -> DetectionResult:
        if not face_frame_paths:
            return DetectionResult(
                module_name=self.name,
                prediction="UNCERTAIN",
                confidence=0.0,
                score=0.0,
                available=False,
                metadata={"reason": "No face frames available"},
            )

        self.load(self._device)

        per_frame_scores = []
        batch_size = 16

        for batch_start in range(0, len(face_frame_paths), batch_size):
            if should_cancel():
                raise RuntimeError("Analysis cancelled by user")
            batch_paths = face_frame_paths[batch_start:batch_start + batch_size]
            tensors = []
            for fp in batch_paths:
                img = cv2.imread(fp)
                if img is None:
                    continue
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                tensors.append(self._transform(img_rgb))
            if not tensors:
                continue
            batch = torch.stack(tensors).to(self._device)

            with torch.no_grad():
                logits_orig, _ = self._model.forward_frame_logits(batch)
                probs_orig = F.softmax(logits_orig, dim=1)[:, 0].cpu().numpy().tolist()

                flipped = torch.flip(batch, dims=[3])
                logits_flip, _ = self._model.forward_frame_logits(flipped)
                probs_flip = F.softmax(logits_flip, dim=1)[:, 0].cpu().numpy().tolist()

            for p_orig, p_flip in zip(probs_orig, probs_flip):
                avg = (p_orig + p_flip) / 2.0
                per_frame_scores.append(float(avg))

        if not per_frame_scores:
            return DetectionResult(
                module_name=self.name,
                prediction="UNCERTAIN",
                confidence=0.0,
                score=0.0,
                available=False,
                metadata={"reason": "Model inference produced no scores"},
            )

        arr = np.array(per_frame_scores, dtype=float)
        avg_score = float(np.mean(arr))
        fake_ratio = float(np.mean(arr > 0.5))
        temporal_inconsistency = float(np.median(np.abs(np.diff(arr)))) if len(arr) > 1 else 0.0

        # Weighted-evidence aggregation (mirrors the trained model's config:
        # frame_evidence_weight=0.25, topk_weight=0.35, strongest_weight=0.40).
        # Strong/decisive frames carry more weight than the plain mean, so a video
        # with many clearly-fake frames is not washed out by a few clean frames.
        n = len(arr)
        if n > 0:
            topk_n = max(1, int(round(n * 0.30)))
            sorted_desc = np.sort(arr)[::-1]
            topk_avg = float(np.mean(sorted_desc[:topk_n]))
            strongest = float(np.max(arr))
            weighted_score = 0.25 * avg_score + 0.35 * topk_avg + 0.40 * strongest
        else:
            weighted_score = 0.5

        # Fake if strong weighted evidence, or if a majority of frames are clearly
        # fake even when the average is dragged down by clean frames.
        if weighted_score >= 0.60 or (fake_ratio >= 0.5 and weighted_score >= 0.50):
            prediction = "Fake"
            confidence = min(max(weighted_score, avg_score), 0.95)
        elif avg_score <= 0.30 and fake_ratio < 0.35:
            prediction = "Real"
            confidence = min(1.0 - avg_score, 0.95)
        else:
            prediction = "Uncertain"
            confidence = max(0.5, min(weighted_score, 0.75))

        flags = []
        if temporal_inconsistency > 0.3:
            flags.append("high_temporal_variance_noise")
        if len(face_frame_paths) < 5:
            flags.append("low_frame_count")
        if (prediction == "Uncertain") and (fake_ratio >= 0.35 or weighted_score >= 0.40):
            flags.append("suspicious_borderline")

        return DetectionResult(
            module_name=self.name,
            prediction=prediction,
            confidence=round(confidence, 4),
            score=round(weighted_score, 4),
            per_frame_scores=[round(s, 4) for s in per_frame_scores],
            flags=flags,
            metadata={
                "fake_frame_ratio": round(fake_ratio, 4),
                "temporal_inconsistency_score": round(temporal_inconsistency, 4),
                "total_frames_analyzed": len(per_frame_scores),
                "mean_score": round(avg_score, 4),
                "weighted_score": round(weighted_score, 4),
            },
        )
