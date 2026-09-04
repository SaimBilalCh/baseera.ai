"""
Pre-extract frozen DINOv2 CLS embeddings for all videos (once, deterministic).

Usage (Colab, GPU):
  !python extract_features.py --device cuda

Outputs (per split):
  /content/outputs/ai_detector/features/{split}_features.npz
    keys: features [N, 768], labels [N], video_names [N]

Re-running skips splits already extracted (fast).
"""
import argparse, os, csv, time, random
from pathlib import Path

import numpy as np
import cv2
import torch
from transformers import AutoModel, AutoImageProcessor

PROCESSED_DIR = Path("/content/outputs/ai_detector/processed")
FEATURES_DIR = Path("/content/outputs/ai_detector/features")
WEIGHTS = "facebook/dinov2-base"

SPLITS = {
    "train": "train_metadata.csv",
    "val": "val_metadata.csv",
    "test": "test_metadata.csv",
}


def remap_path(fp: str) -> str:
    marker = "outputs/ai_detector/processed/"
    norm = fp.replace("\\", "/")
    idx = norm.find(marker)
    if idx != -1:
        rel = norm[idx + len(marker):]
        base = str(PROCESSED_DIR).replace("\\", "/")
        if base.endswith("/"):
            base = base[:-1]
        return base + "/" + rel
    return norm


def load_video_meta(split: str) -> tuple[list[list[str]], list[int], list[str]]:
    rows = list(csv.DictReader(open(PROCESSED_DIR / SPLITS[split], newline="", encoding="utf-8")))
    frames_by_video = {}
    labels_by_video = {}
    for r in rows:
        vn = r["video_name"]
        if vn not in frames_by_video:
            frames_by_video[vn] = []
            labels_by_video[vn] = int(r["label"])
        frames_by_video[vn].append(remap_path(r["frame_path"]))
    vids = list(frames_by_video.keys())
    return [frames_by_video[v] for v in vids], [labels_by_video[v] for v in vids], vids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--max-frames", type=int, default=10)
    args = ap.parse_args()
    device = torch.device(args.device)

    processor = AutoImageProcessor.from_pretrained(WEIGHTS)
    model = AutoModel.from_pretrained(WEIGHTS).to(device)
    model.eval()
    embed_dim = model.config.hidden_size

    FEATURES_DIR.mkdir(parents=True, exist_ok=True)

    for split, _ in SPLITS.items():
        out_path = FEATURES_DIR / f"{split}_features.npz"
        if out_path.exists():
            print(f"[{split}] already done, skipping.", flush=True)
            continue

        frame_lists, labels, vids = load_video_meta(split)
        print(f"[{split}] {len(vids)} videos, extracting...", flush=True)

        feats = np.zeros((len(vids), embed_dim), dtype=np.float32)
        t0 = time.time()
        with torch.no_grad():
            for i, (fps, lbl) in enumerate(zip(frame_lists, labels)):
                imgs = []
                for fp in fps[: args.max_frames]:
                    img = cv2.imread(fp)
                    if img is not None:
                        imgs.append(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                if imgs:
                    inputs = processor(images=imgs, return_tensors="pt")
                    pv = inputs["pixel_values"].to(device)
                    out = model(pv)
                    cls = out.last_hidden_state[:, 0, :]      # [T, 768]
                    feats[i] = cls.mean(dim=0).cpu().numpy()
                if (i + 1) % 25 == 0:
                    rate = (i + 1) / (time.time() - t0)
                    eta = (len(vids) - i - 1) / rate
                    print(f"  {i+1}/{len(vids)} ({rate:.1f} vid/s, ETA {eta:.0f}s)", flush=True)

        np.savez_compressed(
            out_path,
            features=feats,
            labels=np.array(labels),
            video_names=np.array(vids),
        )
        print(f"[{split}] saved {out_path} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
