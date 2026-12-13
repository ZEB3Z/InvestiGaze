from __future__ import annotations

import csv
import os
from pathlib import Path

from backend.ml.schema import DatasetRecord

DEFAULT_TEST_DIR = Path(__file__).resolve().parents[2] / "data" / "ph_test"


def load_philippine_test_set(directory: str | Path = DEFAULT_TEST_DIR) -> list[DatasetRecord]:
    if os.getenv("INVESTIGAZE_UNLOCK_TEST") != "1":
        raise PermissionError("Philippine test data is locked; set INVESTIGAZE_UNLOCK_TEST=1 to unlock.")
    path = Path(directory) / "records.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as stream:
        return [DatasetRecord.model_validate(row) for row in csv.DictReader(stream)]
