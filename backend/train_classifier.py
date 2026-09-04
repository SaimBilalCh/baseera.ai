"""
Train a robust classifier on pre-extracted frozen DINOv2 features.

Prereq: run extract_features.py to produce features/*_features.npz

Usage (Colab):
  !python train_classifier.py

Outputs:
  /content/outputs/ai_detector/features/classifier.pth   (full dict for detector.py)
  prints cross-validated + test metrics
"""
import argparse
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold

FEATURES_DIR = Path("/content/outputs/ai_detector/features")


def load_split(name: str):
    d = np.load(FEATURES_DIR / f"{name}_features.npz")
    return d["features"], d["labels"], d["video_names"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--C", type=float, default=0.5, help="logistic reg inverse regularization strength")
    ap.add_argument("--folds", type=int, default=5)
    args = ap.parse_args()

    X_train, y_train, _ = load_split("train")
    X_val, y_val, _ = load_split("val")
    X_test, y_test, _ = load_split("test")
    n_real = int((y_train == 1).sum())
    n_fake = int((y_train == 0).sum())
    print(f"Train: {X_train.shape[0]} (real={n_real}, fake={n_fake})")
    print(f"Val:   {X_val.shape[0]}")
    print(f"Test:  {X_test.shape[0]}")

    scaler = StandardScaler()
    Xs_train = scaler.fit_transform(X_train)
    Xs_val = scaler.transform(X_val)
    Xs_test = scaler.transform(X_test)

    # Cross-validated estimate on train (balanced)
    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=42)
    cv_scores = []
    for tr, va in skf.split(Xs_train, y_train):
        clf = LogisticRegression(C=args.C, max_iter=3000, class_weight="balanced")
        clf.fit(Xs_train[tr], y_train[tr])
        cv_scores.append(clf.score(Xs_train[va], y_train[va]))
    print(f"CV accuracy (train, {args.folds}-fold): {np.mean(cv_scores)*100:.1f}% +/- {np.std(cv_scores)*100:.1f}%")

    # Final model on full train
    clf = LogisticRegression(C=args.C, max_iter=3000, class_weight="balanced")
    clf.fit(Xs_train, y_train)

    def report(name, X, y):
        proba = clf.predict_proba(X)[:, 1]  # P(class 1 = real)
        pred = clf.predict(X)
        acc = float((pred == y).mean()) * 100
        tp = int(((pred == 0) & (y == 0)).sum())   # fake correct
        tn = int(((pred == 1) & (y == 1)).sum())   # real correct
        fp = int(((pred == 0) & (y == 1)).sum())
        fn = int(((pred == 1) & (y == 0)).sum())
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec = tp / (tp + fn) if (tp + fn) else 0
        spec = tn / (tn + fp) if (tn + fp) else 0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0
        n_real = int((y == 1).sum())
        n_fake = int((y == 0).sum())
        print(f"{name}: acc={acc:.1f} prec={prec*100:.1f} rec(fake)={rec*100:.1f} "
              f"spec(real)={spec*100:.1f} f1={f1*100:.1f} | real={n_real} fake={n_fake} "
              f"[tp={tp},tn={tn},fp={fp},fn={fn}]")

    report("Val", Xs_val, y_val)
    report("Test", Xs_test, y_test)

    # Save deployable artifact
    artifacts = {
        "scaler_mean": scaler.mean_.astype(np.float32),
        "scaler_scale": scaler.scale_.astype(np.float32),
        "coef": clf.coef_[0].astype(np.float32),   # shape [768]
        "intercept": np.float32(clf.intercept_[0]),
        "dtype": "dinov2_cls_linear",
        "embed_dim": 768,
    }
    torch.save(artifacts, FEATURES_DIR / "classifier.pth")
    print(f"Saved {FEATURES_DIR / 'classifier.pth'}")


if __name__ == "__main__":
    main()
