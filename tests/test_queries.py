"""Every Part 1 query on the fixture, against results worked out by hand (see conftest.py)."""
from __future__ import annotations

import pytest

from nger import profile


def test_year_summary(fixture_out):
    ys = fixture_out["year_summary"].set_index("year")
    assert ys.loc["2023-24", "corporations"] == 3 and ys.loc["2023-24", "rtc_holders"] == 0
    assert ys.loc["2024-25", "corporations"] == 4 and ys.loc["2024-25", "rtc_holders"] == 1
    # 2024-25 corporations: 900,000 + 100,000 + 60,000 (EPSILON has no figures)
    assert ys.loc["2024-25", "corp_scope1_mt"] == pytest.approx(1.06)
    assert ys.loc["2024-25", "corp_scope2_mt"] == pytest.approx(0.408)
    assert ys.loc["2024-25", "rtc_scope1_mt"] == pytest.approx(0.03)
    assert ys.loc["2023-24", "rtc_scope1_mt"] == 0
    assert ys.loc["2024-25", "corp_energy_pj"] == pytest.approx(5.7)
    # GAMMA's blank scope 2 is left out of the sum, not counted as anything
    assert ys.loc["2023-24", "corp_scope2_mt"] == pytest.approx(0.31)


def test_coverage(fixture_out):
    c = fixture_out["coverage"].iloc[0]
    assert c["year"] == "2024-25" and len(fixture_out["coverage"]) == 1     # only years with a stated total
    assert c["scope1_covered_pct"] == pytest.approx(99.1)                   # (1.06 + 0.03) / 1.1
    assert c["scope2_covered_pct"] == pytest.approx(97.4)                   # (0.408 + 0.001) / 0.42
    assert c["energy_covered_pct"] == pytest.approx(96.7)                   # (5.7 + 0.1) / 6.0


def test_top_emitters(fixture_out):
    t = fixture_out["top_emitters"]
    assert list(t["name"]) == ["ALPHA LIMITED", "BETA HOLDINGS PTY LTD", "DELTA CAFÉ PTY LTD"]
    assert list(t["share_pct"]) == [84.9, 9.4, 5.7]                         # 900/1060, 100/1060, 60/1060
    assert list(t["cumulative_pct"]) == [84.9, 94.3, 100.0]
    assert list(t["rank"]) == [1, 2, 3]


def test_concentration(fixture_out):
    c = fixture_out["concentration"].set_index("year")
    assert c.loc["2024-25", "corporations"] == 3                            # EPSILON has no scope 1
    assert c.loc["2024-25", "top10_share_pct"] == 100.0
    assert c.loc["2024-25", "corporations_for_half"] == 1                   # ALPHA alone is 84.9%
    assert c.loc["2024-25", "corporations_for_80pct"] == 1
    assert c.loc["2023-24", "corporations_for_half"] == 1                   # 1,000,000 of 1,250,000
    assert c.loc["2023-24", "corporations_for_80pct"] == 1                  # exactly 80% counts
    curve = fixture_out["concentration_curve"]
    assert list(curve["rank"]) == [1, 2, 3]
    assert curve["cumulative_pct"].iloc[-1] == pytest.approx(100)


def test_size_bands(fixture_out):
    b = fixture_out["size_bands"].set_index("size")
    # ALPHA 908 kt -> 250 kt-1 Mt; BETA 500 kt -> 250 kt-1 Mt; DELTA 60 kt -> 50-100 kt
    assert b["corporations"].to_dict() == {"50-100 kt": 1, "250 kt-1 Mt": 2}
    assert b.loc["250 kt-1 Mt", "scope1_pct"] == 94.3


def test_scope_mix(fixture_out):
    m = fixture_out["scope_mix"].set_index("mix")
    assert m["corporations"].to_dict() == {"Scope 1 only (no scope 2)": 1, "Mostly scope 1": 1, "Mostly scope 2": 1}
    assert m.loc["Mostly scope 2", "scope2_pct"] == 98.0                    # BETA 400 of 408


def test_identifiers(fixture_out):
    i = fixture_out["identifiers"].set_index("year")
    assert i.loc["2023-24"].to_dict() == {"corporations": 3, "abn": 1, "acn": 1, "no_usable_id": 1,
                                          "failing_check_digit": 0}
    # EPSILON (no figures, no identifier) counts as 'no usable id'
    assert i.loc["2024-25"].to_dict() == {"corporations": 4, "abn": 2, "acn": 1, "no_usable_id": 1,
                                          "failing_check_digit": 1}


EXPECTED_CHECKS = {
    1: (3, 34), 2: (7, None), 3: (1, None), 4: (0, 0), 5: (0, 0), 6: (0, 0), 7: (0, 0), 8: (0, None),
    9: (1, None), 10: (1, None), 11: (0, 0), 12: (1, 0), 13: (2, None), 14: (1, None), 15: (1, None),
    16: (1, None), 17: (0, 0), 18: (0, 0), 19: (1, None), 20: (1, None),
}


def test_quality_checks(fixture_out):
    qc = fixture_out["quality_checks"].set_index("check_no")
    got = {k: (int(r["found"]), None if r["expected"] is None or str(r["expected"]) == "<NA>" else int(r["expected"]))
           for k, r in qc.iterrows()}
    assert got == EXPECTED_CHECKS
    assert qc.loc[1, "status"] == "note" and qc.loc[12, "status"] == "note" and qc.loc[4, "status"] == "pass"
    assert qc.loc[2, "status"] == "info"


def test_named_rows(fixture_out):
    named = fixture_out["_named"]
    assert named["no_figures"].to_dict("records") == [{"year": "2024-25", "name": "EPSILON LTD", "status": "no report"}]
    assert named["blank_figures"].to_dict("records") == [{"year": "2023-24", "name": "GAMMA LIMITED", "blank": "scope 2"}]
    bad = named["bad_check_digit"].iloc[0]
    assert bad["name"] == "DELTA CAFÉ PTY LTD" and bad["id_raw"] == "12 345 678 901"
    sf = named["shared_facility"].iloc[0]
    assert (sf["facility"], sf["corporations"], list(sf["missing"])) == (
        "Test Power Station", "DELTA CAFÉ PTY LTD", ["OMEGA PTY LTD"])


def test_partners_missing_matches_by_key(fixture_dirs):
    con = profile.connect(fixture_dirs["db"], latest_year="2024-25")
    try:
        # a different spelling of a corporation that is present is not reported missing
        assert profile.partners_missing(con, "2024-25", "Alpha Limited and OMEGA PTY LTD,") == ["OMEGA PTY LTD"]
    finally:
        con.close()
