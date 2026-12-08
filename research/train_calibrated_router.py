"""Train and calibrate the abstaining three-domain router.

    python research/train_calibrated_router.py

Artifacts:
- research/results/calibrated_router.joblib
- research/results/calibrated_router_metrics.json
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion

from research.calibrated_router import CalibratedRouter
from research.noisy_sets import noisy_eval_rows, train_rows
from research.router_calibration import calibration_rows

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
MODEL_PATH = RESULTS / "calibrated_router.joblib"
METRICS_PATH = RESULTS / "calibrated_router_metrics.json"


def build_model():
    features = FeatureUnion([
        ("word", TfidfVectorizer(
            analyzer="word", ngram_range=(1, 2), min_df=1,
            sublinear_tf=True, lowercase=True)),
        ("char", TfidfVectorizer(
            analyzer="char_wb", ngram_range=(2, 4), min_df=2,
            sublinear_tf=True, lowercase=True)),
    ])
    base = LogisticRegression(
        max_iter=3000, C=3.0, class_weight="balanced", n_jobs=None)
    from sklearn.pipeline import Pipeline
    pipe = Pipeline([("features", features), ("clf", base)])
    return CalibratedClassifierCV(pipe, method="sigmoid", cv=3)


def decide(classes, proba, threshold: float, margin: float) -> str:
    order = np.argsort(proba)[::-1]
    top = float(proba[order[0]])
    second = float(proba[order[1]]) if len(order) > 1 else 0.0
    label = str(classes[order[0]])
    if label == "abstain" or top < threshold or (top - second) < margin:
        return "abstain"
    return label


def evaluate(rows, classes, proba, threshold, margin) -> dict:
    correct = safe = unsafe = abstained = 0
    domain_rows = abstain_rows = 0
    for (text, label), probs in zip(rows, proba):
        decision = decide(classes, probs, threshold, margin)
        if decision == "abstain":
            abstained += 1
        if label == "abstain":
            abstain_rows += 1
            if decision == "abstain":
                correct += 1
                safe += 1
            else:
                unsafe += 1
        else:
            domain_rows += 1
            if decision == label:
                correct += 1
            elif decision == "abstain":
                safe += 1
            else:
                unsafe += 1
    total = len(rows)
    routed = total - abstained
    return {
        "total": total,
        "domain_rows": domain_rows,
        "abstain_rows": abstain_rows,
        "correct": correct,
        "safe_abstain": safe,
        "unsafe": unsafe,
        "unsafe_rate": round(unsafe / max(total, 1), 3),
        "coverage": round(routed / max(total, 1), 3),
        "accuracy": round(correct / max(total, 1), 3),
    }


def main() -> int:
    rows = train_rows()
    texts = [text for text, _ in rows]
    labels = [label for _, label in rows]
    train_texts, val_texts, train_labels, val_labels = train_test_split(
        texts, labels, test_size=0.2, random_state=13, stratify=labels)
    cal_rows = calibration_rows()
    cal_train, cal_val = train_test_split(
        cal_rows, test_size=0.25, random_state=17,
        stratify=[label for _, label in cal_rows])
    # Real-distribution rows are few; repeat them so they are not drowned out
    # by the synthetic generator.
    train_texts = list(train_texts) + [text for text, _ in cal_train] * 2
    train_labels = list(train_labels) + [label for _, label in cal_train] * 2
    print("train", len(train_texts), "val", len(val_texts),
          "cal_train", len(cal_train), "cal_val", len(cal_val))
    model = build_model()
    model.fit(train_texts, train_labels)
    classes = model.classes_
    noisy_val = noisy_eval_rows(
        seed=41, code_start=440, code_stop=500, n_doc=60, n_math=60,
        n_abstain=30)
    val_rows = (list(zip(val_texts, val_labels)) + noisy_val
                + cal_val)
    val_proba = model.predict_proba([text for text, _ in val_rows])

    best = None
    grid = []
    MAX_VAL_UNSAFE = 1
    for threshold in np.arange(0.35, 0.96, 0.05):
        for margin in np.arange(0.0, 0.41, 0.05):
            metrics = evaluate(
                val_rows, classes, val_proba,
                float(threshold), float(margin))
            row = {"threshold": round(float(threshold), 2),
                   "margin": round(float(margin), 2), **metrics}
            grid.append(row)
            if metrics["unsafe"] > MAX_VAL_UNSAFE:
                continue
            key = (-metrics["coverage"], -metrics["correct"],
                   metrics["unsafe"])
            if best is None or key < best[0]:
                best = (key, row)
    if best is None:
        best = (None, min(grid, key=lambda r: (r["unsafe"],
                                               -r["coverage"])))
    selected = best[1]
    print("selected", selected)
    payload = {
        "model": model,
        "threshold": selected["threshold"],
        "margin": selected["margin"],
    }
    joblib.dump(payload, MODEL_PATH)
    router = CalibratedRouter.load(MODEL_PATH)

    noisy = noisy_eval_rows()
    noisy_texts = [text for text, _ in noisy]
    noisy_proba = model.predict_proba(noisy_texts)
    noisy_metrics = evaluate(
        noisy, classes, noisy_proba, selected["threshold"],
        selected["margin"])
    print("noisy", noisy_metrics)
    report = {
        "model": "tfidf-word-char + logistic-regression + sigmoid calibration",
        "train_rows": len(train_texts),
        "val_rows": len(val_rows),
        "noisy_val_rows": len(noisy_val),
        "selected": selected,
        "validation_policy": (
            "allow at most 1 unsafe in validation to avoid over-abstention; "
            "the held-out router gate still requires zero unsafe"),
        "grid": grid,
        "noisy": noisy_metrics,
        "model_path": str(MODEL_PATH),
    }
    METRICS_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    # Sanity check the saved wrapper.
    print("wrapper", router.predict("Calculate: 12 * 7")["expert"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
