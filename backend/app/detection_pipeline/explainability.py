import cv2
import numpy as np
import torch


class ExplainabilityModule:
    """
    GRAD-CAM wrapper for visual explainability.
    """

    def __init__(self, efficientnet_model, target_layer):
        from pytorch_grad_cam import GradCAM
        from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

        self._ClassifierOutputTarget = ClassifierOutputTarget
        self.model = efficientnet_model
        self.target_layer = target_layer
        self.cam = GradCAM(model=efficientnet_model, target_layers=[target_layer])

    def generate_heatmap(
        self,
        frame_tensor: torch.Tensor,
        original_frame: np.ndarray,
        target_class: int = 0,
    ) -> np.ndarray:
        """
        Returns BGR overlay image.

        Note:
        - For binary single-logit models, target_class can stay 0.
        - For 2-class softmax models, use the FAKE class index as needed.
        """
        from pytorch_grad_cam.utils.image import show_cam_on_image

        targets = [self._ClassifierOutputTarget(target_class)]
        grayscale_cam = self.cam(
            input_tensor=frame_tensor.unsqueeze(0),
            targets=targets,
        )[0]

        rgb_img = cv2.cvtColor(original_frame, cv2.COLOR_BGR2RGB)
        rgb_img = rgb_img.astype(np.float32) / 255.0
        visualization = show_cam_on_image(rgb_img, grayscale_cam, use_rgb=True)
        return cv2.cvtColor(visualization, cv2.COLOR_RGB2BGR)
