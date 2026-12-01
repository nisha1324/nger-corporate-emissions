"""Part 3 queries on the hand-made Safeguard fixture (tests/conftest.py), against results worked out by hand."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import sectors as S


@pytest.fixture(scope="module")
def out(fixture_dirs) -> dict:
    con = S.connect(fixture_dirs["db"])
    try:
        return S.run_all(con)
    finally:
        con.close()


def test_scheme_totals(out):
    s = out["safeguard_scheme"].set_index("year")
    a, b = s.loc["2023-24"], s.loc["2024-25"]
    # 2023-24: Beta Mine has two rows but counts once; the 58B facility is left out.
    assert (a["facilities"], a["rows"], a["mymp"]) == (4, 5, 1)
    assert (a["covered_mt"], a["baseline_mt"], a["before_units_mt"], a["net_gap_mt"], a["net_mt"]) == (
        1.72, 1.7, 1.73, 0.03, 1.64)
    assert (a["above"], a["shortfall_mt"], a["headroom_mt"]) == (3, 0.14, 0.11)
    assert (a["above_excl_mymp"], a["shortfall_excl_mymp_mt"]) == (2, 0.09)
    assert (a["surrendering"], a["accus_m"], a["smcs_surrendered_m"], a["units_surrendered_m"]) == (2, 0.07, 0.02, 0.09)
    assert a["accu_share_pct"] == 77.8
    assert (a["smc_facilities"], a["smcs_issued_m"]) == (2, 0.11)          # 0.15 if the 58B facility were in
    assert (a["still_above"], a["still_above_mt"]) == (1, 0.05)
    # 2024-25: deemed ACCUs count as ACCUs; the facility with no baseline is in covered only.
    assert (b["facilities"], b["no_baseline"], b["no_baseline_covered_mt"]) == (4, 1, 0.11)
    assert (b["covered_mt"], b["before_units_mt"], b["baseline_mt"], b["net_gap_mt"], b["net_mt"]) == (
        1.74, 1.63, 1.58, 0.05, 1.65)
    assert (b["above"], b["shortfall_mt"], b["headroom_mt"]) == (1, 0.09, 0.04)
    assert (b["accus_m"], b["smcs_surrendered_m"], b["smcs_issued_m"]) == (0.07, 0.02, 0.02)
    assert (b["still_above"], b["still_above_mt"]) == (0, 0.0)


def test_reconcile(out):
    r = out["safeguard_reconcile"].set_index(["year", "metric"])
    assert r.loc[("2023-24", "covered_facilities"), "matches"]               # distinct facilities: 4, not 5 rows
    assert r.loc[("2023-24", "smcs_issued"), "matches"]
    assert r.loc[("2024-25", "covered_emissions"), "this_table"] == 1.74
    assert r.loc[("2024-25", "covered_emissions"), "matches"]                # 0.04 is within the CER's rounding
    row = r.loc[("2024-25", "total_excess")]
    assert (row["this_table"], row["difference"], row["matches"]) == (0.09, -0.11, False)


def test_sectors(out):
    sec = out["safeguard_sectors"]
    sl = sec[sec["year"] == "2024-25"].set_index("sector")
    assert list(sl.index) == ["Oil and gas extraction", "Transport", "Coal mining",
                              "Food, paper and other manufacturing"]       # by covered emissions
    coal = sl.loc["Coal mining"]
    assert (coal["facilities"], coal["covered_mt"], coal["methane_pct"], coal["baseline_mt"], coal["net_gap_mt"]) == (
        1, 0.27, 74.1, 0.18, 0.09)
    assert (coal["above"], coal["above_pct"], coal["shortfall_mt"], coal["headroom_mt"]) == (1, 100, 0.09, 0)
    food = sl.loc["Food, paper and other manufacturing"]
    assert food["no_baseline_mt"] == 0.11 and pd.isna(food["baseline_mt"]) and pd.isna(food["above_pct"])
    beta = sec[(sec["year"] == "2023-24") & (sec["sector"] == "Metal ore mining")].iloc[0]
    assert (beta["facilities"], beta["above"], beta["shortfall_mt"], beta["headroom_mt"], beta["net_gap_mt"]) == (
        1, 1, 0.02, 0.01, 0.01)                                              # one facility, two emitters


def test_sector_change(out):
    ch = out["safeguard_sector_change"].set_index("sector")
    coal = ch.loc["Coal mining"]
    assert (coal["covered_change_mt"], coal["covered_change_pct"], coal["baseline_change_pct"]) == (0.01, 3.8, -10.0)
    gone = ch.loc["Metal ore mining"]                                         # in the first year only
    assert (gone["facilities_start"], gone["facilities_latest"], gone["covered_change_mt"]) == (1, 0, -0.21)
    assert pd.isna(gone["covered_change_pct"])
    new = ch.loc["Transport"]
    assert (new["facilities_start"], new["covered_change_mt"]) == (0, 0.48)


def test_top_shortfall_and_headline(out):
    top = out["safeguard_top_shortfall"]
    assert top["facility"].tolist() == ["Alpha Mine"]
    assert (top["shortfall_mt"].iloc[0], top["shortfall_pct_of_baseline"].iloc[0]) == (0.09, 50.0)
    h = S.headline(out, corp_scope1_latest_mt=3.48)
    assert (h["first_year"], h["latest_year"]) == ("2023-24", "2024-25")
    assert (h["reconcile_checked"], h["reconcile_matched"]) == (4, 3)
    assert h["reconcile_mismatches"] == [["2024-25", "total_excess"]]
    assert h["sectors_baseline_fell_faster"] == 2                              # oil and gas, coal
    assert h["biggest_short_sector"] == "Coal mining" and h["biggest_short_sector_share_pct"] == 100
    assert round(h["safeguard_share_of_corp_pct"], 1) == 50.0
    assert h["above_latest_pct"] == 100 / 3                                    # 1 of the 3 with a baseline
