"""
DINOv2 ViT-B/14 Fine-tuning for AI-Generated Video Detection

Usage:
  python train_dinov2.py --preprocess --train       # Preprocess then train (full pipeline)
  python train_dinov2.py --preprocess               # Preprocess only
  python train_dinov2.py --train                    # Train only (requires pre-extracted frames)
  python train_dinov2.py --train --dry-run          # Quick test: 1 epoch, 4 batch
"""

import os
import csv
import json
import math
import random
import time
import argparse
import logging
from pathlib import Path

import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from transformers import AutoModel, AutoImageProcessor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("dinov2_train")

ROOT = Path("/content")
PROJECT_ROOT = Path("/content")
SPLITS_DIR = PROJECT_ROOT / "outputs" / "ai_detector" / "splits"
CHECKPOINT_DIR = PROJECT_ROOT / "outputs" / "ai_detector" / "checkpoints"
WEIGHTS_DIR = "facebook/dinov2-base"
PROCESSED_DIR = PROJECT_ROOT / "outputs" / "ai_detector" / "processed"


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_split(csv_path: Path) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sample_frame_indices(total_frames: int, n_samples: int) -> list[int]:
    if total_frames <= n_samples:
        return list(range(total_frames))
    step = total_frames / n_samples
    return [int(i * step + step / 2) for i in range(n_samples)]


def get_video_frame_count(video_path: str) -> int:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return count


def preprocess_split(split_name: str, rows: list[dict], n_frames: int, frame_size: int = 256):
    out_dir = PROCESSED_DIR / split_name
    out_dir.mkdir(parents=True, exist_ok=True)

    meta_rows = []
    t0 = time.time()
    failed = 0

    for i, row in enumerate(rows):
        video_path = row["path"]
        label = int(row["label"])
        video_name = row["video_name"].replace(".mp4", "")

        video_dir = out_dir / video_name
        video_dir.mkdir(exist_ok=True)

        existing = sorted(video_dir.glob("frame_*.jpg"))
        if len(existing) >= n_frames:
            for fp in existing[:n_frames]:
                meta_rows.append({
                    "frame_path": str(fp),
                    "label": label,
                    "video_name": row["video_name"],
                    "source": row.get("source", ""),
                })
            if (i + 1) % 50 == 0:
                log.info(f"  [{split_name}] {i+1}/{len(rows)} (cached)")
            continue

        total_frames = get_video_frame_count(video_path)
        if total_frames == 0:
            failed += 1
            continue

        frame_indices = sample_frame_indices(total_frames, n_frames)

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            failed += 1
            continue

        saved = []
        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if not ret:
                continue
            resized = cv2.resize(frame, (frame_size, frame_size), interpolation=cv2.INTER_AREA)
            fname = f"frame_{len(saved):03d}.jpg"
            fpath = video_dir / fname
            cv2.imwrite(str(fpath), resized, [cv2.IMWRITE_JPEG_QUALITY, 95])
            saved.append(str(fpath))
        cap.release()

        for fp in saved:
            meta_rows.append({
                "frame_path": fp,
                "label": label,
                "video_name": row["video_name"],
                "source": row.get("source", ""),
            })

        if (i + 1) % 50 == 0:
            elapsed = time.time() - t0
            rate = (i + 1) / elapsed
            eta = (len(rows) - i - 1) / rate
            log.info(f"  [{split_name}] {i+1}/{len(rows)} ({rate:.1f} vid/s, ETA {eta:.0f}s)")

    meta_csv = PROCESSED_DIR / f"{split_name}_metadata.csv"
    with open(meta_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["frame_path", "label", "video_name", "source"])
        writer.writeheader()
        writer.writerows(meta_rows)

    elapsed = time.time() - t0
    n_videos = len(set(r["video_name"] for r in meta_rows))
    n_frames_total = len(meta_rows)
    log.info(
        f"  [{split_name}] Done: {n_videos} videos, {n_frames_total} frames, "
        f"{failed} failed, {elapsed:.1f}s"
    )
    return meta_csv


def preprocess_all(args):
    log.info("=== Preprocessing: extracting frames to disk ===")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    train_rows = load_split(SPLITS_DIR / "train_split.csv")
    val_rows = load_split(SPLITS_DIR / "validation_split.csv")
    test_rows = load_split(SPLITS_DIR / "test_split.csv")

    log.info(f"Splits: train={len(train_rows)}, val={len(val_rows)}, test={len(test_rows)}")

    preprocess_split("train", train_rows, args.frames_per_video_train, args.frame_size)
    preprocess_split("val", val_rows, args.frames_per_video_val, args.frame_size)
    preprocess_split("test", test_rows, args.frames_per_video_test, args.frame_size)

    log.info("=== Preprocessing complete ===")


class AIFrameDataset(Dataset):
    def __init__(self, metadata_csv: Path, processor, augment=False, hflip_prob=0.5, color_jitter=0.2):
        self.samples = []
        self.processor = processor
        self.augment = augment
        self.hflip_prob = hflip_prob
        self.color_jitter = color_jitter

        with open(metadata_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            video_frames = {}
            for row in reader:
                vn = row["video_name"]
                if vn not in video_frames:
                    video_frames[vn] = {"label": int(row["label"]), "frames": []}
                video_frames[vn]["frames"].append(self._remap_path(row["frame_path"]))

        for vn, data in video_frames.items():
            valid = [fp for fp in data["frames"] if os.path.isfile(fp)]
            if valid:
                self.samples.append({
                    "video_name": vn,
                    "label": data["label"],
                    "frames": valid,
                })

        n_real = sum(1 for s in self.samples if s["label"] == 1)
        n_fake = sum(1 for s in self.samples if s["label"] == 0)
        log.info(f"Dataset: {len(self.samples)} videos (real={n_real}, fake={n_fake})")

    @staticmethod
    def _remap_path(fp: str) -> str:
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

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        label = sample["label"]

        frames = []
        for fp in sample["frames"]:
            img = cv2.imread(fp)
            if img is None:
                continue
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            frames.append(img_rgb)

        if not frames:
            frames = [np.zeros((224, 224, 3), dtype=np.uint8)]

        augmented = []
        for frame in frames:
            f = frame.copy()
            if self.augment:
                if random.random() < self.hflip_prob:
                    f = np.flip(f, axis=1).copy()
                if self.color_jitter > 0:
                    f = f.astype(np.float32)
                    c = self.color_jitter
                    f[:, :, 0] *= random.uniform(1 - c, 1 + c)
                    f[:, :, 1] *= random.uniform(1 - c, 1 + c)
                    f[:, :, 2] *= random.uniform(1 - c, 1 + c)
                    f = np.clip(f, 0, 255).astype(np.uint8)
            augmented.append(np.clip(f, 0, 255).astype(np.uint8))

        inputs = self.processor(images=augmented, return_tensors="pt")
        pixel_values = inputs["pixel_values"]

        return {
            "pixel_values": pixel_values,
            "label": torch.tensor(label, dtype=torch.long),
            "video_name": sample["video_name"],
            "n_frames": pixel_values.shape[0],
        }


def collate_variable_frames(batch):
    max_frames = max(item["n_frames"] for item in batch)
    all_pixels = []
    all_labels = []
    for item in batch:
        pv = item["pixel_values"]
        n = pv.shape[0]
        if n < max_frames:
            pad = torch.zeros(max_frames - n, *pv.shape[1:])
            pv = torch.cat([pv, pad], dim=0)
        all_pixels.append(pv)
        all_labels.append(item["label"])
    return {
        "pixel_values": torch.stack(all_pixels),
        "labels": torch.stack(all_labels),
        "frame_counts": torch.tensor([item["n_frames"] for item in batch]),
    }


class DINOv2Classifier(nn.Module):
    def __init__(self, backbone, embed_dim=768, num_classes=2, unfreeze_last_n=0):
        super().__init__()
        self.backbone = backbone
        self.embed_dim = embed_dim
        self.head = nn.Sequential(
            nn.Linear(embed_dim, num_classes),
        )
        for param in self.backbone.parameters():
            param.requires_grad = False
        self.backbone.eval()
        if unfreeze_last_n > 0:
            self.unfreeze_last_n(unfreeze_last_n)

    def unfreeze_last_n(self, n: int):
        encoder = self.backbone.encoder
        total_layers = len(encoder.layer)
        for i in range(total_layers - n, total_layers):
            for param in encoder.layer[i].parameters():
                param.requires_grad = True
        log.info(f"Unfroze last {n} of {total_layers} transformer blocks")

    def forward(self, pixel_values, frame_counts=None):
        B, T, C, H, W = pixel_values.shape
        flat = pixel_values.view(B * T, C, H, W)
        outputs = self.backbone(flat)
        cls_tokens = outputs.last_hidden_state[:, 0, :]
        cls_tokens = cls_tokens.view(B, T, self.embed_dim)
        if frame_counts is not None:
            mask = torch.arange(T, device=pixel_values.device).unsqueeze(0) < frame_counts.unsqueeze(1)
            mask = mask.unsqueeze(-1).float()
            pooled = (cls_tokens * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)
        else:
            pooled = cls_tokens.mean(dim=1)
        return self.head(pooled)


class CosineWarmupScheduler:
    def __init__(self, optimizer, warmup_epochs, total_epochs, base_lr):
        self.optimizer = optimizer
        self.warmup_epochs = warmup_epochs
        self.total_epochs = total_epochs
        self.base_lr = base_lr

    def step(self, epoch):
        if epoch < self.warmup_epochs:
            lr = self.base_lr * (epoch + 1) / self.warmup_epochs
        else:
            progress = (epoch - self.warmup_epochs) / max(1, self.total_epochs - self.warmup_epochs)
            lr = self.base_lr * 0.5 * (1 + math.cos(math.pi * progress))
        for pg in self.optimizer.param_groups:
            if pg["lr"] > 0:
                pg["lr"] = lr * pg.get("lr_scale", 1.0)
        return lr


def compute_metrics(preds, labels):
    preds = np.array(preds)
    labels = np.array(labels)
    tp = int(((preds == 0) & (labels == 0)).sum())
    tn = int(((preds == 1) & (labels == 1)).sum())
    fp = int(((preds == 0) & (labels == 1)).sum())
    fn = int(((preds == 1) & (labels == 0)).sum())
    total = len(labels)
    accuracy = (tp + tn) / total * 100 if total > 0 else 0
    precision = tp / (tp + fp) * 100 if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) * 100 if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    specificity = tn / (tn + fp) * 100 if (tn + fp) > 0 else 0
    return {
        "accuracy": round(accuracy, 2),
        "precision": round(precision, 2),
        "recall": round(recall, 2),
        "f1": round(f1, 2),
        "specificity": round(specificity, 2),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
    }


@torch.no_grad()
def evaluate(model, dataloader, device, threshold=0.5):
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []
    total_loss = 0
    n_batches = 0
    for batch in dataloader:
        pv = batch["pixel_values"].to(device)
        labels = batch["labels"].to(device)
        fc = batch["frame_counts"].to(device)
        logits = model(pv, fc)
        loss = F.cross_entropy(logits, labels)
        total_loss += loss.item()
        n_batches += 1
        probs = F.softmax(logits, dim=-1)
        ai_probs = probs[:, 0]
        preds = (ai_probs > threshold).long()
        all_preds.extend(preds.cpu().tolist())
        all_labels.extend(labels.cpu().tolist())
        all_probs.extend(ai_probs.cpu().tolist())
    metrics = compute_metrics(all_preds, all_labels)
    metrics["loss"] = round(total_loss / max(n_batches, 1), 4)
    metrics["threshold"] = threshold
    return metrics


def find_optimal_threshold(model, dataloader, device):
    model.eval()
    all_probs = []
    all_labels = []
    with torch.no_grad():
        for batch in dataloader:
            pv = batch["pixel_values"].to(device)
            labels = batch["labels"].to(device)
            fc = batch["frame_counts"].to(device)
            logits = model(pv, fc)
            probs = F.softmax(logits, dim=-1)
            all_probs.extend(probs[:, 0].cpu().tolist())
            all_labels.extend(labels.cpu().tolist())
    best_f1 = 0
    best_thresh = 0.5
    for t in np.arange(0.2, 0.9, 0.01):
        preds = (np.array(all_probs) > t).astype(int)
        m = compute_metrics(preds.tolist(), all_labels)
        if m["f1"] > best_f1:
            best_f1 = m["f1"]
            best_thresh = round(float(t), 2)
    log.info(f"Optimal threshold: {best_thresh} (val F1={best_f1:.2f})")
    return best_thresh, best_f1


def train_one_epoch(model, dataloader, optimizer, device):
    model.train()
    backbone_trainable = any(
        p.requires_grad for p in model.backbone.parameters()
    )
    if not backbone_trainable:
        model.backbone.eval()
    total_loss = 0
    correct = 0
    total = 0
    n_batches = 0
    for batch in dataloader:
        pv = batch["pixel_values"].to(device)
        labels = batch["labels"].to(device)
        fc = batch["frame_counts"].to(device)
        logits = model(pv, fc)
        loss = F.cross_entropy(logits, labels)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += loss.item()
        n_batches += 1
        preds = (F.softmax(logits, dim=-1)[:, 0] > 0.5).long()
        correct += (preds == labels).sum().item()
        total += labels.size(0)
    return total_loss / max(n_batches, 1), correct / max(total, 1) * 100


def train(args):
    set_seed(args.seed)
    device = torch.device(args.device)
    log.info(f"Device: {device}")

    log.info("Loading DINOv2 processor and backbone...")
    processor = AutoImageProcessor.from_pretrained(WEIGHTS_DIR)
    backbone = AutoModel.from_pretrained(WEIGHTS_DIR)
    backbone.to(device)
    backbone.eval()
    embed_dim = backbone.config.hidden_size
    log.info(f"Embed dim: {embed_dim}")

    train_meta = PROCESSED_DIR / "train_metadata.csv"
    val_meta = PROCESSED_DIR / "val_metadata.csv"
    test_meta = PROCESSED_DIR / "test_metadata.csv"
    for p in [train_meta, val_meta, test_meta]:
        if not p.exists():
            log.error(f"Missing {p} — run with --preprocess first")
            return

    train_dataset = AIFrameDataset(train_meta, processor, augment=True,
                                    hflip_prob=args.hflip_prob, color_jitter=args.color_jitter)
    val_dataset = AIFrameDataset(val_meta, processor, augment=False)

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True,
                               num_workers=args.num_workers, collate_fn=collate_variable_frames)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False,
                             num_workers=args.num_workers, collate_fn=collate_variable_frames)

    total_epochs = args.epochs_stage1 + args.epochs_stage2

    model = DINOv2Classifier(backbone, embed_dim=embed_dim, num_classes=2, unfreeze_last_n=0)
    model.to(device)

    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_params = sum(p.numel() for p in model.parameters())
    log.info(f"Stage 1: trainable={trainable:,}/{total_params:,}")

    head_params = list(model.head.parameters())
    optimizer = torch.optim.AdamW(
        [{"params": head_params, "lr": args.head_lr, "lr_scale": 1.0}],
        weight_decay=args.weight_decay,
    )
    scheduler = CosineWarmupScheduler(optimizer, args.warmup_epochs, total_epochs, args.head_lr)

    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    best_val_f1 = 0
    best_threshold = 0.5
    patience_counter = 0
    start_epoch = 0
    stage = 1
    history = []

    candidate_ckpt_path = CHECKPOINT_DIR / "ai_candidate_best.pth"
    resume_ckpt_path = CHECKPOINT_DIR / "training_checkpoint.pth"

    if resume_ckpt_path.exists():
        log.info("Resuming from checkpoint...")
        ckpt = torch.load(resume_ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"], strict=False)
        start_epoch = ckpt.get("epoch", 0) + 1
        best_val_f1 = ckpt.get("best_val_f1", 0)
        best_threshold = ckpt.get("best_threshold", 0.5)
        stage = ckpt.get("stage", 1)
        history = ckpt.get("history", [])
        log.info(f"Resumed from epoch {start_epoch}, best_f1={best_val_f1:.4f}, stage={stage}")

    for epoch in range(start_epoch, total_epochs):
        if epoch == args.epochs_stage1 and stage == 1:
            stage = 2
            log.info(f"=== Stage 2: unfreezing last {args.unfreeze_last_n_blocks} blocks ===")
            model.unfreeze_last_n(args.unfreeze_last_n_blocks)

            head_params = list(model.head.parameters())
            unfrozen_params = [p for p in model.parameters()
                               if p.requires_grad and not any(p is hp for hp in head_params)]
            optimizer = torch.optim.AdamW([
                {"params": head_params, "lr": args.head_lr, "lr_scale": 1.0},
                {"params": unfrozen_params, "lr": args.backbone_lr, "lr_scale": 1.0},
            ], weight_decay=args.weight_decay)
            scheduler = CosineWarmupScheduler(optimizer, args.warmup_epochs, total_epochs, args.head_lr)

            trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
            log.info(f"Stage 2: trainable={trainable:,}/{total_params:,}")

        epoch_stage = 1 if epoch < args.epochs_stage1 else 2
        lr = scheduler.step(epoch)

        t0 = time.time()
        train_loss, train_acc = train_one_epoch(model, train_loader, optimizer, device)
        train_time = time.time() - t0

        t0 = time.time()
        val_metrics = evaluate(model, val_loader, device, threshold=best_threshold)
        val_time = time.time() - t0

        log.info(
            f"Epoch {epoch:02d} (S{epoch_stage}) | "
            f"train_loss={train_loss:.4f} acc={train_acc:.1f} ({train_time:.1f}s) | "
            f"val_loss={val_metrics['loss']:.4f} acc={val_metrics['accuracy']:.1f} "
            f"f1={val_metrics['f1']:.1f} spec={val_metrics['specificity']:.1f} ({val_time:.1f}s) | "
            f"lr={optimizer.param_groups[0]['lr']:.2e}"
        )

        history.append({
            "epoch": epoch, "stage": epoch_stage,
            "train_loss": round(train_loss, 4), "train_acc": round(train_acc, 2),
            "val_loss": val_metrics["loss"], "val_acc": val_metrics["accuracy"],
            "val_f1": val_metrics["f1"], "val_spec": val_metrics["specificity"],
            "lr": optimizer.param_groups[0]["lr"],
            "train_time": round(train_time, 1), "val_time": round(val_time, 1),
        })

        best_threshold, opt_val_f1 = find_optimal_threshold(model, val_loader, device)
        if opt_val_f1 > best_val_f1:
            best_val_f1 = opt_val_f1
            patience_counter = 0
            state = {
                "epoch": epoch, "stage": epoch_stage,
                "model_state_dict": model.state_dict(),
                "best_val_f1": best_val_f1, "best_threshold": best_threshold,
                "config": vars(args), "history": history,
            }
            torch.save(state, candidate_ckpt_path)
            torch.save(model.state_dict(), CHECKPOINT_DIR / "best_model.pth")
            log.info(f"  New best F1={best_val_f1:.4f}, threshold={best_threshold}")
        else:
            patience_counter += 1
            log.info(f"  No improvement ({patience_counter}/{args.early_stop_patience})")

        torch.save({
            "epoch": epoch, "stage": stage,
            "model_state_dict": model.state_dict(),
            "best_val_f1": best_val_f1, "best_threshold": best_threshold,
            "history": history,
        }, resume_ckpt_path)

        if patience_counter >= args.early_stop_patience and epoch >= args.early_stop_min_epochs:
            log.info(f"Early stopping at epoch {epoch}")
            break

    log.info(f"Training complete. Best val F1={best_val_f1:.4f}, threshold={best_threshold}")

    log.info("=== Final Evaluation on Test Set ===")
    test_dataset = AIFrameDataset(test_meta, processor, augment=False)
    test_loader = DataLoader(test_dataset, batch_size=args.batch_size, shuffle=False,
                              num_workers=args.num_workers, collate_fn=collate_variable_frames)

    if candidate_ckpt_path.exists():
        state = torch.load(candidate_ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(state["model_state_dict"])

    test_metrics = evaluate(model, test_loader, device, threshold=best_threshold)
    log.info(f"Test: acc={test_metrics['accuracy']:.1f} prec={test_metrics['precision']:.1f} "
             f"rec={test_metrics['recall']:.1f} f1={test_metrics['f1']:.1f} "
             f"spec={test_metrics['specificity']:.1f}")

    deploy_state = {
        "model_state_dict": model.state_dict(),
        "threshold": best_threshold,
        "config": vars(args),
        "val_f1": best_val_f1,
        "test_metrics": test_metrics,
    }
    torch.save(deploy_state, CHECKPOINT_DIR / "best_model.pth")
    log.info(f"Deploy checkpoint saved to {CHECKPOINT_DIR / 'best_model.pth'}")

    eval_path = PROJECT_ROOT / "outputs" / "ai_detector" / "eval_dinov2.json"
    eval_result = {
        "val_best_f1": best_val_f1,
        "val_best_threshold": best_threshold,
        "test": test_metrics,
        "history": history,
    }
    with open(eval_path, "w") as f:
        json.dump(eval_result, f, indent=2, default=str)
    log.info(f"Evaluation results saved to {eval_path}")

    if resume_ckpt_path.exists():
        resume_ckpt_path.unlink()
    log.info("Cleaned up training checkpoint")


def main():
    parser = argparse.ArgumentParser(description="DINOv2 ViT-B/14 Fine-tuning")
    parser.add_argument("--preprocess", action="store_true", help="Extract frames to disk before training")
    parser.add_argument("--train", action="store_true", help="Run training")
    parser.add_argument("--preprocess-only", action="store_true", help="Preprocess only, no training")
    parser.add_argument("--dry-run", action="store_true", help="Quick test: 1 epoch, batch 4")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--epochs-stage1", type=int, default=5)
    parser.add_argument("--epochs-stage2", type=int, default=15)
    parser.add_argument("--head-lr", type=float, default=3e-4)
    parser.add_argument("--backbone-lr", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--warmup-epochs", type=int, default=3)
    parser.add_argument("--early-stop-patience", type=int, default=5)
    parser.add_argument("--early-stop-min-epochs", type=int, default=5)
    parser.add_argument("--frames-per-video-train", type=int, default=10)
    parser.add_argument("--frames-per-video-val", type=int, default=8)
    parser.add_argument("--frames-per-video-test", type=int, default=8)
    parser.add_argument("--frame-size", type=int, default=256)
    parser.add_argument("--unfreeze-last-n-blocks", type=int, default=4)
    parser.add_argument("--hflip-prob", type=float, default=0.5)
    parser.add_argument("--color-jitter", type=float, default=0.2)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    if args.dry_run:
        args.epochs_stage1 = 1
        args.epochs_stage2 = 0
        args.batch_size = min(args.batch_size, 4)
        args.frames_per_video_train = 3
        args.frames_per_video_val = 3
        args.frames_per_video_test = 3
        log.info("DRY RUN: 1 epoch, batch=%d, 3 frames/video", args.batch_size)

    if not args.preprocess and not args.train and not args.preprocess_only:
        args.preprocess = True
        args.train = True
        log.info("No flags specified — running full pipeline (preprocess + train)")

    if args.preprocess_only:
        args.preprocess = True
        args.train = False

    if args.preprocess:
        preprocess_all(args)

    if args.train:
        train(args)


if __name__ == "__main__":
    main()
