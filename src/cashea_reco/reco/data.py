"""Reads from the marts and ml schemas. Large reads go through COPY ... TO STDOUT (CSV), which is
far lighter than fetching millions of Python tuples."""

import io
import tempfile
from datetime import date

import pandas as pd

FEATURE_PREFIXES = ("cust_", "prod_", "cp_")
NON_FEATURE_SUFFIXES = ("_feature_ts", "_max_source_ts", "_last_purchase_ts")


def read_sql(conn, sql: str, **read_csv_kwargs) -> pd.DataFrame:
    buf = io.StringIO()
    with conn.cursor() as cur:
        cur.copy_expert(f"copy ({sql}) to stdout with (format csv, header true)", buf)
    buf.seek(0)
    return pd.read_csv(buf, **read_csv_kwargs)


def load_sales(conn) -> pd.DataFrame:
    """Sale lines of real products, anonymous ones included (customer_id <NA>)."""
    df = read_sql(
        conn,
        "select customer_id, product_id, invoice_ts, quantity from marts.fct_sales_lines "
        "order by invoice_ts, line_id",
        dtype={"customer_id": "Int64", "product_id": str},
        parse_dates=["invoice_ts"],
    )
    return df


def history(sales: pd.DataFrame, cutoff: date) -> dict[int, set[str]]:
    """Products each identified customer bought before the cutoff."""
    s = sales[(sales["invoice_ts"] < pd.Timestamp(cutoff)) & sales["customer_id"].notna()]
    return s.groupby("customer_id")["product_id"].apply(set).to_dict()


def load_labels(conn, cutoff: date) -> dict[int, set[str]]:
    """Everything each identified customer bought in [cutoff, cutoff + 30d), net of exact
    in-window cancellations (ml.ml_labels)."""
    df = read_sql(
        conn,
        f"select customer_id, product_id from ml.ml_labels where cutoff_date = '{cutoff.isoformat()}'",
        dtype={"customer_id": int, "product_id": str},
    )
    return df.groupby("customer_id")["product_id"].apply(set).to_dict()


def split_truth(
    labels: dict[int, set[str]], hist: dict[int, set[str]]
) -> tuple[dict[int, set[str]], dict[int, set[str]]]:
    """Evaluated population (bought in the horizon and has history before the cutoff) and the new
    buyers (no history), which are reported separately."""
    with_history = {c: items for c, items in labels.items() if c in hist}
    new_buyers = {c: items for c, items in labels.items() if c not in hist}
    return with_history, new_buyers


def _feature_names(conn) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            "select column_name from information_schema.columns "
            "where table_schema = 'ml' and table_name = 'ml_train_pit' order by ordinal_position"
        )
        names = [r[0] for r in cur.fetchall()]
    return [n for n in names if n.startswith(FEATURE_PREFIXES) and not n.endswith(NON_FEATURE_SUFFIXES)]


def load_pit(conn, cutoffs: list[date]) -> pd.DataFrame:
    """Training/evaluation rows for the given cutoffs, with compact dtypes. Streams COPY output to
    a temporary file (millions of rows), not to an in-memory string."""
    feats = _feature_names(conn)
    days = ", ".join(f"'{c.isoformat()}'" for c in cutoffs)
    sql = (
        "select customer_id, product_id, cutoff_date, label_end_date, label, "
        "from_history::int as from_history, from_popular::int as from_popular, "
        + ", ".join(f"{f}::float8 as {f}" for f in feats)
        + f" from ml.ml_train_pit where cutoff_date in ({days})"
        " order by cutoff_date, customer_id, product_id"  # fixed order: HGB binning subsamples rows
    )
    dtype = {"customer_id": "int32", "product_id": str, "label": "int8",
             "from_history": "int8", "from_popular": "int8", **{f: "float32" for f in feats}}
    with tempfile.TemporaryFile("w+") as tmp:
        with conn.cursor() as cur:
            cur.copy_expert(f"copy ({sql}) to stdout with (format csv, header true)", tmp)
        tmp.seek(0)
        df = pd.read_csv(tmp, dtype=dtype, parse_dates=["cutoff_date", "label_end_date"])
    df["product_id"] = df["product_id"].astype("category")
    return df


def feature_columns(df: pd.DataFrame) -> list[str]:
    cols = [
        c for c in df.columns
        if c.startswith(FEATURE_PREFIXES) and not c.endswith(NON_FEATURE_SUFFIXES)
    ]
    return sorted(cols) + ["from_history", "from_popular"]
