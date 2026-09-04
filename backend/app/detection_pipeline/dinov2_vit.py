"""Vendored DINOv2 ViT-S/14 (facebookresearch/dinov2, main) — offline copy.

Param-name/param-shape faithful reimplementation of ``DinoVisionTransformer`` as
built by the torch.hub entrypoint ``dinov2_vits14`` (pretrained on LVD-142M):

    arch:            vit_small (embed 384, depth 12, heads 6, mlp_ratio 4)
    img_size:        518   (pos_embed [1, 1370, 384] at patch 14)
    patch_size:      14
    ffn_layer:       "mlp" (fc1/fc2 — NOT SwiGLU)
    init_values:     1.0   (layer-scale -> ls1/ls2.gamma)
    block_chunks:    0     (self.blocks = ModuleList of 12 Blocks, non-chunked)
    num_reg_tokens:  0

This lets ``backend/app/detection_pipeline/model.py`` build the network locally
and load the fine-tuned ``best_model.pth`` checkpoint with ``strict=True`` —
with zero internet/torch.hub dependency at inference time. Dropout paths (all
trained at 0.0) and the 4D block-batching branch of the reference are omitted;
they carry no parameters and are the identity at eval time.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class PatchEmbed(nn.Module):
    """Conv stem + LayerNorm, same parameters as dinov2's PatchEmbed."""

    def __init__(self, img_size=518, patch_size=14, in_chans=3, embed_dim=384, norm_layer=None):
        super().__init__()
        num_patches = (img_size // patch_size) ** 2
        self.img_size = img_size
        self.patch_size = patch_size
        self.num_patches = num_patches
        self.proj = nn.Conv2d(in_chans, embed_dim, kernel_size=patch_size, stride=patch_size, bias=True)
        self.norm = norm_layer(embed_dim, eps=1e-6) if norm_layer else nn.Identity()

    def forward(self, x):
        B, C, H, W = x.shape
        x = self.proj(x).flatten(2).transpose(1, 2)  # B  N  D
        x = self.norm(x)
        return x


class Attention(nn.Module):
    """MemEffAttention equivalent (scaled-dot-product fallback)."""

    def __init__(self, dim=384, num_heads=6, qkv_bias=True, proj_bias=True, qk_scale=None):
        super().__init__()
        self.num_heads = num_heads
        head_dim = dim // num_heads
        self.scale = qk_scale or head_dim ** -0.5
        self.qkv = nn.Linear(dim, dim * 3, bias=qkv_bias)
        self.proj = nn.Linear(dim, dim, bias=proj_bias)

    def forward(self, x):
        B, N, C = x.shape
        qkv = self.qkv(x).reshape(B, N, 3, self.num_heads, C // self.num_heads)
        qkv = qkv.permute(2, 0, 3, 1, 4)
        q, k, v = qkv[0], qkv[1], qkv[2]
        attn = F.scaled_dot_product_attention(q, k, v, dropout_p=0.0)
        x = attn.transpose(1, 2).reshape(B, N, C)
        x = self.proj(x)
        return x


class Mlp(nn.Module):
    """dinov2 Mlp: fc1 -> GELU -> fc2."""

    def __init__(self, in_features=384, hidden_features=None, out_features=None, act_layer=nn.GELU):
        super().__init__()
        hidden_features = hidden_features or in_features
        out_features = out_features or in_features
        self.fc1 = nn.Linear(in_features, hidden_features)
        self.act = act_layer()
        self.fc2 = nn.Linear(hidden_features, out_features)

    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))


class LayerScale(nn.Module):
    def __init__(self, dim, init_values=1e-5):
        super().__init__()
        self.gamma = nn.Parameter(init_values * torch.ones(dim))

    def forward(self, x):
        return x * self.gamma


class Block(nn.Module):
    def __init__(self, dim=384, num_heads=6, mlp_ratio=4.0, init_values=1.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim, eps=1e-6)
        self.attn = Attention(dim=dim, num_heads=num_heads)
        self.norm2 = nn.LayerNorm(dim, eps=1e-6)
        self.mlp = Mlp(in_features=dim, hidden_features=int(dim * mlp_ratio))
        self.ls1 = LayerScale(dim, init_values)
        self.ls2 = LayerScale(dim, init_values)

    def forward(self, x):
        x = x + self.ls1(self.attn(self.norm1(x)))
        x = x + self.ls2(self.mlp(self.norm2(x)))
        return x


class DinoVisionTransformer(nn.Module):
    """Param-faithful subset of facebookresearch/dinov2 DinoVisionTransformer."""

    def __init__(
        self,
        img_size=518,
        patch_size=14,
        embed_dim=384,
        depth=12,
        num_heads=6,
        mlp_ratio=4.0,
        init_values=1.0,
        interpolate_offset=0.1,
        interpolate_antialias=False,
    ):
        super().__init__()
        self.embed_dim = embed_dim
        self.num_tokens = 1
        self.patch_size = patch_size
        self.interpolate_antialias = interpolate_antialias
        self.interpolate_offset = interpolate_offset

        self.patch_embed = PatchEmbed(img_size=img_size, patch_size=patch_size, embed_dim=embed_dim)
        num_patches = self.patch_embed.num_patches
        self.cls_token = nn.Parameter(torch.zeros(1, 1, embed_dim))
        self.pos_embed = nn.Parameter(torch.zeros(1, num_patches + self.num_tokens, embed_dim))
        self.blocks = nn.ModuleList([Block(embed_dim, num_heads, mlp_ratio, init_values) for _ in range(depth)])
        self.norm = nn.LayerNorm(embed_dim, eps=1e-6)
        self.mask_token = nn.Parameter(torch.zeros(1, embed_dim))

    def interpolate_pos_encoding(self, x, w, h):
        prev_dtype = x.dtype
        npatch = x.shape[1] - 1
        N = self.pos_embed.shape[1] - 1
        if npatch == N and w == h:
            return self.pos_embed
        pos_embed = self.pos_embed.float()
        class_pos_embed = pos_embed[:, 0]
        patch_pos_embed = pos_embed[:, 1:]
        w0 = w // self.patch_size
        h0 = h // self.patch_size
        M = int(round(N ** 0.5))
        assert N == M * M
        sx = float(w0 + self.interpolate_offset) / M
        sy = float(h0 + self.interpolate_offset) / M
        patch_pos_embed = F.interpolate(
            patch_pos_embed.reshape(1, M, M, self.embed_dim).permute(0, 3, 1, 2),
            mode="bicubic",
            antialias=self.interpolate_antialias,
            scale_factor=(sx, sy),
        )
        patch_pos_embed = patch_pos_embed.permute(0, 2, 3, 1).view(1, -1, self.embed_dim)
        return torch.cat((class_pos_embed.unsqueeze(0), patch_pos_embed), dim=1).to(prev_dtype)

    def prepare_tokens(self, x):
        B, _, w, h = x.shape
        x = self.patch_embed(x)
        x = torch.cat((self.cls_token.expand(B, -1, -1), x), dim=1)
        x = x + self.interpolate_pos_encoding(x, w, h)
        return x

    def forward_features(self, x, masks=None):
        x = self.prepare_tokens(x)
        for blk in self.blocks:
            x = blk(x)
        x_norm = self.norm(x)
        return {
            "x_norm_clstoken": x_norm[:, 0],
            "x_norm_regtokens": x_norm[:, 1:1],
            "x_norm_patchtokens": x_norm[:, 1:],
            "x_prenorm": x,
            "masks": masks,
        }

    def forward(self, x):
        return self.forward_features(x)


def dinov2_vits14(img_size=518, patch_size=14):
    """Build the exact architecture behind torch.hub's 'dinov2_vits14'."""
    return DinoVisionTransformer(img_size=img_size, patch_size=patch_size)