from __future__ import annotations

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from backend.ml.schema import DatasetRecord

SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
SPLIT_SEED = 42


def _stratification_labels(record: DatasetRecord) -> tuple[str, ...]:
    labels = tuple(
        f"{field}:{value}"
        for field in ("label_deception", "label_ai", "label_tampered")
        if (value := getattr(record, field)) is not None
    )
    return labels or ("unlabeled",)


def create_group_splits(
    records: Iterable[DatasetRecord],
    output_path: str | Path,
    *,
    seed: int = SPLIT_SEED,
    ratios: dict[str, float] | None = None,
) -> list[dict[str, str]]:
    """Create deterministic approximate label-stratified splits without group leakage."""
    items = list(records)
    if not items:
        raise ValueError("Cannot split an empty dataset")
    split_ratios = ratios or SPLIT_RATIOS
    if set(split_ratios) != {"train", "validation", "test"}:
        raise ValueError("Ratios must define train, validation, and test")
    if any(value <= 0 for value in split_ratios.values()) or abs(sum(split_ratios.values()) - 1) > 1e-8:
        raise ValueError("Split ratios must be positive and sum to 1")
    if len({record.record_id for record in items}) != len(items):
        raise ValueError("record_id values must be unique")

    grouped: dict[str, list[DatasetRecord]] = defaultdict(list)
    for record in items:
        grouped[record.group_id].append(record)
    class_totals: Counter[str] = Counter(
        label for record in items for label in _stratification_labels(record)
    )
    total_records = len(items)
    target_counts = {
        split: {label: count * ratio for label, count in class_totals.items()}
        for split, ratio in split_ratios.items()
    }
    target_sizes = {split: total_records * ratio for split, ratio in split_ratios.items()}

    rng = random.Random(seed)
    groups = list(grouped.items())
    rng.shuffle(groups)
    groups.sort(key=lambda pair: len(pair[1]), reverse=True)

    assigned: dict[str, list[DatasetRecord]] = {split: [] for split in split_ratios}
    counts: dict[str, Counter[str]] = {split: Counter() for split in split_ratios}

    def objective(split_name: str, group_records: list[DatasetRecord]) -> float:
        proposed_counts = counts[split_name].copy()
        proposed_counts.update(
            label for record in group_records for label in _stratification_labels(record)
        )
        proposed_size = len(assigned[split_name]) + len(group_records)
        class_error = sum(
            ((proposed_counts[label] - target_counts[split_name][label]) / max(1, target_counts[split_name][label])) ** 2
            for label in class_totals
        )
        size_error = ((proposed_size - target_sizes[split_name]) / max(1, target_sizes[split_name])) ** 2
        return class_error + 0.6 * size_error

    for _group_id, group_records in groups:
        chosen = min(split_ratios, key=lambda split_name: (objective(split_name, group_records), list(split_ratios).index(split_name)))
        assigned[chosen].extend(group_records)
        counts[chosen].update(
            label for record in group_records for label in _stratification_labels(record)
        )

    rows: list[dict[str, str]] = []
    for split_name in ("train", "validation", "test"):
        for record in assigned[split_name]:
            rows.append({"record_id": record.record_id, "group_id": record.group_id, "split": split_name})
    rows.sort(key=lambda row: row["record_id"])

    group_splits: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        group_splits[row["group_id"]].add(row["split"])
    if any(len(split_names) > 1 for split_names in group_splits.values()):
        raise RuntimeError("Internal split error: group leakage detected")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["record_id", "group_id", "split"])
        writer.writeheader()
        writer.writerows(rows)
    return rows
