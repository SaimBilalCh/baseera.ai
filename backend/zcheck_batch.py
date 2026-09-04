"""
Ground-truth diagnostic: run the REAL training dataset + model forward,
print logits/labels/loss/argmax-accuracy for a few batches to expose
any label/prediction inversion or loss/accuracy inconsistency.

Usage: !python zcheck_batch.py --device cuda
"""
import argparse, torch, torch.nn.functional as F
from pathlib import Path
from torch.utils.data import DataLoader
from transformers import AutoModel, AutoImageProcessor

from train_dinov2 import AIFrameDataset, DINOv2Classifier, collate_variable_frames

PROCESSED = Path("/content/outputs/ai_detector/processed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    device = torch.device(args.device)

    processor = AutoImageProcessor.from_pretrained("facebook/dinov2-base")
    backbone = AutoModel.from_pretrained("facebook/dinov2-base").to(device)
    model = DINOv2Classifier(backbone, embed_dim=768, num_classes=2).to(device).eval()

    ds = AIFrameDataset(PROCESSED / "train_metadata.csv", processor, augment=False)
    loader = DataLoader(ds, batch_size=4, shuffle=True, num_workers=0, collate_fn=collate_variable_frames)

    print(f"Dataset videos: {len(ds)}", flush=True)
    if len(ds) < 8:
        print("NOT ENOUGH VIDEOS - dataset empty!, aborting", flush=True)
        return

    for bi, batch in enumerate(loader):
        if bi >= 4:
            break
        pv = batch["pixel_values"].to(device)
        labels = batch["labels"].to(device)
        fc = batch["frame_counts"].to(device)
        with torch.no_grad():
            logits = model(pv, fc)
        loss = F.cross_entropy(logits, labels)
        probs = F.softmax(logits, dim=-1)
        argmax = logits.argmax(dim=-1)
        argmax_acc = (argmax == labels).float().mean()
        # probs[:,0]>0.5 metric (same as training code)
        m0 = (probs[:, 0] > 0.5).long()
        m0_acc = (m0 == labels).float().mean()
        label0 = (labels == 0).sum().item()
        label1 = (labels == 1).sum().item()
        print(f"batch{bi}: labels=[{labels.tolist()}] (0:{label0},1:{label1}) "
              f"argmax={argmax.tolist()} argmax_acc={argmax_acc.item():.2f} "
              f"softmax0=[{probs[:,0].round(decimals=3).tolist()}] m0acc={m0_acc.item():.2f} "
              f"loss={loss.item():.3f}", flush=True)


if __name__ == "__main__":
    main()
