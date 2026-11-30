"""Edge cases for the size bands, the scope mix and the threshold check, on rows built in memory."""
from __future__ import annotations

import duckdb
import pandas as pd
import pytest

from nger import load, profile

SQL = profile.SQL_DIR


def con_with(rows: list[dict]) -> duckdb.DuckDBPyConnection:
    base = {c: None for c in load.COLUMNS}
    df = pd.DataFrame([{**base, "table": "corp", "year": "2024-25", "status": "reported",
                        "energy_measure": "net energy consumed", "footnote_marker": False,
                        "encoding": "utf-8", "energy_gj": 1.0, **r} for r in rows], columns=load.COLUMNS)
    for c in ("scope1_t", "scope2_t", "scope12_published_t", "energy_gj"):
        df[c] = df[c].astype("float64")
    df["name_key"] = df["name"]
    con = duckdb.connect()
    con.register("df", df)
    con.execute("CREATE TABLE filings AS SELECT * FROM df")
    con.execute("CREATE TABLE footnotes (\"table\" VARCHAR, year VARCHAR, footnote VARCHAR)")
    con.execute("SET VARIABLE latest_year = '2024-25'")
    con.execute("SET VARIABLE top_n = 15")
    return con


def run(con, name: str) -> pd.DataFrame:
    return con.execute((SQL / name).read_text()).df()


def test_size_band_edges():
    con = con_with([{"name": "A", "scope1_t": 600_000.0, "scope2_t": 400_000.0},     # exactly 1 Mt -> 1-5 Mt
                    {"name": "B", "scope1_t": 99_999.0, "scope2_t": 1.0},            # exactly 100 kt -> 100-250 kt
                    {"name": "C", "scope1_t": 5_000_000.0, "scope2_t": 0.0}])        # exactly 5 Mt -> 5 Mt or more
    b = run(con, "size_bands.sql").set_index("size")["corporations"].to_dict()
    assert b == {"100-250 kt": 1, "1-5 Mt": 1, "5 Mt or more": 1}


def test_scope_mix_tie_counts_as_mostly_scope_1():
    con = con_with([{"name": "A", "scope1_t": 70_000.0, "scope2_t": 70_000.0},
                    {"name": "B", "scope1_t": 0.0, "scope2_t": 90_000.0}])
    m = run(con, "scope_mix.sql").set_index("mix")["corporations"].to_dict()
    assert m == {"Mostly scope 1": 1, "Scope 2 only (no scope 1)": 1}


def test_threshold_check_ignores_unknown_totals():
    con = con_with([{"name": "A", "scope1_t": 40_000.0, "scope2_t": None},           # total unknown: not counted
                    {"name": "B", "scope1_t": 30_000.0, "scope2_t": 19_999.0},       # 49,999: below
                    {"name": "C", "scope1_t": 30_000.0, "scope2_t": 20_000.0}])      # exactly 50 kt: not below
    qc = run(con, "quality_checks.sql").set_index("check_no")
    assert qc.loc[11, "found"] == 1


@pytest.mark.parametrize("raw", ["Unit 12", "Mine Site 2", "GHP 104 160 689 PTY LTD"])
def test_trailing_numbers_after_a_space_are_kept(raw):
    assert load.clean_name(raw) == (raw, False)
