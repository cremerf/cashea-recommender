"""Close the loop: train the final model on every labelled cutoff, register it, score today's
candidates (ml.ml_score_set) and write the top-k per customer to serving.recommendations, the
table the app would read.

Ranking is by p (the term Dataset A allows; see docs/funcion-objetivo.md for p·m). Customers with
fewer than k scored candidates are filled with recent popularity.
"""

import argparse
import io
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss

from cashea_reco.db import connect
from cashea_reco.load.download import SHA256
from cashea_reco.reco.baselines import popularity
from cashea_reco.reco.data import load_pit, load_sales, load_score_set
from cashea_reco.reco.hgb import score_hgb, train_hgb
from cashea_reco.reco.registry import save_model

K = 10
SEED = 42
DDL = """
create schema if not exists serving;
create table if not exists serving.recommendations (
    scoring_date date not null,
    customer_id integer not null,
    rank integer not null,
    product_id text not null,
    p double precision,
    source text not null,
    model_version text not null,
    primary key (scoring_date, customer_id, rank)
);
"""
COLUMNS = ["scoring_date", "customer_id", "rank", "product_id", "p", "source", "model_version"]


def build_recommendations(
    scored: pd.DataFrame, customers, pop: list[str], k: int = K
) -> pd.DataFrame:
    """Top-k per customer by p (ties by product_id), filled with `pop` without duplicates."""
    ranked = (
        scored[["customer_id", "product_id", "p"]]
        .astype({"product_id": str})
        .sort_values(["customer_id", "p", "product_id"], ascending=[True, False, True])
    )
    top = {c: g.head(k) for c, g in ranked.groupby("customer_id", sort=False)}
    rows = []
    for c in customers:
        own = top.get(c)
        items = [] if own is None else list(zip(own["product_id"], own["p"]))
        chosen = [(prod, p, "hgb") for prod, p in items]
        seen = {prod for prod, _ in items}
        for prod in pop:
            if len(chosen) >= k:
                break
            if prod not in seen:
                chosen.append((prod, np.nan, "popularity_fill"))
                seen.add(prod)
        rows += [(int(c), r, prod, p, src) for r, (prod, p, src) in enumerate(chosen, start=1)]
    return pd.DataFrame(rows, columns=["customer_id", "rank", "product_id", "p", "source"])


def write_recommendations(conn, recs: pd.DataFrame, scoring_date: date) -> int:
    """Replace the recommendations of `scoring_date` (idempotent re-scoring)."""
    buf = io.StringIO()
    recs[COLUMNS].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    with conn, conn.cursor() as cur:
        cur.execute(DDL)
        cur.execute("delete from serving.recommendations where scoring_date = %s", (scoring_date,))
        cur.copy_expert(
            f"copy serving.recommendations ({', '.join(COLUMNS)}) from stdin "
            "with (format csv, null '\\N')",
            buf,
        )
    return len(recs)


def _cutoffs(conn) -> tuple[list[date], date]:
    with conn.cursor() as cur:
        cur.execute("select cutoff_date, is_scoring from ml.ml_cutoffs order by cutoff_date")
        rows = cur.fetchall()
    return [d for d, s in rows if not s], next(d for d, s in rows if s)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--val", type=date.fromisoformat, required=True)
    p.add_argument("--models-dir", type=Path, default=Path("models"))
    args = p.parse_args(argv)

    conn = connect()
    try:
        labelled, scoring_date = _cutoffs(conn)
        pit = load_pit(conn, labelled)
        val_mask = pit["cutoff_date"] == pd.Timestamp(args.val)
        model = train_hgb(pit[~val_mask], pit[val_mask], seed=SEED)
        val_scored = score_hgb(model, pit[val_mask])
        metrics = {
            "val_log_loss": float(log_loss(val_scored["label"], val_scored["p"])),
            "val_brier": float(brier_score_loss(val_scored["label"], val_scored["p"])),
            "n_iter": int(model.n_iter_),
            "n_train_rows": int((~val_mask).sum()),
        }
        meta = {
            "purpose": "final",
            "train_cutoffs": sorted(d.isoformat() for d in labelled if d != args.val),
            "val_cutoff": args.val.isoformat(),
            "features": model.feature_names_,
            "seed": SEED,
            "dataset_sha256": SHA256,
        }
        path = save_model(model, args.models_dir, meta, metrics)
        del pit

        scored = score_hgb(model, load_score_set(conn))
        pop = popularity(load_sales(conn), scoring_date, k=K)
        customers = sorted(scored["customer_id"].unique())
        recs = build_recommendations(scored, customers, pop, K).assign(
            scoring_date=scoring_date, model_version=path.name
        )
        n = write_recommendations(conn, recs, scoring_date)
    finally:
        conn.close()
    print(f"model {path.name} → {path}; {n} recommendations for {len(customers)} customers "
          f"on {scoring_date} (val log loss {metrics['val_log_loss']:.4f})")


if __name__ == "__main__":
    main()
