"""Part 3 on the real Safeguard tables: row counts, the table's own identities on every row, the reconciliation
with the CER's stated totals, and that results/SAFEGUARD.md and its CSVs regenerate exactly."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import build, sectors as S, source
from scripts import safeguard_report as report

RESULTS = source.ROOT / "results"


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    db = build.build(tmp_path_factory.mktemp("real3") / "nger.duckdb")
    out, h = report.compute(db)
    con = S.connect(db)
    try:
        f = con.execute("SELECT * FROM safeguard_facilities").df()
    finally:
        con.close()
    return out, h, f


def test_rows_and_flags(real):
    _, _, f = real
    assert f.groupby("year").size().to_dict() == {"2023-24": 233, "2024-25": 228}
    assert f[f["eligible_58b"]].groupby("year").size().to_dict() == {"2023-24": 12, "2024-25": 19}
    assert f[f["no_baseline"]]["facility"].tolist() == ["Beaudesert Plant - A J Bush & Sons (Mfrs) P/L"]
    assert f.groupby("year")["encoding"].first().to_dict() == {"2023-24": "cp1252", "2024-25": "utf-8"}
    assert f["sector"].nunique() == 9


def test_identities_on_every_row(real):
    _, _, f = real
    assert (f["before_units_t"] - f["accus_t"] - f["smcs_surrendered_t"] - f["net_t"]).abs().max() == 0
    b = f[f["baseline_t"].notna()]
    assert (b["net_t"] - b["baseline_t"] - b["net_position_t"]).abs().max() == 0
    ghg = f[["co2_t", "ch4_t", "n2o_t", "other_ghg_t"]].sum(axis=1)
    assert (ghg - f["covered_t"]).abs().max() <= 1                           # whole tonnes, rounded


def test_facilities_with_two_emitters(real):
    _, _, f = real
    s = f[f["in_scheme"]]
    split = s.groupby(["year", "facility"]).size()
    assert sorted(split[split > 1].index.tolist()) == [
        ("2023-24", "Blackwater Mine"), ("2023-24", "Daunia Mine"), ("2024-25", "Telfer Gold Mine")]


def test_reconciliation(real):
    out, h, _ = real
    assert (h["reconcile_matched"], h["reconcile_checked"]) == (14, 17)
    assert h["reconcile_mismatches"] == [["2023-24", "total_excess"], ["2024-25", "facilities_above_baseline"],
                                         ["2024-25", "total_excess"]]
    r = out["safeguard_reconcile"].set_index(["year", "metric"])["this_table"]
    assert (r[("2023-24", "covered_facilities")], r[("2024-25", "covered_facilities")]) == (219, 208)


def test_still_above_is_mymp_or_excess_situation(real):
    _, _, f = real
    above = f[f["in_scheme"] & (f["net_position_t"] > 0)]
    assert len(above) == 22 and (above["mymp"] | above["excess_situation"]).all()


def test_sectors_add_up_to_the_scheme(real):
    out, _, _ = real
    sec = out["safeguard_sectors"].groupby("year")[["covered_mt", "shortfall_mt", "headroom_mt"]].sum()
    sch = out["safeguard_scheme"].set_index("year")
    for c in ("covered_mt", "shortfall_mt", "headroom_mt"):
        assert (sec[c] - sch[c]).abs().max() < 0.06                            # each row rounded to 0.01


def test_headline_values(real):
    _, h, _ = real
    assert (h["covered_first_mt"], h["covered_latest_mt"]) == (135.96, 132.81)
    assert (h["baseline_first_mt"], h["baseline_latest_mt"]) == (136.07, 126.17)
    assert (h["shortfall_first_mt"], h["shortfall_latest_mt"]) == (9.11, 14.42)
    assert h["biggest_short_sector"] == "Coal mining" and h["biggest_short_sector_mt"] == 7.09
    assert h["biggest_sector"] == "Oil and gas extraction"
    assert h["sectors_baseline_fell_faster"] == 8
    assert round(h["corp_scope1_latest_mt"], 1) == 294.6                    # Part 1's 2024-25 headline


def test_results_regenerate_exactly(real):
    out, h, _ = real
    assert report.render(out, h) == (RESULTS / "SAFEGUARD.md").read_text()
    for name in S.QUERIES:
        committed = pd.read_csv(RESULTS / f"{name}.csv", dtype={"anzsic_code": str, "entity_id": str})
        pd.testing.assert_frame_equal(out[name].reset_index(drop=True), committed, check_dtype=False)


# ---------------------------------------------------------------- the same facilities across years


@pytest.fixture(scope="module")
def sites_db(real, tmp_path_factory):
    db = build.build(tmp_path_factory.mktemp("real3s") / "nger.duckdb")
    con = S.connect(db)
    try:
        yield {name: con.execute(f"SELECT * FROM {name}").df()
               for name in ("safeguard_sites", "safeguard_site_years", "safeguard_site_change", "safeguard_links")}
    finally:
        con.close()


def test_every_hand_link_is_used_and_listed(real, sites_db):
    out, _, _ = real
    links, sites = sites_db["safeguard_links"], sites_db["safeguard_sites"]
    linked = links[links["decision"] == "linked"]
    hand = sites[sites["link_rule"] == "hand-checked link"]
    assert sorted(hand["facility"]) == sorted(linked["facility_to"])
    assert len(hand) == 10 and hand["site_id"].nunique() == 9                # Fisherman's Landing is split in two
    punct = sites[sites["link_rule"] == "same name apart from punctuation"]
    assert sorted(punct["facility"]) == ["InfraBuild Steel - Laverton Steel Mill", "ODS01 Olympic Dam - UOD Facility",
                                         "Sino Iron Project - Cape Preston"]
    assert links.loc[links["decision"] == "not linked", "facility_from"].tolist() == ["Chain Valley Colliery"]
    assert len(out["safeguard_site_links"]) == 13
    assert (links["reason"].str.len() > 20).all() and (links["source"] != "").all()


def test_site_years_are_consistent(sites_db):
    sy = sites_db["safeguard_site_years"]
    assert (sy["sector"] == sy["sector_max"]).all() and (sy["state"] == sy["state_max"]).all()
    assert sy.groupby("year")["site_id"].nunique().to_dict() == {"2023-24": 231, "2024-25": 226}
    fl = sy[sy["site_name"] == "Fisherman's Landing"].set_index("year")["rows"].to_dict()
    assert fl == {"2023-24": 1, "2024-25": 2}


def test_known_statuses(real):
    out, _, _ = real
    s = out["safeguard_sites"].set_index("site_name")["status"]
    assert s["Gudai-Darri Mine"] == s["Blackwater Mine"] == s["Fisherman's Landing"] == "continuing"
    assert s["Grosvenor Mine"] == s["NKW01 Nickel West Kwinana Facility"] == "left: fell below threshold"
    assert s["Chain Valley Colliery"] == "left: not in the table"
    assert s["Vales Point Power Station"] == "entered: new to the table"
    assert s["Cook Colliery"] == "entered: rose above threshold"
    assert out["safeguard_sites"]["status"].value_counts().to_dict() == {
        "continuing": 195, "left: fell below threshold": 13, "outside the scheme": 12,
        "left: not in the table": 11, "entered: new to the table": 10, "entered: rose above threshold": 2}


def test_bridge_adds_up_exactly_in_tonnes(sites_db, real):
    out, _, _ = real
    c = sites_db["safeguard_site_change"]
    c = c[c["status"] != "outside the scheme"]
    for _sector, g in list(c.groupby("sector")) + [("All", c)]:
        start, latest = g["covered_start_t"].sum(), g["covered_latest_t"].sum()
        assert abs(start + g["covered_change_t"].sum() - latest) < 1e-6
        gap = g["gap_start_t"].sum() + g["baseline_effect_t"].sum() + g["emissions_effect_t"].sum() \
            + g["other_gap_t"].sum()
        assert abs(gap - g["gap_latest_t"].sum()) < 1e-6
    cont = c[c["status"] == "continuing"]
    assert cont["emissions_effect_t"].notna().all() and cont["other_gap_t"].isna().all()   # all have baselines
    sch = out["safeguard_scheme"].set_index("year")
    a = out["safeguard_sector_bridge"].set_index("sector").loc["All sectors"]
    assert (a["covered_start_mt"], a["covered_latest_mt"]) == tuple(sch["covered_mt"])
    assert (a["gap_start_mt"], a["gap_latest_mt"]) == tuple(sch["net_gap_mt"])
    sec = out["safeguard_sector_bridge"].iloc[:-1]
    assert sec["same_sites"].sum() == a["same_sites"] == 195


def test_crossings_recomputed(real, sites_db):
    _, h, _ = real
    s = sites_db["safeguard_site_change"]                                     # tonnes, not the rounded CSV
    c = s[s["status"] == "continuing"]
    assert h["crossed_above"] == ((c["gap_start_t"] <= 0) & (c["gap_latest_t"] > 0)).sum() == 21
    assert h["crossed_below"] == ((c["gap_start_t"] > 0) & (c["gap_latest_t"] <= 0)).sum() == 14
    assert (h["same_sites_cut"], h["same_sites_rose"]) == ((c["covered_change_t"] < 0).sum(),
                                                           (c["covered_change_t"] > 0).sum()) == (89, 106)


def test_states_add_up_to_the_scheme(real):
    out, _, _ = real
    st = out["safeguard_states"].groupby("year")[["facilities", "covered_mt", "shortfall_mt", "headroom_mt"]].sum()
    sch = out["safeguard_scheme"].set_index("year")
    assert st["facilities"].to_dict() == sch["facilities"].to_dict() == {"2023-24": 219, "2024-25": 208}
    for col in ("covered_mt", "shortfall_mt", "headroom_mt"):
        assert (st[col] - sch[col]).abs().max() < 0.06                        # each row rounded to 0.01
    assert out["safeguard_states"].groupby("year")["shortfall_share_pct"].sum().round(0).eq(100).all()


def test_site_headline_values(real):
    _, h, _ = real
    assert (h["same_sites_change_mt"], h["same_sites_change_pct"]) == (-0.51, -0.4)
    assert (h["entered_mt"], h["left_mt"], h["left_threshold"]) == (1.85, -4.49, 13)
    assert (h["baseline_effect_mt"], h["emissions_effect_mt"], h["gap_left_mt"], h["gap_entered_mt"]) == (
        6.39, 0.04, 0.6, 0.19)
    assert round(h["fell_mt"], 2) == 2.96 and round(h["fell_still_mt"], 2) == 0.70
    assert (h["coal_same_sites_mt"], h["coal_same_sites_pct"]) == (1.32, 4.5)
    assert (h["top_short_state"], h["top_short_state_share_pct"], h["top_covered_state"]) == ("QLD", 40.4, "WA")


def test_site_links_csv_regenerates(real):
    out, _, _ = real
    committed = pd.read_csv(RESULTS / "safeguard_site_links.csv")
    pd.testing.assert_frame_equal(out["safeguard_site_links"].reset_index(drop=True), committed, check_dtype=False)
