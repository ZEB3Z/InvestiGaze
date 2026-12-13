from __future__ import annotations

import csv
from pathlib import Path

import pytest

from backend.ml.schema import DatasetRecord
from backend.ml.splits import create_group_splits
from backend.ml.metrics import calculate_metrics, expected_calibration_error
from backend.ml.ph_test import load_philippine_test_set


def sample_records():
    records = []
    for group in range(30):
        for item in range(2):
            records.append(DatasetRecord(
                record_id=f'r-{group:02d}-{item}', dataset='fixture', group_id=f'g-{group:02d}',
                text='sample', image_path=None, label_deception=group % 2,
                label_ai=(group + item) % 2, label_tampered=None,
                generator=None, split=None,
            ))
    return records


def test_splits_are_deterministic_and_group_aware(tmp_path: Path):
    first = create_group_splits(sample_records(), tmp_path / 'first.csv')
    second = create_group_splits(sample_records(), tmp_path / 'second.csv')
    assert first == second
    grouped = {}
    for row in first:
        grouped.setdefault(row['group_id'], set()).add(row['split'])
    assert all(len(split_set) == 1 for split_set in grouped.values())
    assert {row['split'] for row in first} == {'train', 'validation', 'test'}
    with (tmp_path / 'first.csv').open(newline='', encoding='utf-8') as stream:
        assert len(list(csv.DictReader(stream))) == len(sample_records())


def test_metrics_expose_required_measures_and_custom_ece_bins():
    metrics = calculate_metrics([0, 1, 0, 1], [0, 1, 1, 1], [0.1, 0.9, 0.7, 0.8], ece_bins=4)
    assert {'macro_f1', 'precision', 'recall', 'roc_auc', 'pr_auc', 'brier_score', 'ece', 'confusion_matrix'} <= set(metrics)
    assert len(metrics['confusion_matrix']) == 2
    assert isinstance(expected_calibration_error([0, 1], [0.2, 0.8], bins=2), float)


def test_philippine_test_loader_is_locked_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv('INVESTIGAZE_UNLOCK_TEST', raising=False)
    with pytest.raises(PermissionError):
        load_philippine_test_set(tmp_path)
