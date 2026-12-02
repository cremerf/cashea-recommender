"""Mandatory baselines: recent popularity (non-personalized) and GP-TopFreq (repurchase).

Both use only sales strictly before the cutoff, and break ties by product_id so the lists are
deterministic.
"""

from collections.abc import Iterable
from datetime import date

import pandas as pd


def _before(sales: pd.DataFrame, cutoff: date) -> pd.DataFrame:
    return sales[sales["invoice_ts"] < pd.Timestamp(cutoff)]


def popularity(
    sales: pd.DataFrame, cutoff: date, k: int = 10, window_days: int = 30, identified_only: bool = True
) -> list[str]:
    """Top-k products by distinct buyers in [cutoff - window_days, cutoff). With identified_only
    False, each anonymous line counts as one buyer (the channel-mix experiment)."""
    s = _before(sales, cutoff)
    s = s[s["invoice_ts"] >= pd.Timestamp(cutoff) - pd.Timedelta(days=window_days)]
    if identified_only:
        s = s[s["customer_id"].notna()]
    anon = pd.Series("anon-" + s.index.astype(str), index=s.index)
    buyer = s["customer_id"].astype("string").fillna(anon)
    counts = buyer.groupby(s["product_id"]).nunique().rename("n").reset_index()
    counts = counts.sort_values(["n", "product_id"], ascending=[False, True])
    return counts["product_id"].head(k).tolist()


def gp_topfreq(
    sales: pd.DataFrame, cutoff: date, customers: Iterable[int], pop: list[str], k: int = 10
) -> dict[int, list[str]]:
    """P-TopFreq filled with popularity (Li et al. 2023): the customer's products by purchase
    frequency (distinct invoices), then most recent purchase, then product_id; remaining slots
    are filled from `pop` without duplicates."""
    customers = list(customers)
    s = _before(sales, cutoff)
    s = s[s["customer_id"].isin(customers)]
    freq = (
        s.groupby(["customer_id", "product_id"])
        .agg(n=("invoice_ts", "nunique"), last=("invoice_ts", "max"))
        .reset_index()
        .sort_values(["customer_id", "n", "last", "product_id"], ascending=[True, False, False, True])
    )
    own = freq.groupby("customer_id")["product_id"].apply(list).to_dict()
    out = {}
    for c in customers:
        items = own.get(c, [])[:k]
        seen = set(items)
        for p in pop:
            if len(items) >= k:
                break
            if p not in seen:
                items.append(p)
                seen.add(p)
        out[c] = items
    return out
