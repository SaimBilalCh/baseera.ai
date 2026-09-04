"""
Diagnose DINOv2 frozen-feature separability on the AI/video dataset.
Run on Colab with GPU. Reports whether frozen CLS embeddings separate fake vs real.

Usage:
  !python diagnose_features.py --device cuda
"""
import argparse, os, csv, random, time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from transformers import AutoModel, AutoImageProcessor

from train_dinov2 import AIFrameDataset

PROCESSED_DIR = Path("/content/outputs/ai_detector/processed")
WEIGHTS = "facebook/dinov2-base"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--max-videos", type=int, default=120)
    ap.add_argument("--frames", type=int, default=6)
    args = ap.parse_args()
    device = torch.device(args.device)

    processor = AutoImageProcessor.from_pretrained(WEIGHTS)
    model = AutoModel.from_pretrained(WEIGHTS).to(device).eval()

    # Build small dataset of first N videos
    train_rows = list(csv.DictReader(open(PROCESSED_DIR / "train_metadata.csv", newline="", encoding="utf-8")))
    labels_by_video = {}
    frames_by_video = {}
    for r in train_rows:
        vn = r["video_name"]
        if vn not in frames_by_video:
            frames_by_video[vn] = []
            labels_by_video[vn] = int(r["label"])
        frames_by_video[vn].append(AIFrameDataset._remap_path(r["frame_path"]))

    fake_videos = [kv for kv in frames_by_video.items() if labels_by_video[kv[0]] == 0]
    real_videos = [kv for kv in frames_by_video.items() if labels_by_video[kv[0]] == 1]
    n_per = min(args.max_videos // 2, len(fake_videos), len(real_videos))
    random.seed(42)
    fake_sample = random.sample(fake_videos, n_per)
    real_sample = random.sample(real_videos, n_per)
    videos = fake_sample + real_sample
    random.shuffle(videos)

    print(f"Analyzing {len(videos)} videos with evaluated frozen CLS embeddings...", flush=True)

    # Extract mean-CLS embedding per video (frozen, no grad)
    feats, labs = [], []
    t0 = time.time()
    with torch.no_grad():
        for vn, fps in videos:
            imgs = []
            for fp in fps[: args.frames]:
                import cv2
                img = cv2.imread(fp)
                if img is not None:
                    imgs.append(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            if not imgs:
                continue
            inputs = processor(images=imgs, return_tensors="pt")
            pv = inputs["pixel_values"].to(device)
            out = model(pv)
            cls = out.last_hidden_state[:, 0, :]      # [T, 768]
            feat = cls.mean(dim=0).cpu().numpy()       # mean over frames
            feats.append(feat)
            labs.append(labels_by_video[vn])

    feats = np.array(feats)
    labs = np.array(labs)
    print(f"Extracted {feats.shape[0]} embeddings in {time.time()-t0:.1f}s", flush=True)
    print(f"Class balance: fake(0)={np.sum(labs==0)}, real(1)={np.sum(labs==1)}", flush=True)

    # Lightweight separability: logistic regression on features
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score
    clf = LogisticRegression(max_iter=1000, C=0.1)
    scores = cross_val_score(clf, feats, labs, cv=5, scoring="accuracy")
    print("")
    print("=== FROZEN FEATURE SEPARABILITY ===")
    print(f"5-fold CV accuracy: {scores.mean()*100:.1f}% +/- {scores.std()*100:.1f}%")
    print("(balanced random = 50%; good separation = 75%+)")
    print("")
    if scores.mean() < 0.6:
        print("VERDICT: Frozen CLS features barely separate classes.")
        print("  -> The head can't learn much. Need unfreezing, different features,")
        print("     or a different architecture.")
    else:
        print("VERDICT: Features ARE separable. Training issue is optimizer/LR/head.")


if __name__ == "__main__":
    main()
