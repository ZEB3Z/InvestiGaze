from __future__ import annotations

from typing import Any, Iterable


def expected_calibration_error(y_true: Iterable[int], probabilities: Iterable[float], bins: int = 10) -> float:
    if bins < 1:
        raise ValueError("bins must be at least 1")
    truths = list(y_true)
    probs = list(probabilities)
    if len(truths) != len(probs) or not truths:
        raise ValueError("y_true and probabilities must have equal, non-zero length")
    if any(not 0 <= p <= 1 for p in probs):
        raise ValueError("probabilities must be between 0 and 1")
    total = len(truths)
    error = 0.0
    for index in range(bins):
        lower = index / bins
        upper = (index + 1) / bins
        members = [
            i for i, probability in enumerate(probs)
            if lower <= probability < upper or (index == bins - 1 and probability == 1)
        ]
        if not members:
            continue
        confidence = sum(probs[i] for i in members) / len(members)
        accuracy = sum(truths[i] for i in members) / len(members)
        error += len(members) / total * abs(accuracy - confidence)
    return float(error)


def calculate_metrics(
    y_true: Iterable[int],
    y_pred: Iterable[int],
    probabilities: Iterable[float],
    *,
    ece_bins: int = 10,
) -> dict[str, Any]:
    """Calculate common binary classification metrics; undefined AUC values are null."""
    from sklearn.metrics import (
        average_precision_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
        brier_score_loss,
    )

    truth = list(y_true)
    predicted = list(y_pred)
    probability = list(probabilities)
    if not truth or len(truth) != len(predicted) or len(truth) != len(probability):
        raise ValueError("Metric inputs must have equal, non-zero length")
    labels = sorted(set(truth) | set(predicted))
    if any(label not in (0, 1) for label in labels):
        raise ValueError("Only binary labels 0 and 1 are supported")
    if any(not 0 <= value <= 1 for value in probability):
        raise ValueError("probabilities must be between 0 and 1")
    has_both_classes = len(set(truth)) == 2
    return {
        "macro_f1": float(f1_score(truth, predicted, average="macro", zero_division=0)),
        "precision": float(precision_score(truth, predicted, zero_division=0)),
        "recall": float(recall_score(truth, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(truth, probability)) if has_both_classes else None,
        "pr_auc": float(average_precision_score(truth, probability)) if has_both_classes else None,
        "brier_score": float(brier_score_loss(truth, probability)),
        "ece": expected_calibration_error(truth, probability, bins=ece_bins),
        "confusion_matrix": confusion_matrix(truth, predicted, labels=[0, 1]).tolist(),
    }
