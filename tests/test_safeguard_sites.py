"""Part 3, following Safeguard facilities across years: the linking rules on small tables, then the site queries on
the hand-made fixture (tests/conftest.py) against results worked out by hand."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import safeguard as SG, sectors as S
from nger.load import LayoutError

LINK_COLS = ["year_from", "facility_from", "year_to", "facility_to", "decision", "reason", "source"]


def _sg(rows: list[tuple]) -> pd.DataFrame:
    """rows: (year, facility, eligible_58b)."""
    df = pd.DataFrame(rows, columns=["year", "facility", "eligible_58b"])
    df["facility_key"] = df["facility"].map(SG.facility_key)
    return df


def _links(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=LINK_COLS)


NO_LINKS = _links([])


def _site(sites: pd.DataFrame, year: str, facility: str) -> pd.Series:
    return sites[(sites["year"] == year) & (sites["facility"] == facility)].iloc[0]


def test_same_name_punctuation_and_new():
    sg = _sg([("2023-24", "Sino Iron Project – Cape Preston", False), ("2023-24", "Old Mine", False),
              ("2023-24", "Old Mine", False),                                   # two emitters, one facility
              ("2024-25", "SINO IRON PROJECT - CAPE PRESTON", False), ("2024-25", "Old  Mine", False),
              ("2024-25", "New Mine", False)])
    s = SG.assign_sites(sg, NO_LINKS)
    assert len(s) == 5                                                        # one row per facility-year
    sino = _site(s, "2024-25", "SINO IRON PROJECT - CAPE PRESTON")
    assert sino["link_rule"] == SG.RULE_PUNCT and sino["site_name"] == "Sino Iron Project – Cape Preston"
    assert _site(s, "2024-25", "Old  Mine")["link_rule"] == SG.RULE_SAME     # whitespace is already in the key
    new = _site(s, "2024-25", "New Mine")
    assert pd.isna(new["link_rule"]) and new["site_id"] != _site(s, "2023-24", "Old Mine")["site_id"]
    assert s["site_id"].nunique() == 3
    assert pd.isna(_site(s, "2023-24", "Old Mine")["link_rule"])             # first year: nothing to link to


def test_hand_links_and_a_split():
    sg = _sg([("2023-24", "Big Works", False), ("2023-24", "Koodaideri-ish", False),
              ("2024-25", "Big Works - Kiln", False), ("2024-25", "Big Works - Lime", False),
              ("2024-25", "Gudai Mine", False), ("2024-25", "Unrelated", False)])
    links = _links([("2023-24", "Big Works", "2024-25", "Big Works - Kiln", "linked", "split", "x"),
                    ("2023-24", "Big Works", "2024-25", "Big Works - Lime", "linked", "split", "x"),
                    ("2023-24", "Koodaideri-ish", "2024-25", "Gudai Mine", "linked", "rename", "x"),
                    ("2023-24", "Big Works", "2024-25", "Unrelated", "not linked", "no", "x")])
    s = SG.assign_sites(sg, links)
    works = s[s["site_name"] == "Big Works"]
    assert sorted(works["facility"]) == ["Big Works", "Big Works - Kiln", "Big Works - Lime"]
    assert works["site_id"].nunique() == 1
    assert _site(s, "2024-25", "Gudai Mine")["site_name"] == "Koodaideri-ish"
    assert _site(s, "2024-25", "Gudai Mine")["link_rule"] == SG.RULE_HAND
    assert pd.isna(_site(s, "2024-25", "Unrelated")["link_rule"])            # "not linked" rows are ignored
    assert s["site_id"].nunique() == 3


@pytest.mark.parametrize("rows, links, message", [
    ([("2023-24", "A", False), ("2024-25", "B", False)],
     [("2023-24", "A", "2024-25", "C", "linked", "", "")], "not in the 2024-25"),
    ([("2023-24", "A-1", False), ("2024-25", "A 1", False)],
     [("2023-24", "A-1", "2024-25", "A 1", "linked", "", "")], "not needed"),
    ([("2023-24", "A", False), ("2023-24", "B", False), ("2024-25", "C", False)],
     [("2023-24", "A", "2024-25", "C", "linked", "", ""), ("2023-24", "B", "2024-25", "C", "linked", "", "")],
     "linked twice"),
    ([("2023-24", "A", False), ("2024-25", "A", False), ("2024-25", "A2", True)],
     [("2023-24", "A", "2024-25", "A2", "linked", "", "")], "mixing 58B"),
    ([("2023-24", "A-B", False), ("2023-24", "A B", False)], [], "differ only in punctuation"),
    ([("2022-23", "A", False), ("2023-24", "X", False), ("2024-25", "B", False)],
     [("2022-23", "A", "2024-25", "B", "linked", "", "")], "consecutive"),
])
def test_bad_links_raise(rows, links, message):
    with pytest.raises(LayoutError, match=message):
        SG.assign_sites(_sg(rows), _links(links))


def test_hand_link_that_also_matches_by_name_raises():
    sg = _sg([("2023-24", "A", False), ("2023-24", "B", False), ("2024-25", "B", False)])
    with pytest.raises(LayoutError, match="also matches by name"):
        SG.assign_sites(sg, _links([("2023-24", "A", "2024-25", "B", "linked", "", "")]))


def test_load_links_checks_columns_and_decisions(tmp_path):
    p = tmp_path / "links.csv"
    p.write_text(",".join(LINK_COLS) + "\n2023-24,A,2024-25,B,maybe,r,s\n")
    with pytest.raises(LayoutError, match="unknown decision"):
        SG.load_links(p)
    p.write_text("year_from,facility_from\n2023-24,A\n")
    with pytest.raises(LayoutError, match="columns"):
        SG.load_links(p)


# ---------------------------------------------------------------- the fixture


@pytest.fixture(scope="module")
def out(fixture_dirs) -> dict:
    con = S.connect(fixture_dirs["db"])
    try:
        o = S.run_all(con)
        o["links"] = S.site_links(con)
        return o
    finally:
        con.close()


def test_fixture_sites(out):
    s = out["safeguard_sites"].set_index("site_name")
    assert s["status"].to_dict() == {
        "Alpha Mine": "continuing", "Gamma Gas Plant": "continuing",
        "Eta Air National Transport Facility": "entered: new to the table",
        "Zeta Works": "entered: new to the table",
        "Beta Mine": "left: not in the table",
        "Epsilon Plant": "left: fell below threshold",
        "Delta Smelter – Small": "outside the scheme",
    }
    g = s.loc["Gamma Gas Plant"]                                             # linked by hand
    assert (g["covered_change_mt"], g["gap_start_mt"], g["gap_latest_mt"]) == (-0.02, -0.1, -0.02)
    assert (g["emissions_effect_mt"], g["baseline_effect_mt"]) == (-0.02, 0.1)
    a = s.loc["Alpha Mine"]                                                  # ACCUs issued added back in 2023-24
    assert (a["covered_change_mt"], a["emissions_effect_mt"], a["baseline_effect_mt"]) == (0.01, 0.0, 0.02)
    b = s.loc["Beta Mine"]                                                   # two emitters, one site
    assert (b["covered_start_mt"], b["gap_start_mt"], b["gap_change_mt"]) == (0.21, 0.01, -0.01)
    assert b["emitters"] == "NEW OWNER PTY LTD; OLD OWNER PTY LTD"
    e = s.loc["Epsilon Plant"]                                               # still in the table as 58B
    assert (e["covered_start_mt"], e["covered_latest_58b_mt"], e["covered_change_mt"]) == (0.35, 0.04, -0.35)
    z = s.loc["Zeta Works"]                                                  # no baseline: no gap
    assert pd.isna(z["gap_latest_mt"]) and z["gap_change_mt"] == 0 and pd.isna(z["emissions_effect_mt"])
    assert s.loc["Delta Smelter – Small", "covered_start_58b_mt"] == 0.06
    assert out["links"][["facility", "linked_to", "link_rule"]].values.tolist() == [
        ["Gamma Gas Plant - Train 1", "Gamma Gas Plant", SG.RULE_HAND]]


def test_fixture_bridge(out):
    br = out["safeguard_sector_bridge"].set_index("sector")
    a = br.loc["All sectors"]
    assert br.index[-1] == "All sectors"
    assert (a["same_sites"], a["entered_new"], a["entered_threshold"], a["left_gone"], a["left_threshold"]) == (
        2, 2, 0, 1, 1)
    assert (a["same_sites_cut"], a["same_sites_rose"], a["crossed_above"], a["crossed_below"]) == (1, 1, 0, 0)
    assert (a["covered_start_mt"], a["same_sites_change_mt"], a["entered_mt"], a["left_mt"],
            a["covered_latest_mt"]) == (1.72, -0.01, 0.59, -0.56, 1.74)
    assert a["same_sites_change_pct"] == round(100 * -10_000 / 1_160_000, 1)   # Alpha + Gamma in 2023-24
    assert (a["gap_start_mt"], a["baseline_effect_mt"], a["emissions_effect_mt"], a["other_same_site_mt"],
            a["gap_entered_mt"], a["gap_left_mt"], a["gap_latest_mt"]) == (0.03, 0.12, -0.02, 0, -0.02, -0.06, 0.05)
    assert br.loc["Fuels, chemicals and fertiliser", "left_threshold"] == 1
    assert (br.loc["Transport", "entered_new"], br.loc["Transport", "gap_entered_mt"]) == (1, -0.02)
    assert "Metals manufacturing" not in br.index                            # the 58B smelter is in no total
    sch = out["safeguard_scheme"].set_index("year")
    assert (a["covered_start_mt"], a["covered_latest_mt"]) == tuple(sch["covered_mt"])
    assert (a["gap_start_mt"], a["gap_latest_mt"]) == tuple(sch["net_gap_mt"])


def test_fixture_states(out):
    st = out["safeguard_states"]
    s1 = st[st["year"] == "2024-25"].set_index("state")
    assert list(s1.index) == ["WA", "National", "QLD"]                       # by covered emissions
    q = s1.loc["QLD"]                                                        # Alpha + Zeta (no baseline)
    assert (q["facilities"], q["covered_mt"], q["methane_pct"], q["above"], q["above_pct"]) == (2, 0.38, 52.6, 1, 100)
    assert (q["shortfall_mt"], q["shortfall_share_pct"], q["top_sector"], q["top_sector_pct"]) == (
        0.09, 100.0, "Coal mining", 71)
    assert s1["covered_share_pct"].to_dict() == {"WA": 50.6, "National": 27.6, "QLD": 21.8}
    s0 = st[st["year"] == "2023-24"].set_index("state")
    assert s0["facilities"].to_dict() == {"WA": 2, "QLD": 2}                 # the 58B smelter (NSW) is left out
    assert (s0.loc["WA", "covered_mt"], s0.loc["WA", "headroom_mt"]) == (1.11, 0.11)


def test_fixture_site_headline(out):
    h = S.site_headline(out)
    assert (h["sites"], h["entered_sites"], h["left_sites"]) == (6, 2, 2)
    assert (h["fell_mt"], h["fell_still_mt"]) == (0.35, 0.04)
    assert h["top_short_state"] == "QLD" and h["top_covered_state"] == "WA"
    assert round(h["baseline_effect_share_pct"], 1) == 600.0                 # 0.12 of a 0.02 change


def test_bridge_boundaries_at_the_baseline():
    """Exactly at the baseline is not above it: 0 -> above crosses above, above -> 0 crosses below, 0 -> 0 neither;
    an unchanged facility is neither a cut nor a rise."""
    import duckdb
    from nger import source
    con = duckdb.connect()
    con.execute("""CREATE TABLE safeguard_site_change AS SELECT * FROM (VALUES
        ('A', 'Coal mining', 'continuing', 100.0, 110.0, 10.0, 0.0, 5.0, 5.0, 10.0, -5.0, NULL::DOUBLE),
        ('B', 'Coal mining', 'continuing', 100.0, 100.0, 0.0, 5.0, 0.0, -5.0, 0.0, -5.0, NULL),
        ('C', 'Coal mining', 'continuing', 100.0, 90.0, -10.0, 0.0, 0.0, 0.0, -10.0, 10.0, NULL)
    ) t(site_id, sector, status, covered_start_t, covered_latest_t, covered_change_t, gap_start_t, gap_latest_t,
        gap_change_t, emissions_effect_t, baseline_effect_t, other_gap_t)""")
    r = con.execute((source.ROOT / "sql" / "safeguard_sector_bridge.sql").read_text()).df().set_index("sector")
    c = r.loc["Coal mining"]
    assert (c["crossed_above"], c["crossed_below"]) == (1, 1)
    assert (c["same_sites_cut"], c["same_sites_rose"]) == (1, 1)
