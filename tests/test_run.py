from datetime import date

import pandas as pd
import pytest

from cashea_reco.reco.hgb import top_k_from_scores
from cashea_reco.reco.run import training_rows, validate_cutoffs


def test_run_rejects_cutoff_beyond_data():
    with pytest.raises(ValueError, match="2011-12-01"):
        validate_cutoffs([date(2011, 11, 1), date(2011, 12, 1)], last_day=date(2011, 12, 9))


def test_validate_cutoffs_accepts_window_inside_data():
    validate_cutoffs([date(2011, 11, 1)], last_day=date(2011, 12, 9))


def _pit():
    cutoffs = pd.to_datetime(["2011-06-01", "2011-07-01", "2011-08-01", "2011-09-01"])
    return pd.DataFrame({"cutoff_date": cutoffs, "label_end_date": cutoffs + pd.Timedelta(days=30)})


def test_training_rows_end_before_test_cutoff():
    rows = training_rows(_pit(), test_cutoff=date(2011, 9, 1), val_cutoff=date(2011, 8, 1))
    assert (rows["label_end_date"] <= pd.Timestamp("2011-09-01")).all()
    assert list(rows["cutoff_date"].dt.date) == [date(2011, 6, 1), date(2011, 7, 1)]


def test_top_k_from_scores_breaks_ties_by_product_id():
    scored = pd.DataFrame({
        "customer_id": [1, 1, 1, 2],
        "product_id": ["b", "a", "c", "z"],
        "p": [0.5, 0.5, 0.9, 0.1],
    })
    assert top_k_from_scores(scored, k=2) == {1: ["c", "a"], 2: ["z"]}
