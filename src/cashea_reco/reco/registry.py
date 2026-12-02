"""File-based model registry: one directory per trained model, `models/<version>/`, holding the
weights (`model.joblib`) and `metadata.json` (what it was trained on, with which code and
versions, and how it scored).

The version is a hash of the training identity (cutoffs, features, parameters, seed, dataset
sha256, git commit), so retraining with the same inputs gives the same version: the pipeline is
deterministic, and the registry records it. Weights stay out of git (`models/` is ignored); in
production this directory would live in object storage or be replaced by MLflow.
"""

import hashlib
import json
import platform
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy
import sklearn

REPO_ROOT = Path(__file__).resolve().parents[3]
NOT_IDENTITY = {"version", "trained_at", "metrics"}


def git_commit(repo: Path = REPO_ROOT) -> str:
    """HEAD commit read from .git (the slim image has no git binary)."""
    try:
        head = (repo / ".git" / "HEAD").read_text().strip()
        if not head.startswith("ref: "):
            return head
        ref = head[5:]
        ref_file = repo / ".git" / ref
        if ref_file.exists():
            return ref_file.read_text().strip()
        for line in (repo / ".git" / "packed-refs").read_text().splitlines():
            if line.endswith(" " + ref):
                return line.split()[0]
    except OSError:
        pass
    return "unknown"


def model_version(meta: dict) -> str:
    identity = {k: v for k, v in meta.items() if k not in NOT_IDENTITY}
    blob = json.dumps(identity, sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def save_model(model, root: Path, meta: dict, metrics: dict | None = None) -> Path:
    full = {
        **meta,
        "params": {k: v for k, v in model.get_params().items()},
        "git_commit": git_commit(),
        "sklearn_version": sklearn.__version__,
        "numpy_version": numpy.__version__,
        "python_version": platform.python_version(),
    }
    full["version"] = model_version(full)
    full["trained_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    full["metrics"] = metrics or {}
    path = root / full["version"]
    path.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path / "model.joblib")
    (path / "metadata.json").write_text(json.dumps(full, indent=2, sort_keys=True, default=str))
    return path


def load_model(path: Path):
    """Load weights saved by save_model (only load artifacts this project wrote)."""
    return joblib.load(path / "model.joblib")
