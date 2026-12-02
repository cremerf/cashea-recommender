"""Integration tests: run after `make all` against the loaded Postgres (`pytest -m integration`)."""

import pytest

from cashea_reco.db import connect

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def q():
    conn = connect()

    def run(sql: str, params=None):
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    yield run
    conn.close()


def scalar(q, sql: str, params=None):
    return q(sql, params)[0][0]


def test_full_load_counts(q):
    assert scalar(q, "select count(*) from raw.online_retail_lines") == 1_067_371


def test_dedup_and_valid_sales_counts(q):
    assert scalar(q, "select count(*) from intermediate.int_lines") == 1_044_848
    valid_sales = """select count(*) from intermediate.int_lines
                     where invoice_prefix = '' and quantity > 0 and unit_price > 0"""
    assert scalar(q, valid_sales) == 1_019_653


def test_second_run_did_not_reprocess(q):
    w1 = q("""select distinct _processed_invocation_id from intermediate.int_lines
              where _batch_id <= '2010-11'""")
    w2 = q("""select distinct _processed_invocation_id from intermediate.int_lines
              where _batch_id >= '2010-12'""")
    assert len(w1) == 1 and len(w2) == 1, (w1, w2)
    assert w1 != w2, "window-1 rows were reprocessed by the second run"


def test_late_invoice_landed_in_last_batch(q):
    rows = q("""select distinct to_char(invoice_ts, 'YYYY-MM'), _batch_id
                from intermediate.int_lines where invoice_id = '529368'""")
    last_batch = scalar(q, "select max(_batch_id) from raw.online_retail_lines")
    assert rows == [("2010-10", last_batch)]


def test_snapshot_registered_changes(q):
    versioned = scalar(q, """select count(*) from (select product_id from snapshots.snap_product
                             group by 1 having count(*) >= 2) v""")
    assert versioned > 0


def test_rerun_is_idempotent(q):
    import subprocess

    def counts():
        return (scalar(q, "select count(*) from intermediate.int_lines"),
                scalar(q, "select count(*) from snapshots.snap_product"))

    before = counts()
    for cmd in (["dbt", "build", "-s", "int_lines"], ["dbt", "snapshot"]):
        subprocess.run(cmd, check=True, capture_output=True)
    assert counts() == before
