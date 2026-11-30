"""Part 2 change queries on the fixture, against results worked out by hand.

Fixture (conftest.py), 2023-24 -> 2024-25, scope 1:
    ALPHA    1,000,000 -> 900,000  same ABN, name LTD -> LIMITED     continuing, -0.10 Mt
    BETA       200,000 -> 100,000  same ACN, renamed                 continuing, -0.10 Mt
    GAMMA       50,000 -> (gone)                                     left,       -0.05 Mt
    DELTA      (new)   ->  60,000  invalid ABN, shares a station     entered,    +0.06 Mt
    EPSILON    (new)   ->  listed with no figures                    entered,    +0 Mt
Totals 1.25 -> 1.06 Mt: -0.19 = -0.20 (continuing) + 0.06 (entered) - 0.05 (left).
"""
from __future__ import annotations

import duckdb
import pandas as pd
import pytest

from nger import changes


@pytest.fixture(scope="module")
def ch(fixture_dirs) -> dict:
    con = changes.connect(fixture_dirs["db"], latest_year="2024-25", start_year="2023-24")
    try:
        out = changes.run_all(con)
        out["_entities"] = con.execute("SELECT * FROM entities ORDER BY year, row_no").df()
    finally:
        con.close()
    return out


def test_fixture_entities(ch):
    e = ch["_entities"]
    assert len(e) == 7 and e["entity_id"].nunique() == 5
    assert e.loc[e["entity_name"] == "BETA HOLDINGS PTY LTD", "entity_id"].tolist() == ["005620860"] * 2
    assert list(ch["suspect_ids"]["name"]) == ["DELTA CAFÉ PTY LTD"]           # invalid ABN


def test_fixture_change_by_year(ch):
    c = ch["change_by_year"].iloc[0]
    assert (c["from_year"], c["to_year"], c["continuing"], c["entered"], c["left"]) == ("2023-24", "2024-25", 2, 2, 1)
    assert c["from_mt"] == pytest.approx(1.25) and c["to_mt"] == pytest.approx(1.06)
    assert c["continuing_cuts_mt"] == pytest.approx(-0.2) and c["continuing_rises_mt"] == 0
    assert c["entered_mt"] == pytest.approx(0.06) and c["left_mt"] == pytest.approx(-0.05)
    assert c["continuing_change_mt"] + c["entered_mt"] + c["left_mt"] == pytest.approx(c["change_mt"])


def test_fixture_change_period(ch):
    p = ch["change_period"].iloc[0]
    assert (p["continuing"], p["cut"], p["rose"], p["unchanged"]) == (2, 2, 0, 0)
    assert p["continuing_from_mt"] == pytest.approx(1.2) and p["change_mt"] == pytest.approx(-0.19)


def test_fixture_movers(ch):
    m = ch["movers"].set_index("name")
    assert list(m.index) == ["BETA HOLDINGS PTY LTD", "ALPHA LIMITED"]         # tie on change: by entity_id
    assert m.loc["ALPHA LIMITED", "change_pct"] == -10.0 and m.loc["BETA HOLDINGS PTY LTD", "change_pct"] == -50.0
    assert list(m["share_of_gross_pct"]) == [50.0, 50.0]
    assert m.loc["BETA HOLDINGS PTY LTD", "name_in_start_year"] == "BETA PTY LTD"
    assert m.loc["ALPHA LIMITED", "name_in_start_year"] == "ALPHA LTD"         # published name changed, same key
    assert m.loc["ALPHA LIMITED", "energy_change_pct"] == -10.0 and m.loc["ALPHA LIMITED", "intensity_change_pct"] == 0.0
    assert m.loc["BETA HOLDINGS PTY LTD", "intensity_change_pct"] == -44.4    # 0.2 -> 0.1111 t per GJ
    assert m["shared_facility_start"].isna().all() and m["shared_facility_latest"].isna().all()


def test_fixture_entries_exits(ch):
    e = ch["entries_exits"]
    assert list(zip(e["direction"], e["name"])) == [("entered", "DELTA CAFÉ PTY LTD"), ("entered", "EPSILON LTD"),
                                                    ("left", "GAMMA LIMITED")]
    assert list(e["scope1_mt"]) == pytest.approx([0.06, 0.0, 0.05])
    assert e["shared_facility"].tolist()[0] == "Test Power Station" and e["shared_facility"].iloc[1:].isna().all()


def test_fixture_intensity(ch):
    i = ch["intensity"].set_index("year")["scope1_kt_per_pj"]
    # 1,250 kt over 6.2 PJ; 1,060 kt over 5.7 PJ
    assert i.loc["2023-24"] == pytest.approx(1250 / 6.2) and i.loc["2024-25"] == pytest.approx(1060 / 5.7)


def test_unchanged_corporation_counted_as_neither_cut_nor_rise():
    """Boundary: equal emissions in both years (neither the fixture nor the real data has one)."""
    con = duckdb.connect()
    con.execute("CREATE TABLE entity_years AS SELECT * FROM (VALUES "
                "('2018-19', 'A', 'A', 'A', 'reported', 100.0, 0.0, 10.0), "
                "('2024-25', 'A', 'A', 'A', 'reported', 100.0, 0.0, 10.0), "
                "('2018-19', 'B', 'B', 'B', 'reported', 100.0, 0.0, 10.0), "
                "('2024-25', 'B', 'B', 'B', 'reported', 50.0, 0.0, 10.0)) "
                "t(year, entity_id, entity_name, name, status, scope1_t, scope2_t, energy_gj)")
    con.execute("SET VARIABLE start_year = '2018-19'")
    con.execute("SET VARIABLE latest_year = '2024-25'")
    p = con.execute((changes.SQL_DIR / "change_period.sql").read_text()).df().iloc[0]
    assert (p["continuing"], p["cut"], p["rose"], p["unchanged"]) == (2, 1, 0, 1)
