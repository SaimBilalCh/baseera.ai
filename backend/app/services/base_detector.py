from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
import torch


@dataclass
class DetectionResult:
    """Standard output from every detection module."""
    module_name: str
    prediction: str
    confidence: float
    score: float
    per_frame_scores: list[float] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    flags: list[str] = field(default_factory=list)
    available: bool = True


class BaseDetector(ABC):
    """Every detection module implements this interface."""

    @abstractmethod
    def load(self, device: torch.device, config: Any = None) -> None:
        """Load model weights. Called once at startup or first use."""

    @abstractmethod
    def predict(
        self,
        video_path: str,
        frame_paths: list[str],
        face_frame_paths: list[str],
        metadata: dict | None = None,
        should_cancel: callable = lambda: False,
    ) -> DetectionResult:
        """Run inference and return standardized result."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Module identifier, e.g. 'deepfake', 'ai_generated'."""

    @property
    def is_loaded(self) -> bool:
        return hasattr(self, "_loaded") and self._loaded
