import pandas as pd

from cashea_reco.reco.score import build_recommendations


def _scored():
    return pd.DataFrame({
        "customer_id": [1, 1, 1, 2],
        "product_id": ["b", "a", "c", "z"],
        "p": [0.5, 0.5, 0.9, 0.1],
    })


def test_build_recommendations_ranks_by_p_and_breaks_ties_by_product_id():
    recs = build_recommendations(_scored(), customers=[1, 2], pop=[], k=3)
    one = recs[recs["customer_id"] == 1]
    assert list(one["product_id"]) == ["c", "a", "b"]
    assert list(one["rank"]) == [1, 2, 3]
    assert set(one["source"]) == {"hgb"}


def test_build_recommendations_fills_with_popularity_without_duplicates():
    recs = build_recommendations(_scored(), customers=[2, 3], pop=["z", "p1", "p2"], k=3)
    two = recs[recs["customer_id"] == 2]
    assert list(two["product_id"]) == ["z", "p1", "p2"]
    assert list(two["source"]) == ["hgb", "popularity_fill", "popularity_fill"]
    three = recs[recs["customer_id"] == 3]
    assert list(three["product_id"]) == ["z", "p1", "p2"] and three["p"].isna().all()


def test_build_recommendations_gives_k_unique_products_per_customer():
    recs = build_recommendations(_scored(), customers=[1, 2], pop=["q", "r", "s", "a"], k=4)
    per = recs.groupby("customer_id")["product_id"].agg(["count", "nunique"])
    assert (per["count"] == 4).all() and (per["nunique"] == 4).all()
