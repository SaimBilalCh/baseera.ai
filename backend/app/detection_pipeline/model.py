import torch
import torch.nn as nn
import torchvision.models as models

from .dinov2_vit import dinov2_vits14


class _DINOv2Backbone(nn.Module):
    """Canonical DINOv2 ViT-S/14 encoder (vendored, offline), shaped to the
    detector's spatial-feature contract. forward() -> [B, 384, grid, grid]
    patch-token feature map (grid=16 at 224x224), so the shared pooling -> fc
    path, video aggregation and Grad-CAM work all unchanged."""

    def __init__(self, pretrained=True):
        super(_DINOv2Backbone, self).__init__()
        self.dino = dinov2_vits14()
        self.dino.eval()

    def forward(self, x):
        out = self.dino.forward_features(x)
        if isinstance(out, dict):
            toks = out["x_norm_patchtokens"]        # [B, grid*grid, 384] — no CLS
        else:
            toks = out[:, 1:]                        # legacy plain-tensor return
        grid = int(round(toks.shape[1] ** 0.5))
        feats = toks.permute(0, 2, 1).reshape(x.shape[0], -1, grid, grid)
        return feats


class DeepfakeDetector(nn.Module):
    def __init__(self, pretrained=True, backbone="efficientnet_b0"):
        super(DeepfakeDetector, self).__init__()
        self.backbone_name = backbone
        if backbone in ("dinov2_vits14", "dinov2"):
            self.backbone = _DINOv2Backbone(pretrained=pretrained)
            self.feat_dim = 384
        else:
            base_model = models.efficientnet_b0(
                weights=models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
            )
            self.backbone = base_model.features
            self.feat_dim = 1280
        self.pooling = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Linear(self.feat_dim, 2)

    def extract_frame_embeddings(self, frames):
        features = self.backbone(frames)
        pooled = self.pooling(features).flatten(1)
        return pooled, features

    def forward_frame_logits(self, frames):
        embeddings, features = self.extract_frame_embeddings(frames)
        logits = self.fc(embeddings)
        return logits, features

    def forward(self, x):
        if x.dim() == 5:
            batch_size, n_frames, c, h, w = x.shape
            x = x.view(batch_size * n_frames, c, h, w)
            embeddings, _ = self.extract_frame_embeddings(x)
            embeddings = embeddings.view(batch_size, n_frames, self.feat_dim)
            pooled_features = torch.mean(embeddings, dim=1)
            logit = self.fc(pooled_features)
            return logit
        else:
            embeddings, _ = self.extract_frame_embeddings(x)
            logit = self.fc(embeddings)
            return logit