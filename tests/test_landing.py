from datetime import datetime

import openpyxl
import pandas as pd

from cashea_reco.load.landing import SHEETS, assign_batches, read_sheets, select_window

HEADER = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price",
          "Customer ID", "Country"]


def _xlsx(path):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    ws1 = wb.create_sheet(SHEETS[0])
    ws1.append(HEADER)
    ws1.append([489434, 85048, "15CM CHRISTMAS GLASS BALL 20 LIGHTS", 12,
                datetime(2009, 12, 1, 7, 45), 6.95, 13085, "United Kingdom"])
    ws2 = wb.create_sheet(SHEETS[1])
    ws2.append(HEADER)
    ws2.append(["C536379", "85123A", None, -1, datetime(2010, 12, 1, 9, 41), 2.55, None,
                "United Kingdom"])
    wb.save(path)
    return path


def test_read_sheets_keeps_codes_as_text(tmp_path):
    df = read_sheets(_xlsx(tmp_path / "f.xlsx"))
    first = df.iloc[0]
    assert first["stock_code"] == "85048"
    assert first["customer_id"] == "13085"
    assert first["invoice"] == "489434"
    assert first["_source_sheet"] == SHEETS[0] and first["_source_row"] == 2
    assert pd.isna(df.iloc[1]["customer_id"]) and pd.isna(df.iloc[1]["description"])


def test_assign_batches_deterministic():
    df = pd.DataFrame({"invoice": ["1"], "invoice_date": ["2010-02-15 11:57:00"]})
    out = assign_batches(df)
    assert out.loc[0, "_batch_id"] == "2010-02"
    assert out.loc[0, "_loaded_at"] == datetime(2010, 3, 1)


def test_assign_batches_december_rolls_year():
    out = assign_batches(pd.DataFrame({"invoice": ["1"], "invoice_date": ["2011-12-09 12:50:00"]}))
    assert out.loc[0, "_loaded_at"] == datetime(2012, 1, 1)


def _batches():
    return assign_batches(pd.DataFrame({
        "invoice": ["A1", "529368", "B2", "C3"],
        "invoice_date": ["2010-10-01 10:00:00", "2010-10-28 10:07:00",
                         "2010-12-02 10:00:00", "2011-12-09 10:00:00"],
    }))


def test_select_window_withholds_delayed_invoice_from_first_window():
    w1 = select_window(_batches(), through="2010-11", start_after=None, delayed_invoice="529368")
    assert list(w1["invoice"]) == ["A1"]


def test_select_window_delivers_delayed_invoice_in_last_batch():
    w2 = select_window(_batches(), through=None, start_after="2010-11", delayed_invoice="529368")
    late = w2[w2["invoice"] == "529368"].iloc[0]
    assert late["_batch_id"] == "2011-12" and late["_loaded_at"] == datetime(2012, 1, 1)
    assert late["invoice_date"] == "2010-10-28 10:07:00"
    assert sorted(w2["invoice"]) == ["529368", "B2", "C3"]
