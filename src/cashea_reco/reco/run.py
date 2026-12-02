"""Stage 3: evaluate the four approaches at each test cutoff, under the same protocol.

For each cutoff c: retrain on everything before c, recommend top-10 to every customer with
history who bought in [c, c + 30d), and compare Precision@10 with a paired customer bootstrap.
"""

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from cashea_reco.db import connect
from cashea_reco.load.download import SHA256
from cashea_reco.reco import evaluate as ev
from cashea_reco.reco.baselines import gp_topfreq, popularity
from cashea_reco.reco.data import history, load_labels, load_pit, load_sales, split_truth
from cashea_reco.reco.hgb import score_hgb, top_k_from_scores, train_hgb
from cashea_reco.reco.knn import fit_item_knn, recommend_knn
from cashea_reco.reco.registry import save_model

K = 10
HORIZON_DAYS = 30
SEED = 42
BOOTSTRAP = 2000


def validate_cutoffs(cutoffs: list[date], last_day: date) -> None:
    bad = [c for c in cutoffs if c + timedelta(days=HORIZON_DAYS) > last_day]
    if bad:
        raise ValueError(
            f"cutoffs {', '.join(map(str, bad))}: the {HORIZON_DAYS}-day horizon runs past the data "
            f"(last day {last_day}); missing data would count as 'did not buy'"
        )


def training_rows(pit: pd.DataFrame, test_cutoff: date, val_cutoff: date) -> pd.DataFrame:
    """Rows whose label window closed by the test cutoff, minus the validation cutoff."""
    ok = (pit["label_end_date"] <= pd.Timestamp(test_cutoff)) & (
        pit["cutoff_date"] != pd.Timestamp(val_cutoff)
    )
    return pit[ok]


def _fill(recs: dict[int, list[str]], customers, pop: list[str]) -> dict[int, list[str]]:
    out = {}
    for c in customers:
        items = list(recs.get(c, []))[:K]
        seen = set(items)
        items += [p for p in pop if p not in seen][: K - len(items)]
        out[c] = items
    return out


def _calibration(scored: pd.DataFrame) -> dict:
    s = scored.dropna(subset=["label"])
    brier = float(((s["p"] - s["label"]) ** 2).mean())
    deciles = pd.qcut(s["p"].rank(method="first"), 10, labels=False)
    table = s.groupby(deciles).agg(mean_p=("p", "mean"), observed=("label", "mean"), n=("p", "size"))
    return {"brier": brier, "base_rate": float(s["label"].mean()), "reliability": table}


def evaluate_cutoff(
    conn, sales, pit, cutoff: date, val_cutoff: date, catalog: int, models_dir: Path | None = None
) -> dict:
    hist = history(sales, cutoff)
    truth, new_buyers = split_truth(load_labels(conn, cutoff), hist)
    customers = sorted(truth)
    pop = popularity(sales, cutoff, k=K)
    pop_anon = popularity(sales, cutoff, k=K, identified_only=False)

    recs = {
        "popularity": {c: pop for c in customers},
        "popularity_with_anonymous": {c: pop_anon for c in customers},
        "gp_topfreq": gp_topfreq(sales, cutoff, customers, pop, k=K),
        "item_knn": recommend_knn(fit_item_knn(sales, cutoff), customers, pop, k=K),
    }
    train_rows = training_rows(pit, cutoff, val_cutoff)
    model = train_hgb(train_rows,
                      pit[pit["cutoff_date"] == pd.Timestamp(val_cutoff)], seed=SEED)
    scored = score_hgb(model, pit[pit["cutoff_date"] == pd.Timestamp(cutoff)])
    recs["hgb"] = _fill(top_k_from_scores(scored, k=K), customers, pop)

    cand = scored[scored["customer_id"].isin(customers)]
    cand_pairs = set(zip(cand["customer_id"], cand["product_id"]))
    truth_pairs = [(c, p) for c, items in truth.items() for p in items]
    candidate_recall = sum(pair in cand_pairs for pair in truth_pairs) / len(truth_pairs)

    metrics, per_customer = {}, {}
    for name, r in recs.items():
        p10 = ev.precision_at_k(r, truth, K)
        per_customer[name] = p10
        metrics[name] = {
            "precision@10": float(p10.mean()),
            "recall@10": float(ev.recall_at_k(r, truth, K).mean()),
            "ndcg@10": float(ev.ndcg_at_k(r, truth, K).mean()),
            "hit_rate@10": float(ev.hit_rate_at_k(r, truth, K).mean()),
            "coverage": ev.coverage(r, catalog),
            "gini": ev.gini(r, catalog),
            **ev.repeat_explore_split(r, truth, hist, K),
        }
    best_base = max(["popularity", "gp_topfreq"], key=lambda n: metrics[n]["precision@10"])
    comparisons = {
        name: ev.paired_bootstrap(per_customer[name], per_customer[best_base], n=BOOTSTRAP, seed=SEED)
        for name in recs
    }
    diff = per_customer["hgb"] - per_customer[best_base]
    mde_n = ev.mde_customers(diff, metrics[best_base]["precision@10"])
    new_p10 = ev.precision_at_k({c: pop for c in new_buyers}, new_buyers, K)
    if models_dir is not None:  # every model trained for evaluation goes to the registry
        save_model(model, models_dir, {
            "purpose": "evaluation",
            "test_cutoff": cutoff.isoformat(),
            "train_cutoffs": sorted({d.date().isoformat() for d in train_rows["cutoff_date"]}),
            "val_cutoff": val_cutoff.isoformat(),
            "features": model.feature_names_,
            "seed": SEED,
            "dataset_sha256": SHA256,
        }, metrics={"precision@10": metrics["hgb"]["precision@10"], "n_iter": int(model.n_iter_)})
    return {
        "cutoff": cutoff.isoformat(),
        "n_customers": len(customers),
        "n_new_buyers": len(new_buyers),
        "new_buyers_popularity_p10": float(new_p10.mean()) if len(new_p10) else None,
        "best_baseline": best_base,
        "metrics": metrics,
        "vs_best_baseline": comparisons,
        "mde_customers_5pct": mde_n,
        "mde_windows_5pct": mde_n / len(customers),
        "candidate_recall": candidate_recall,
        "hgb_iterations": int(model.n_iter_),
        # Calibration over every candidate at the cutoff: p estimates P(buy) for any candidate,
        # not conditioned on the customer buying something in the horizon (the evaluated population).
        "calibration": _calibration(scored),
    }


def write_reports(results: list[dict], out: Path, tag: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in results:
        for name, m in r["metrics"].items():
            cmp_ = r["vs_best_baseline"][name]
            rows.append({"cutoff": r["cutoff"], "approach": name, **m,
                         "p10_ci_low": cmp_["a_ci_low"], "p10_ci_high": cmp_["a_ci_high"],
                         "diff_vs_best_baseline": cmp_["diff"],
                         "diff_ci_low": cmp_["ci_low"], "diff_ci_high": cmp_["ci_high"]})
    table = pd.DataFrame(rows)
    table.round(6).to_csv(out / f"results{tag}.csv", index=False)

    lines = [f"# Resultados Etapa 3{(' (' + tag.strip('_') + ')') if tag else ''}", "",
             (f"K = {K}, horizonte {HORIZON_DAYS} días, bootstrap pareado por cliente "
             f"({BOOTSTRAP} remuestreos, semilla {SEED}), IC 95 %."), ""]
    for r in results:
        lines += [f"## Corte {r['cutoff']}", "",
                  (f"Clientes evaluados: {r['n_customers']} · compradores nuevos (aparte): "
                  f"{r['n_new_buyers']} (P@10 con popularidad: {r['new_buyers_popularity_p10']:.4f}) · "
                  f"mejor línea base: `{r['best_baseline']}` · recall de candidatos de HGB: "
                  f"{r['candidate_recall']:.3f} · iteraciones HGB: {r['hgb_iterations']}"), "",
                  ("| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | "
                  "Cobertura | Gini | % aciertos repetidos |"),
                  "|---|---|---|---|---|---|---|---|---|"]
        for name, m in r["metrics"].items():
            c = r["vs_best_baseline"][name]
            lines.append(
                f"| {name} | {m['precision@10']:.4f} [{c['a_ci_low']:.4f}, {c['a_ci_high']:.4f}] | "
                f"{c['diff']:+.4f} [{c['ci_low']:+.4f}, {c['ci_high']:+.4f}] | {m['recall@10']:.4f} | "
                f"{m['ndcg@10']:.4f} | {m['hit_rate@10']:.4f} | {m['coverage']:.4f} | {m['gini']:.3f} | "
                f"{100 * m['share_repeat']:.1f} |")
        cal = r["calibration"]
        lines += ["",
                  (f"MDE: para detectar una mejora relativa del 5 % sobre `{r['best_baseline']}` "
                  f"(potencia 80 %, α 5 %) hacen falta {r['mde_customers_5pct']} clientes "
                  f"≈ {r['mde_windows_5pct']:.1f} ventanas de 30 días como esta."), "",
                  f"Calibración de HGB: Brier {cal['brier']:.4f} · tasa base {cal['base_rate']:.4f}", "",
                  "| Decil de p | p media | tasa observada | n |", "|---|---|---|---|"]
        for d, row in cal["reliability"].iterrows():
            lines.append(f"| {int(d) + 1} | {row['mean_p']:.4f} | {row['observed']:.4f} | {int(row['n'])} |")
        lines.append("")
    (out / f"results{tag}.md").write_text("\n".join(lines))
    summary = [{k: v for k, v in r.items() if k != "calibration"} for r in results]
    (out / f"results{tag}.json").write_text(json.dumps(summary, indent=2, default=float))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--val", type=date.fromisoformat, required=True)
    p.add_argument("--test", type=date.fromisoformat, nargs="+", required=True)
    p.add_argument("--out", type=Path, default=Path("reports"))
    p.add_argument("--tag", default="", help="suffix for report files (e.g. leak7)")
    p.add_argument("--models-dir", type=Path, default=Path("models"),
                   help="model registry; every evaluation model is saved there")
    args = p.parse_args(argv)

    np.random.seed(SEED)
    conn = connect()
    try:
        sales = load_sales(conn)
        validate_cutoffs(args.test, sales["invoice_ts"].max().date())
        pit = load_pit(conn, sorted({*args.test, args.val} | _train_cutoffs(conn, max(args.test))))
        catalog = sales["product_id"].nunique()
        results = [evaluate_cutoff(conn, sales, pit, c, args.val, catalog, args.models_dir)
                   for c in args.test]
    finally:
        conn.close()
    write_reports(results, args.out, f"_{args.tag}" if args.tag else "")
    for r in results:
        m = r["metrics"]
        print(r["cutoff"], {k: round(v["precision@10"], 4) for k, v in m.items()})


def _train_cutoffs(conn, last_test: date) -> set[date]:
    with conn.cursor() as cur:
        cur.execute(
            "select cutoff_date from ml.ml_cutoffs where not is_scoring and cutoff_date + 30 <= %s",
            (last_test,),
        )
        return {row[0] for row in cur.fetchall()}


if __name__ == "__main__":
    main()
