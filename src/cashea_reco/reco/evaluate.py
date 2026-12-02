"""Top-K metrics per customer, paired bootstrap, minimum detectable effect, repeat/explore split.

Every metric returns one value per customer in `truth` (the evaluated population): a customer
without recommendations scores 0, and customers without truth are not evaluated.
"""

import math
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import norm

Recs = dict[int, list[str]]
Truth = dict[int, set[str]]


def _per_customer(recs: Recs, truth: Truth, k: int, fn) -> pd.Series:
    return pd.Series({c: fn(recs.get(c, [])[:k], items) for c, items in truth.items()}, dtype=float)


def precision_at_k(recs: Recs, truth: Truth, k: int = 10) -> pd.Series:
    return _per_customer(recs, truth, k, lambda r, t: sum(i in t for i in r) / k)


def recall_at_k(recs: Recs, truth: Truth, k: int = 10) -> pd.Series:
    return _per_customer(recs, truth, k, lambda r, t: sum(i in t for i in r) / len(t))


def hit_rate_at_k(recs: Recs, truth: Truth, k: int = 10) -> pd.Series:
    return _per_customer(recs, truth, k, lambda r, t: float(any(i in t for i in r)))


def ndcg_at_k(recs: Recs, truth: Truth, k: int = 10) -> pd.Series:
    def ndcg(r, t):
        dcg = sum(1 / math.log2(pos + 2) for pos, i in enumerate(r) if i in t)
        idcg = sum(1 / math.log2(pos + 2) for pos in range(min(k, len(t))))
        return dcg / idcg

    return _per_customer(recs, truth, k, ndcg)


def coverage(recs: Recs, catalog_size: int) -> float:
    """Share of the catalog that appears in at least one list."""
    return len({i for items in recs.values() for i in items}) / catalog_size


def gini(recs: Recs, catalog_size: int | None = None) -> float:
    """Concentration of exposure across items (0 = every item shown equally often). With
    `catalog_size`, items never recommended count as zero exposure."""
    counts = np.array(sorted(Counter(i for items in recs.values() for i in items).values()), float)
    if catalog_size is not None and catalog_size > len(counts):
        counts = np.concatenate([np.zeros(catalog_size - len(counts)), counts])
    n = len(counts)
    if n == 0 or counts.sum() == 0:
        return 0.0
    ranks = np.arange(1, n + 1)
    return float((2 * (ranks * counts).sum()) / (n * counts.sum()) - (n + 1) / n)


def paired_bootstrap(a: pd.Series, b: pd.Series, n: int = 2000, seed: int = 42) -> dict[str, float]:
    """Resample customers (pairs) with replacement; 95% percentile interval of mean(a) - mean(b)."""
    a, b = a.align(b, join="inner")
    av, bv = a.to_numpy(), b.to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(av), size=(n, len(av)))
    diffs = av[idx].mean(axis=1) - bv[idx].mean(axis=1)
    means_a = av[idx].mean(axis=1)
    return {
        "mean_a": float(av.mean()),
        "mean_b": float(bv.mean()),
        "a_ci_low": float(np.percentile(means_a, 2.5)),
        "a_ci_high": float(np.percentile(means_a, 97.5)),
        "diff": float(av.mean() - bv.mean()),
        "ci_low": float(np.percentile(diffs, 2.5)),
        "ci_high": float(np.percentile(diffs, 97.5)),
    }


def mde_customers(
    diff: pd.Series, baseline_mean: float, rel: float = 0.05, alpha: float = 0.05, power: float = 0.8
) -> int:
    """Customers needed to detect a relative improvement `rel` over `baseline_mean` with a paired
    test: n = ((z_{1-alpha/2} + z_{power}) * sd(diff) / (rel * baseline_mean))^2."""
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return math.ceil((z * diff.std(ddof=1) / (rel * baseline_mean)) ** 2)


def repeat_explore_split(recs: Recs, truth: Truth, history: dict[int, set[str]], k: int = 10) -> dict:
    """Hits on items the customer had already bought (repeat) vs new to them (explore)."""
    rep = exp = 0
    for c, items in truth.items():
        for i in recs.get(c, [])[:k]:
            if i in items:
                if i in history.get(c, set()):
                    rep += 1
                else:
                    exp += 1
    total = rep + exp
    return {"hits_repeat": rep, "hits_explore": exp, "share_repeat": rep / total if total else 0.0}
