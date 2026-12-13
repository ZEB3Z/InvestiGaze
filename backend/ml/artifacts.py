from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def save_model_artifact(
    *,
    module: str,
    version: str,
    model: Any,
    dataset: str,
    split_file: str | Path,
    seed: int,
    metrics: dict[str, Any],
    library_versions: dict[str, str] | None = None,
    root: str | Path = "artifacts",
) -> Path:
    """Persist a joblib model and audit metadata under artifacts/<module>/<version>."""
    import joblib

    if not module or "/" in module or "\\" in module or module in {".", ".."}:
        raise ValueError("module must be a simple path segment")
    if not version or "/" in version or "\\" in version or version in {".", ".."}:
        raise ValueError("version must be a simple path segment")
    split_path = Path(split_file)
    split_hash = hashlib.sha256(split_path.read_bytes()).hexdigest()
    target = Path(root) / module / version
    target.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, target / "model.joblib")
    metadata = {
        "module": module,
        "version": version,
        "dataset": dataset,
        "split_file_sha256": split_hash,
        "seed": seed,
        "metrics": metrics,
        "git_commit": _git_commit(),
        "library_versions": library_versions or {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (target / "metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True), encoding="utf-8"
    )
    return target
