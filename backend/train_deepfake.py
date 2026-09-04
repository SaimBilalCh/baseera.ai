"""
Retrain the EfficientNet-B0 deepfake detector (Track B) - two-phase.

Reproduces the deployed model's architecture and EXACT preprocessing:
  - Architecture : DeepfakeDetector (EfficientNet-B0 backbone + Linear(1280, 2))
                    from app.detection_pipeline.model.
  - Preprocessing: face crops produced by the SAME deployed pipeline
                    extract_face_frames_for_inference (blazeface primary +
                    mtcnn fallback, AdaptiveFrameSampler, FaceTracker,
                    224px, up to MAX_REPRESENTATIVE_FRAMES=15 crops per video).
                    Crops are cached once per video as a .npz and reused by
                    the trainer - no repeated video I/O, full GPU utilisation.
  - Class index 0 = DEEPFAKE (positive), index 1 = REAL so softmax[:,0] is the
    fake probability, identical to the deployed detector.

Fix vs the lost original config: class balancing (weighted loss / balanced
sampler) - original used "none".

USAGE (phases, mirror the Colab notebook):
  python train_deepfake.py --phase preprocess --data-root <root> --crops-dir <dir>
  python train_deepfake.py --phase split    --crops-dir <dir> --out-root <out>
  python train_deepfake.py --phase train    --crops-dir <dir> --out-root <out>

Outputs (--out-root):
  checkpoints/best_model.pth  (deployable, F1-tracked)
  checkpoints/last_model.pth
  splits.json / eval_report.json (metrics)
"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from torchvision import transforms

random.seed(42)
np.random.seed(42)
torch.manual_seed(42)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(42)

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.detection_pipeline.model import DeepfakeDetector          # noqa: E402
from app.detection_pipeline.preprocess import (                    # noqa: E402
    extract_face_frames_for_inference,
)

DATASET_ROOT_DEFAULT = r"D:\Saim\FYP 8th Semester\data\dataset\Deepfake-Detector"
CSV_NAME = "dataset_info_df.csv"
OUT_ROOT_DEFAULT = BACKEND_DIR / "outputs" / "deepfake_detector"
REAL_DIR = "Deepfake-Detector-Real"
FAKE_DIR = "Deepfake-Detector-Deepfake"
RESIZE = (224, 224)
BATCH = 16
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

IMG_MEAN = [0.485, 0.456, 0.406]
IMG_STD = [0.229, 0.224, 0.225]


# ---------------------------------------------------------------------------
# Data resolution + caching
# ---------------------------------------------------------------------------
def build_samples(dataset_root, csv_file=None):
    """Return list of (video_path, label); label 0 = DEEPFAKE, 1 = REAL."""
    dataset_root = Path(dataset_root)
    real_dir = dataset_root / REAL_DIR
    fake_dir = dataset_root / FAKE_DIR

    def _scan(root, label):
        out = {}
        if root.exists():
            for p in root.rglob("*.mp4"):
                out[p.name] = (str(p), label)
        return out

    real_map = _scan(real_dir, 1)
    fake_map = _scan(fake_dir, 0)
    both = {**real_map, **fake_map}

    samples = []
    if csv_file and Path(csv_file).exists():
        with open(csv_file, "r", encoding="utf-8") as f:
            first = True
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.replace(",", "\t").split("\t")
                if len(parts) < 2:
                    continue
                if first:
                    first = False
                    if parts[0].strip().lower() == "video":
                        continue
                name, lab = parts[0].strip(), parts[1].strip()
                if name in both and lab in ("0", "1"):
                    samples.append((both[name][0], int(lab)))
    else:
        for name, (path, lab) in both.items():
            samples.append((path, lab))

    seen, uniq = set(), []
    for path, lab in samples:
        if path not in seen:
            seen.add(path)
            uniq.append((path, lab))
    return uniq


def resolve_label(name, manifest):
    """label from manifest dict {video_name: label} (0=deepfake,1=real)."""
    return manifest[name]


def cache_video_to_npz(video_path, label, out_npz, tmp_root):
    """Run deployed face-crop extraction, write one .npz with BGR uint8 crops."""
    out_npz = Path(out_npz)
    tmpdir = Path(tmp_root) / out_npz.stem
    tmpdir.mkdir(parents=True, exist_ok=True)
    try:
        raw = extract_face_frames_for_inference(video_path, output_dir=str(tmpdir), sample_size=15)
        face_paths = [sf["frame_path"] for sf in raw.get("selected_frames", [])]
        crops = []
        for fp in face_paths:
            img = cv2.imread(fp)  # BGR, same as inference
            if img is None:
                continue
            img = cv2.resize(img, RESIZE, interpolation=cv2.INTER_AREA)
            crops.append(img)
        if not crops:
            return "no_faces", 0
        arr = np.stack(crops)  # [T,224,224,3] uint8 BGR
        np.savez_compressed(out_npz, crops=arr, label=np.int64(label))
        return "ok", len(crops)
    except Exception as e:
        return f"error:{type(e).__name__}", 0
    finally:
        for f in tmpdir.glob("*"):
            try:
                f.unlink()
            except Exception:
                pass
        try:
            tmpdir.rmdir()
        except Exception:
            pass


def run_preprocess(dataset_root, csv_file, crops_dir, tmp_root=None, resume=True,
                   workers=1):
    crops_dir = Path(crops_dir)
    crops_dir.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tmp_root or (crops_dir / "_tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)

    samples = build_samples(dataset_root, csv_file)
    print(f"[Preprocess] {len(samples)} videos")

    stats = {"ok": 0, "no_faces": 0, "errors": 0, "faces_total": 0}
    manifest = {}
    for i, (vpath, label) in enumerate(samples, 1):
        name = Path(vpath).stem
        out_npz = crops_dir / f"{name}.npz"
        if resume and out_npz.exists():
            manifest[name] = label
            stats["ok"] += 1
            continue
        status, n = cache_video_to_npz(vpath, label, out_npz, tmp_root)
        if status == "ok":
            stats["ok"] += 1
            stats["faces_total"] += n
            manifest[name] = label
        elif status == "no_faces":
            stats["no_faces"] += 1
        else:
            stats["errors"] += 1
        if i % 25 == 0 or i == len(samples):
            print(f"  [{i}/{len(samples)}] ok={stats['ok']} no_faces={stats['no_faces']} "
                  f"err={stats['errors']} faces={stats['faces_total']}", flush=True)

    (crops_dir / "manifest.json").write_text(
        json.dumps({"labels": manifest, "stats": stats}, indent=2))
    print(f"[Preprocess] done -> {crops_dir}. stats={stats}")
    return stats


# ---------------------------------------------------------------------------
# Trainer dataset
# ---------------------------------------------------------------------------
class CachedCropVideoDataset(Dataset):
    """Loads pre-cached .npz crops. label 0 = DEEPFAKE, 1 = REAL."""
    def __init__(self, items, mean=IMG_MEAN, std=IMG_STD):
        # items: list of (npz_path, label, n_frames)
        self.items = items
        self.tf = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean, std),
        ])

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        npz, label, n = self.items[idx]
        d = np.load(npz, allow_pickle=True)
        crops = d["crops"]  # [T,224,224,3] uint8 BGR
        T = len(crops)
        if T == 0:
            crops = np.zeros((1, 224, 224, 3), dtype=np.uint8)
            T = 1
        # random temporal sample of n frames (always exactly n, padding short
        # videos by repeating existing crops so batches stack to [n,3,224,224])
        k = min(n, T)
        idxs = np.sort(np.random.choice(T, size=k, replace=False))
        frames = crops[idxs]
        if k < n:
            pad = n - k
            repeat_idx = np.random.choice(np.arange(k), size=pad, replace=True)
            frames = np.concatenate([frames, crops[idxs[repeat_idx]]], axis=0)
        frames = torch.stack([self.tf(f.astype(np.float32) / 255.0) for f in frames])
        return frames, int(label)


def evaluate(model, loader, device):
    model.eval()
    preds, targets = [], []
    with torch.no_grad():
        for frames, label in loader:
            frames = frames.to(device)
            b, t, c, h, w = frames.shape
            x = frames.view(b * t, c, h, w)
            logits, _ = model.forward_frame_logits(x)
            fake_prob = F.softmax(logits, dim=1)[:, 0].view(b, t).mean(dim=1)
            preds.extend((fake_prob >= 0.5).cpu().numpy().tolist())
            # dataset target: 1 = REAL, 0 = DEEPFAKE. Flipped to metric
            # convention (1 = DEEPFAKE, 0 = REAL) so it matches preds, where
            # pred==1 means deepfake. Without this, TP/TN are inverted and the
            # reported acc is the error rate (and best-F1 checkpoint selection
            # picks the worst epochs).
            targets.extend((1 - label).cpu().numpy().tolist())
    model.train()
    return compute_metrics(preds, targets)


def compute_metrics(preds, targets):
    preds = np.asarray(preds)
    targets = np.asarray(targets)
    # Both preds and targets use: 1 == DEEPFAKE (positive), 0 == REAL.
    # (evaluate flips the dataset label 1=REAL -> 1=DEEPFAKE before calling.)
    tp = int(((preds == 1) & (targets == 1)).sum())
    tn = int(((preds == 0) & (targets == 0)).sum())
    fp = int(((preds == 1) & (targets == 0)).sum())
    fn = int(((preds == 0) & (targets == 1)).sum())
    acc = (tp + tn) / max(1, len(targets))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    return {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1,
            "tp": tp, "tn": tn, "fp": fp, "fn": fn, "n": len(targets)}


def train_one_epoch(model, loader, optimizer, criterion, device, grad_accum=1):
    model.train()
    running = 0.0
    nb = 0
    for i, (frames, label) in enumerate(loader):
        frames = frames.to(device)
        label = label.to(device)
        b, t, c, h, w = frames.shape
        x = frames.view(b * t, c, h, w)
        logits, _ = model.forward_frame_logits(x)
        logits_v = logits.view(b, t, -1).mean(dim=1)
        loss = criterion(logits_v, label) / grad_accum
        loss.backward()
        if (i + 1) % grad_accum == 0:
            optimizer.step()
            optimizer.zero_grad()
        running += loss.item() * grad_accum
        nb += 1
    return running / max(1, nb)


def run_split(crops_dir, out_root, ratios=(0.7, 0.15, 0.15), seed=42, n_frames=14):
    crops_dir = Path(crops_dir)
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    manifest = json.loads((crops_dir / "manifest.json").read_text())["labels"]
    fake = []
    real = []
    for name, lab in manifest.items():
        npz = crops_dir / f"{name}.npz"
        if npz.exists():
            (fake if lab == 0 else real).append((str(npz), int(lab), n_frames))

    rng = random.Random(seed)
    splits = {"train": [], "val": [], "test": []}
    for pool in (fake, real):
        rng.shuffle(pool)
        n = len(pool)
        n_tr = int(n * ratios[0])
        n_va = int(n * ratios[1])
        splits["train"].extend(pool[:n_tr])
        splits["val"].extend(pool[n_tr:n_tr + n_va])
        splits["test"].extend(pool[n_tr + n_va:])
    for k in splits:
        rng.shuffle(splits[k])

    (out_root / "splits.json").write_text(json.dumps(splits, indent=2))
    print(f"[Split] train={len(splits['train'])} val={len(splits['val'])} "
          f"test={len(splits['test'])} (deepfake total={len(fake)}, real total={len(real)})")
    return splits


def audit_crops(crops_dir, items):
    """Verify each .npz loads and returns (counts_list, corrupt_list).

    Corrupt = file missing, unreadable, empty crops, or wrong crop shape.
    """
    counts, corrupt = [], []
    for npz_path, _, _ in items:
        try:
            d = np.load(npz_path, allow_pickle=True)
            crops = d["crops"]
            if crops.ndim == 4 and crops.shape[1:] == (224, 224, 3) and crops.shape[0] > 0:
                counts.append(int(crops.shape[0]))
            else:
                corrupt.append(str(npz_path))
        except Exception:
            corrupt.append(str(npz_path))
    return counts, corrupt


def run_train(crops_dir, out_root, epochs_head=8, epochs_finetune=12,
              head_lr=5e-4, backbone_lr=1e-4, batch=BATCH, n_frames=14,
              class_balance=True):
    out_root = Path(out_root)
    (out_root / "checkpoints").mkdir(parents=True, exist_ok=True)
    print(f"[Train] device={DEVICE}")

    splits_path = out_root / "splits.json"
    if not splits_path.exists():
        run_split(crops_dir, out_root, n_frames=n_frames)
    splits = json.loads(splits_path.read_text())
    train_s, val_s, test_s = splits["train"], splits["val"], splits["test"]

    # Audit .npz integrity + per-video crop counts, then adapt N_FRAMES so that
    # short videos aren't dominated by padded repeats.
    counts, corrupt = audit_crops(crops_dir, train_s + val_s + test_s)
    if corrupt:
        print(f"[Train] ERROR: {len(corrupt)} corrupt/missing .npz. Fix before training.")
        for c in corrupt[:10]:
            print("   ", c)
        return
    if counts:
        avg = sum(counts) / len(counts)
        med = sorted(counts)[len(counts) // 2]
        low = sum(1 for c in counts if c < n_frames)
        print(f"[Train] crop audit: avg={avg:.1f} median={med} "
              f"videos_with<{n_frames}_crops={low}/{len(counts)}")
        if med < n_frames:
            n_frames = max(4, med)
            print(f"[Train] lowering N_FRAMES to {n_frames} (median crops < target)")
    # Rebuild splits items with the (possibly lowered) n_frames.
    def _re_annotate(items, n):
        return [(p, l, n) for p, l, _ in items]
    train_s = _re_annotate(train_s, n_frames)
    val_s = _re_annotate(val_s, n_frames)
    test_s = _re_annotate(test_s, n_frames)

    train_ds = CachedCropVideoDataset(train_s)
    val_ds = CachedCropVideoDataset(val_s)
    test_ds = CachedCropVideoDataset(test_s)

    if class_balance:
        from collections import Counter
        cnt = Counter(l for _, l, _ in train_s)
        w1 = 1.0 / max(1, cnt.get(1, 0))   # real
        w0 = 1.0 / max(1, cnt.get(0, 0))   # deepfake
        weights = [w1 if s[1] == 1 else w0 for s in train_s]
        sampler = WeightedRandomSampler(weights, num_samples=len(weights), replacement=True)
        shuffle = False
    else:
        sampler, shuffle = None, True

    train_loader = DataLoader(train_ds, batch_size=batch, sampler=sampler,
                              shuffle=shuffle, num_workers=2, drop_last=False)
    val_loader = DataLoader(val_ds, batch_size=batch, shuffle=False, num_workers=2)
    test_loader = DataLoader(test_ds, batch_size=batch, shuffle=False, num_workers=2)

    model = DeepfakeDetector(pretrained=True)
    model.to(DEVICE)
    # Class balancing is done via the WeightedRandomSampler only. NOT also a
    # weighted loss - stacking both (3:1 sampler + 3:1 loss) over-inflates the
    # minority class and collapses val metrics.
    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.AdamW([
        {"params": model.fc.parameters(), "lr": head_lr, "weight_decay": 1e-4},
        {"params": model.backbone.parameters(), "lr": backbone_lr, "weight_decay": 1e-4},
    ])

    best_f1 = -1.0

    print("[Train] Stage 1: train head only")
    for p in model.backbone.parameters():
        p.requires_grad = False
    for e in range(epochs_head):
        t0 = time.time()
        loss = train_one_epoch(model, train_loader, optimizer, criterion, DEVICE)
        vm = evaluate(model, val_loader, DEVICE)
        _maybe_save_best(model, vm, best_f1, out_root, e, train_loader is not None)
        best_f1 = max(best_f1, vm["f1"])
        print(f"  head ep {e+1}/{epochs_head} loss={loss:.4f} "
              f"val_acc={vm['accuracy']*100:.1f} f1={vm['f1']*100:.1f} ({time.time()-t0:.0f}s)")

    print("[Train] Stage 2: unfreeze features.6/7")
    for name, p in model.backbone.named_parameters():
        p.requires_grad = ("features.7" in name or "features.6" in name)
    optimizer = torch.optim.AdamW([
        {"params": model.fc.parameters(), "lr": head_lr * 0.1},
        {"params": [p for n, p in model.backbone.named_parameters() if p.requires_grad],
         "lr": backbone_lr * 0.5},
    ])
    for e in range(epochs_finetune):
        t0 = time.time()
        loss = train_one_epoch(model, train_loader, optimizer, criterion, DEVICE)
        vm = evaluate(model, val_loader, DEVICE)
        print(f"  ft ep {e+1}/{epochs_finetune} loss={loss:.4f} "
              f"val_acc={vm['accuracy']*100:.1f} f1={vm['f1']*100:.1f} ({time.time()-t0:.0f}s)")
        if vm["f1"] > best_f1:
            best_f1 = vm["f1"]
            _save_checkpoint(model, out_root, e, vm, best=True)
            print(f"    [new best F1={best_f1:.4f}]")

    _save_checkpoint(model, out_root, epochs_finetune, None, best=False)

    # Final test on best_model.pth
    best_pth = out_root / "checkpoints" / "best_model.pth"
    if best_pth.exists():
        ck = torch.load(best_pth, map_location="cpu", weights_only=False)
        model.load_state_dict(ck.get("model_state_dict", ck))
        model.to(DEVICE)
    test_m = evaluate(model, test_loader, DEVICE)
    print(f"[Train] TEST acc={test_m['accuracy']*100:.1f} "
          f"prec={test_m['precision']*100:.1f} rec={test_m['recall']*100:.1f} "
          f"f1={test_m['f1']*100:.1f} tp={test_m['tp']} fp={test_m['fp']} "
          f"fn={test_m['fn']} tn={test_m['tn']}")
    (out_root / "eval_report.json").write_text(
        json.dumps({"test": test_m, "best_validation_f1": max(best_f1, 0)}, indent=2))
    print(f"[Train] done. Deployable checkpoint: {best_pth}")


def _maybe_save_best(model, vm, best_f1, out_root, epoch, _unused=True):
    if vm["f1"] > best_f1:
        _save_checkpoint(model, out_root, epoch, vm, best=True)


def _save_checkpoint(model, out_root, epoch, vm, best):
    state = {"epoch": epoch, "model_state_dict": model.state_dict(),
             "config": {"detector": "deepfake", "positive_label": 0,
                        "class_mapping": {0: "DEEPFAKE", 1: "REAL"}}}
    if vm is not None:
        state["best_validation_f1"] = vm["f1"]
        state["best_validation_accuracy"] = vm["accuracy"]
    name = "best_model.pth" if best else "last_model.pth"
    torch.save(state, out_root / "checkpoints" / name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["preprocess", "split", "train"], required=True)
    ap.add_argument("--data-root", default=DATASET_ROOT_DEFAULT)
    ap.add_argument("--csv", default=None)
    ap.add_argument("--crops-dir", default=str(BACKEND_DIR / "outputs" / "deepfake_crops"))
    ap.add_argument("--out-root", default=str(OUT_ROOT_DEFAULT))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("PREPROC_WORKERS", "1")))
    ap.add_argument("--epochs-head", type=int, default=8)
    ap.add_argument("--epochs-finetune", type=int, default=12)
    ap.add_argument("--head-lr", type=float, default=1e-3)
    ap.add_argument("--backbone-lr", type=float, default=1e-4)
    ap.add_argument("--batch", type=int, default=BATCH)
    ap.add_argument("--frames", type=int, default=14)
    ap.add_argument("--no-class-balance", action="store_true")
    args = ap.parse_args()

    if args.phase == "preprocess":
        run_preprocess(args.data_root, args.csv, args.crops_dir, workers=args.workers)
    elif args.phase == "split":
        run_split(args.crops_dir, args.out_root, n_frames=args.frames)
    elif args.phase == "train":
        run_train(args.crops_dir, args.out_root,
                  epochs_head=args.epochs_head, epochs_finetune=args.epochs_finetune,
                  head_lr=args.head_lr, backbone_lr=args.backbone_lr,
                  batch=args.batch, n_frames=args.frames,
                  class_balance=not args.no_class_balance)


if __name__ == "__main__":
    main()
