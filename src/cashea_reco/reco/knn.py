"""Item-kNN collaborative filtering, off the shelf: implicit's CosineRecommender.

Binary customer x product matrix from identified sales strictly before the cutoff. Repurchase is
allowed (filter_already_liked_items=False): in this data a third to a half of each month's
(customer, product) pairs were bought before.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
import scipy.sparse as sp
from implicit.nearest_neighbours import CosineRecommender


@dataclass
class ItemKNN:
    model: CosineRecommender
    user_index: dict[int, int]
    items: np.ndarray
    user_items: sp.csr_matrix


def fit_item_knn(sales: pd.DataFrame, cutoff: date, k_neighbors: int = 50) -> ItemKNN:
    s = sales[(sales["invoice_ts"] < pd.Timestamp(cutoff)) & sales["customer_id"].notna()]
    pairs = s[["customer_id", "product_id"]].drop_duplicates()
    users = np.sort(pairs["customer_id"].astype(int).unique())
    items = np.sort(pairs["product_id"].unique())
    u = np.searchsorted(users, pairs["customer_id"].astype(int).to_numpy())
    i = np.searchsorted(items, pairs["product_id"].to_numpy())
    matrix = sp.csr_matrix((np.ones(len(pairs), dtype=np.float32), (u, i)),
                           shape=(len(users), len(items)))
    model = CosineRecommender(K=k_neighbors, num_threads=1)
    model.fit(matrix, show_progress=False)
    return ItemKNN(model, {int(c): n for n, c in enumerate(users)}, items, matrix)


def recommend_knn(
    knn: ItemKNN, customers: Iterable[int], pop: list[str], k: int = 10
) -> dict[int, list[str]]:
    """Top-k by item-item similarity to the customer's history, filled with `pop`."""
    out = {}
    for c in customers:
        items: list[str] = []
        row = knn.user_index.get(int(c))
        if row is not None:
            ids, scores = knn.model.recommend(
                row, knn.user_items[row : row + 1], N=k, filter_already_liked_items=False
            )
            items = [str(knn.items[j]) for j, s in zip(ids, scores) if s > 0]
        seen = set(items)
        for p in pop:
            if len(items) >= k:
                break
            if p not in seen:
                items.append(p)
                seen.add(p)
        out[int(c)] = items[:k]
    return out
