import json

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from cashea_reco.reco.registry import load_model, model_version, save_model


def _model():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(200, 3)), rng.integers(0, 2, 200)
    return HistGradientBoostingClassifier(max_iter=5, random_state=42).fit(x, y)


def _meta(**over):
    meta = {"train_cutoffs": ["2011-06-01", "2011-07-01"], "val_cutoff": "2011-08-01",
            "features": ["a", "b", "c"], "seed": 42, "dataset_sha256": "abc"}
    meta.update(over)
    return meta


def test_model_version_is_deterministic_and_content_based():
    assert model_version(_meta()) == model_version(_meta())
    assert model_version(_meta()) != model_version(_meta(train_cutoffs=["2011-06-01"]))


def test_save_model_writes_weights_and_complete_metadata(tmp_path):
    path = save_model(_model(), tmp_path, _meta(), metrics={"val_log_loss": 0.5})
    meta = json.loads((path / "metadata.json").read_text())
    assert (path / "model.joblib").exists()
    for key in ("version", "trained_at", "git_commit", "sklearn_version", "params",
                "train_cutoffs", "features", "dataset_sha256", "metrics"):
        assert key in meta, key
    assert path.name == meta["version"]


def test_load_model_roundtrip(tmp_path):
    model = _model()
    path = save_model(model, tmp_path, _meta())
    x = np.zeros((2, 3))
    assert (load_model(path).predict_proba(x) == model.predict_proba(x)).all()
