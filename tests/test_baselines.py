from datetime import date

import pandas as pd

from cashea_reco.reco.baselines import gp_topfreq, popularity

CUT = date(2011, 3, 1)


def _sales(rows):
    return pd.DataFrame(rows, columns=["customer_id", "product_id", "invoice_ts", "quantity"]).assign(
        invoice_ts=lambda d: pd.to_datetime(d["invoice_ts"], format="ISO8601")
    )


def test_popularity_counts_distinct_identified_buyers_and_breaks_ties_by_product_id():
    sales = _sales([
        (1, "B", "2011-02-20", 1), (2, "B", "2011-02-21", 1),
        (1, "A", "2011-02-20", 1), (2, "A", "2011-02-22", 1),
        (3, "C", "2011-02-25", 1), (3, "C", "2011-02-26", 5),
        (None, "C", "2011-02-26", 9), (None, "D", "2011-02-26", 9),
    ])
    assert popularity(sales, CUT, k=3) == ["A", "B", "C"]
    assert popularity(sales, CUT, k=4, identified_only=False)[:2] == ["A", "B"]


def test_popularity_excludes_future():
    sales = _sales([(1, "A", "2011-02-27", 1), (2, "Z", "2011-03-01 00:00", 1),
                    (3, "Z", "2011-03-05", 1)])
    assert popularity(sales, CUT, k=2) == ["A"]


def test_gp_topfreq_fills_with_popularity():
    sales = _sales([(1, p, "2011-01-10", 1) for p in ["X", "Y", "Z"]])
    pop = ["P1", "X", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"]
    recs = gp_topfreq(sales, CUT, customers=[1], pop=pop, k=10)[1]
    assert len(recs) == 10 and len(set(recs)) == 10
    assert recs[:3] == ["X", "Y", "Z"]
    assert recs[3:] == ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]


def test_rankings_break_ties_by_product_id():
    sales = _sales([
        (1, "B", "2011-01-10", 1), (1, "A", "2011-01-10", 1),  # same frequency, same recency
        (1, "C", "2011-01-05", 1), (1, "C", "2011-01-06", 1),  # higher frequency
        (1, "D", "2011-01-20", 1),  # same frequency as A/B, more recent
    ])
    recs = gp_topfreq(sales, CUT, customers=[1], pop=[], k=4)[1]
    assert recs == ["C", "D", "A", "B"]


def test_gp_topfreq_ignores_purchases_at_or_after_cutoff():
    sales = _sales([(1, "A", "2011-01-10", 1), (1, "F", "2011-03-01", 1)])
    assert gp_topfreq(sales, CUT, customers=[1], pop=["F"], k=2)[1] == ["A", "F"]
