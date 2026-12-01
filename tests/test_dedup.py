"""Counting each power station once (Part 2), on the fixture, against results worked out by hand.

Fixture (conftest.py), scope 1 in tonnes:
    2023-24  Test Power Station: ALPHA LTD and BETA PTY LTD, 150,000 each (both in the table) -> 150,000 twice
    2024-25  Test Power Station: ALPHA LIMITED and DELTA CAFÉ, 50,000 each (both in the table) -> 50,000 twice
             Other Station: DELTA and OMEGA (not in the table), 5,000 -> counted once
             Split Station: ALPHA 10,000 and BETA HOLDINGS 5,000, different figures -> not a double count
Each corporation without Test Power Station (the station double counted in either year):
    ALPHA  1,000,000 - 150,000 = 850,000 -> 900,000 - 50,000 = 850,000   unchanged (boundary)
    BETA     200,000 - 150,000 =  50,000 -> 100,000 -      0 = 100,000   +50,000
    DELTA    entered  60,000 - 50,000 = 10,000;  GAMMA left 50,000;  EPSILON entered with 0
Test Power Station counted once: 150,000 -> 50,000 (-100,000).
Totals counted once: 1,250,000 - 150,000 = 1,100,000 -> 1,060,000 - 50,000 = 1,010,000 (-90,000)
                   = +50,000 (continuing) + 10,000 (entered) - 50,000 (left) - 100,000 (station).
"""
from __future__ import annotations

import math

import pytest

from nger import changes


@pytest.fixture(scope="module")
def ch(fixture_dirs) -> dict:
    con = changes.connect(fixture_dirs["db"], latest_year="2024-25", start_year="2023-24")
    try:
        return changes.run_all(con)
    finally:
        con.close()


def test_double_counted(ch):
    dc = ch["double_counted"]
    got = [(r.year, r.facility, r.reporters, r.reporters_in_table, round(r.double_counted_mt, 6))
           for r in dc.itertuples()]
    assert got == [("2023-24", "Test Power Station", 2, 2, 0.15),
                   ("2024-25", "Test Power Station", 2, 2, 0.05),
                   ("2024-25", "Other Station", 2, 1, 0.0)]
    assert dc.iloc[2]["reporters_not_in_table"] == "OMEGA PTY LTD"
    assert dc.iloc[0]["reporter_names"] == "ALPHA LTD and BETA PTY LTD"


def test_split_station_is_not_a_double_count(ch):
    s = ch["split_stations"]
    assert len(s) == 1
    r = s.iloc[0]
    assert (r["year"], r["facility"], r["figure_sets"], round(r["scope1_mt"], 6)) == (
        "2024-25", "SPLIT STATION", 2, 0.015)
    assert "Split Station" not in set(ch["double_counted"]["facility"])


def test_dedup_by_year(ch):
    d = ch["dedup_by_year"].set_index("year")
    assert list(d.index) == ["2023-24", "2024-25"]
    assert d.loc["2023-24", "corp_scope1_once_mt"] == pytest.approx(1.10)
    assert d.loc["2024-25", "corp_scope1_once_mt"] == pytest.approx(1.01)
    assert d.loc["2024-25", "stations"] == "Test Power Station"
    # corporations + RTC 2024-25: 1.06 + 0.03 = 1.09 Mt against a stated 1.1 Mt
    assert d.loc["2024-25", "published_covered_pct"] == 99.1 and d.loc["2024-25", "once_covered_pct"] == 94.5
    assert math.isnan(d.loc["2023-24", "cer_scope1_mt"])


def test_movers_without_shared_stations(ch):
    mv = ch["movers"].set_index("name")
    a, b = mv.loc["ALPHA LIMITED"], mv.loc["BETA HOLDINGS PTY LTD"]
    assert (a["shared_scope1_start_mt"], a["shared_scope1_latest_mt"]) == pytest.approx((0.15, 0.05))
    assert a["change_excl_shared_mt"] == pytest.approx(0.0, abs=1e-12)
    assert (b["shared_scope1_start_mt"], b["shared_scope1_latest_mt"]) == pytest.approx((0.15, 0.0))
    assert b["change_excl_shared_mt"] == pytest.approx(0.05)


def test_entries_exits_shared_part(ch):
    ee = ch["entries_exits"].set_index("name")["shared_scope1_mt"]
    assert ee["DELTA CAFÉ PTY LTD"] == pytest.approx(0.05)
    assert ee["GAMMA LIMITED"] == 0 and ee["EPSILON LTD"] == 0


def test_period_stations(ch):
    ps = ch["period_stations"]
    assert list(ps["facility"]) == ["Test Power Station"]          # Other Station is never counted twice
    r = ps.iloc[0]
    assert (r["once_start_mt"], r["once_latest_mt"], r["change_mt"]) == pytest.approx((0.15, 0.05, -0.10))
    assert (r["double_counted_start_mt"], r["double_counted_latest_mt"]) == pytest.approx((0.15, 0.05))
    assert r["reporters_latest"] == "ALPHA LIMITED and DELTA CAFÉ PTY LTD"


def test_dedup_period_bridge(ch):
    p = ch["dedup_period"].iloc[0]
    assert (p["from_once_mt"], p["to_once_mt"], p["change_once_mt"]) == pytest.approx((1.10, 1.01, -0.09))
    assert (p["cut"], p["rose"]) == (0, 1)                          # ALPHA is unchanged without the station
    assert (p["continuing_cuts_mt"], p["continuing_rises_mt"]) == pytest.approx((0.0, 0.05))
    assert (p["entered_mt"], p["left_mt"], p["stations_change_mt"]) == pytest.approx((0.01, -0.05, -0.10))
    steps = p["continuing_change_mt"] + p["entered_mt"] + p["left_mt"] + p["stations_change_mt"]
    assert p["from_once_mt"] + steps == pytest.approx(p["to_once_mt"])
