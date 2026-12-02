from datetime import date

import pandas as pd

from cashea_reco.reco.knn import fit_item_knn, recommend_knn

CUT = date(2011, 3, 1)


def _sales():
    rows = [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (3, "a"), (3, "c"), (4, "c"), (4, "d")]
    return pd.DataFrame(
        [(c, p, pd.Timestamp("2011-01-10"), 1) for c, p in rows],
        columns=["customer_id", "product_id", "invoice_ts", "quantity"],
    ).astype({"customer_id": "Int64"})


def test_knn_does_not_filter_history():
    model = fit_item_knn(_sales(), CUT, k_neighbors=10)
    recs = recommend_knn(model, customers=[1], pop=[], k=4)
    assert "a" in recs[1], "repurchase must stay possible (filter_already_liked_items=False)"


def test_knn_recommends_co_purchased_item_and_fills_with_popularity():
    model = fit_item_knn(_sales(), CUT, k_neighbors=10)
    recs = recommend_knn(model, customers=[3, 99], pop=["p1", "p2", "a"], k=4)
    assert "b" in recs[3] or "d" in recs[3]  # reachable only through co-purchase
    assert len(recs[3]) == len(set(recs[3]))
    assert recs[99] == ["p1", "p2", "a"], "unknown customers get popularity"


def test_knn_deterministic():
    a = recommend_knn(fit_item_knn(_sales(), CUT), customers=[1, 2, 3, 4], pop=["x"], k=3)
    b = recommend_knn(fit_item_knn(_sales(), CUT), customers=[1, 2, 3, 4], pop=["x"], k=3)
    assert a == b


def test_knn_uses_only_sales_before_cutoff():
    late = pd.DataFrame([(1, "zz", pd.Timestamp("2011-03-01"), 1)],
                        columns=["customer_id", "product_id", "invoice_ts", "quantity"])
    sales = pd.concat([_sales(), late.astype({"customer_id": "Int64"})], ignore_index=True)
    recs = recommend_knn(fit_item_knn(sales, CUT), customers=[1, 2, 3, 4], pop=[], k=4)
    assert all("zz" not in r for r in recs.values())
