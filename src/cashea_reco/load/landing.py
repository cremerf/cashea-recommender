"""Load Dataset A into the landing table `raw.online_retail_lines` in monthly batches.

The file is static, so arrival is simulated: each month of `InvoiceDate` is one batch whose
`_loaded_at` is the first instant of the following month (deterministic, so re-running the
project tomorrow lands exactly the same rows). Every business column is kept as text; typing
happens in dbt staging. One real invoice can be held back and delivered in the last batch of
the second window, to show what a late record does to the incremental model.
"""

import argparse
import io
from datetime import datetime
from pathlib import Path

import pandas as pd

from cashea_reco.db import connect
from cashea_reco.load.download import download_dataset, extract_xlsx

SHEETS = ("Year 2009-2010", "Year 2010-2011")
COLUMNS = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}
LANDING_COLUMNS = [*COLUMNS.values(), "_source_sheet", "_source_row", "_batch_id", "_loaded_at"]
DDL = f"""
create schema if not exists raw;
create table if not exists raw.online_retail_lines (
    {", ".join(f"{c} text" for c in COLUMNS.values())},
    _source_sheet text not null,
    _source_row integer not null,
    _batch_id text not null,
    _loaded_at timestamp not null
);
"""


def _as_text(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def read_sheets(xlsx: Path) -> pd.DataFrame:
    """Both sheets, every business column as text, with the source sheet and Excel row."""
    frames = []
    raw = pd.read_excel(xlsx, sheet_name=list(SHEETS), dtype=object, engine="openpyxl")
    for sheet in SHEETS:
        df = raw[sheet].rename(columns=COLUMNS)[list(COLUMNS.values())]
        df = df.map(_as_text).astype(object)
        df["_source_sheet"] = sheet
        df["_source_row"] = range(2, len(df) + 2)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def assign_batches(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    month = pd.to_datetime(out["invoice_date"]).dt.to_period("M")
    out["_batch_id"] = month.astype(str)
    out["_loaded_at"] = (month + 1).dt.to_timestamp().dt.to_pydatetime()
    return out


def select_window(
    df: pd.DataFrame, *, through: str | None, start_after: str | None, delayed_invoice: str | None
) -> pd.DataFrame:
    """Rows of the batches in the window. The delayed invoice is withheld from its own batch and
    delivered with the metadata of the last batch of the dataset, if that batch is in the window."""
    late = df["invoice"] == delayed_invoice if delayed_invoice else pd.Series(False, df.index)
    in_window = pd.Series(True, df.index)
    if through:
        in_window &= df["_batch_id"] <= through
    if start_after:
        in_window &= df["_batch_id"] > start_after
    out = df[in_window & ~late]
    last_batch = df["_batch_id"].max()
    if late.any() and in_window[df["_batch_id"] == last_batch].any():
        delivered = df[late].copy()
        last = df[df["_batch_id"] == last_batch].iloc[0]
        delivered["_batch_id"] = last["_batch_id"]
        delivered["_loaded_at"] = last["_loaded_at"]
        out = pd.concat([out, delivered], ignore_index=True)
    return out.reset_index(drop=True)


def load_window(conn, window: pd.DataFrame) -> int:
    """Replace the window's batches in the landing table (idempotent re-delivery) via COPY."""
    batches = sorted(window["_batch_id"].unique())
    buf = io.StringIO()
    window[LANDING_COLUMNS].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    with conn, conn.cursor() as cur:
        cur.execute(DDL)
        cur.execute("delete from raw.online_retail_lines where _batch_id = any(%s)", (batches,))
        cur.copy_expert(
            f"copy raw.online_retail_lines ({', '.join(LANDING_COLUMNS)}) "
            "from stdin with (format csv, null '\\N')",
            buf,
        )
    return len(window)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--through", help="last batch (YYYY-MM) of the window")
    p.add_argument("--start-after", help="batch (YYYY-MM) after which the window starts")
    p.add_argument("--delayed-invoice", help="invoice held back and delivered in the last batch")
    p.add_argument("--data-dir", type=Path, default=Path("data"))
    args = p.parse_args(argv)

    xlsx = extract_xlsx(download_dataset(args.data_dir))
    cache = args.data_dir / "landing_rows.csv.gz"
    if cache.exists():
        df = pd.read_csv(cache, dtype=str, keep_default_na=False, na_values=["\\N"])
        df["_source_row"] = df["_source_row"].astype(int)
    else:
        df = read_sheets(xlsx)
        df.to_csv(cache, index=False, na_rep="\\N")
    window = select_window(
        assign_batches(df),
        through=args.through,
        start_after=args.start_after,
        delayed_invoice=args.delayed_invoice,
    )
    conn = connect()
    try:
        n = load_window(conn, window)
    finally:
        conn.close()
    print(f"landed {n} rows in {window['_batch_id'].nunique()} batches")


if __name__ == "__main__":
    main()
