import math

import numpy as np
import pandas as pd
import pytest

from cashea_reco.reco.evaluate import (
    coverage,
    gini,
    hit_rate_at_k,
    mde_customers,
    ndcg_at_k,
    paired_bootstrap,
    precision_at_k,
    recall_at_k,
    repeat_explore_split,
)


def test_precision_at_k_toy():
    p = precision_at_k({1: ["a", "b"]}, {1: {"b"}}, k=2)
    assert p.loc[1] == 0.5


def test_precision_counts_missing_recs_as_zero_and_ignores_customers_without_truth():
    p = precision_at_k({1: ["a"], 9: ["z"]}, {1: {"a"}, 2: {"b"}}, k=10)
    assert p.to_dict() == {1: 0.1, 2: 0.0}


def test_recall_ndcg_hit_toy():
    recs, truth = {1: ["a", "b", "c"]}, {1: {"b", "x"}}
    assert recall_at_k(recs, truth, k=3).loc[1] == 0.5
    assert hit_rate_at_k(recs, truth, k=3).loc[1] == 1.0
    ideal = 1 + 1 / math.log2(3)
    assert ndcg_at_k(recs, truth, k=3).loc[1] == pytest.approx((1 / math.log2(3)) / ideal)


def test_paired_bootstrap_identical_series_ci_contains_zero():
    a = pd.Series(np.linspace(0, 1, 200))
    out = paired_bootstrap(a, a.copy(), n=500, seed=42)
    assert out["diff"] == 0 and out["ci_low"] <= 0 <= out["ci_high"]


def test_paired_bootstrap_detects_constant_shift():
    a = pd.Series(np.linspace(0, 1, 200))
    out = paired_bootstrap(a + 0.1, a, n=500, seed=42)
    assert out["ci_low"] == pytest.approx(0.1) and out["ci_high"] == pytest.approx(0.1)


def test_mde_matches_formula():
    diff = pd.Series([0.0, math.sqrt(2)])  # sample std = 1
    assert mde_customers(diff, baseline_mean=1.0, rel=0.05, alpha=0.05, power=0.8) == 3140


def test_repeat_explore_split():
    recs, truth = {1: ["a", "b", "c"]}, {1: {"a", "c"}}
    out = repeat_explore_split(recs, truth, history={1: {"a"}}, k=3)
    assert out == {"hits_repeat": 1, "hits_explore": 1, "share_repeat": 0.5}


def test_coverage_and_gini():
    assert coverage({1: ["a", "b"], 2: ["a"]}, catalog_size=4) == 0.5
    assert gini({1: ["a"], 2: ["b"]}) == pytest.approx(0.0)
    assert gini({1: ["a"], 2: ["a"], 3: ["a"], 4: ["b"]}) > 0
