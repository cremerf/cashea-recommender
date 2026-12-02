"""HistGradientBoosting on the point-in-time training set: p = P(buy within 30 days | features).

log_loss gives a probability (the objective function multiplies p by a margin), no class
reweighting (it would distort p), and early stopping on the temporal validation cutoff instead
of sklearn's default random split.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from cashea_reco.reco.data import feature_columns


def _xy(rows: pd.DataFrame, cols: list[str]) -> tuple[np.ndarray, np.ndarray | None]:
    x = rows[cols].astype("float32").to_numpy()
    y = rows["label"].to_numpy() if "label" in rows else None
    return x, y


def train_hgb(train: pd.DataFrame, val: pd.DataFrame, seed: int = 42) -> HistGradientBoostingClassifier:
    cols = feature_columns(train)
    x, y = _xy(train, cols)
    xv, yv = _xy(val, cols)
    model = HistGradientBoostingClassifier(
        loss="log_loss",
        learning_rate=0.1,
        max_iter=500,
        early_stopping=True,
        n_iter_no_change=20,
        random_state=seed,
    )
    model.fit(x, y, X_val=xv, y_val=yv)
    model.feature_names_ = cols
    return model


def score_hgb(model: HistGradientBoostingClassifier, rows: pd.DataFrame) -> pd.DataFrame:
    x, _ = _xy(rows, model.feature_names_)
    return rows.assign(p=model.predict_proba(x)[:, 1])


def top_k_from_scores(scored: pd.DataFrame, k: int = 10) -> dict[int, list[str]]:
    scored = scored[["customer_id", "product_id", "p"]].astype({"product_id": str})
    ranked = scored.sort_values(["customer_id", "p", "product_id"], ascending=[True, False, True])
    top = ranked.groupby("customer_id").head(k)
    return {int(c): list(g["product_id"]) for c, g in top.groupby("customer_id", sort=True)}
