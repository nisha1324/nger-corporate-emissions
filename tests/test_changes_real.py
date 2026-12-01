"""Part 2 on the real data: links that must (and must not) be made, totals that must reconcile with
Part 1, and that results/CHANGES.md, its CSVs and the report's fixed wording regenerate exactly."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import build, changes, source
from scripts import changes_report as report

RESULTS = source.ROOT / "results"


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    db = build.build(tmp_path_factory.mktemp("real2") / "nger.duckdb")
    out, renamed, h, d = report.compute(db)
    out["_dedup"] = d
    con = changes.connect(db)
    try:
        ey = con.execute("SELECT * FROM entity_years").df()
        year_totals = con.execute("""SELECT year, sum(scope1_t) / 1e6 AS mt FROM filings
                                     WHERE "table" = 'corp' GROUP BY year""").df().set_index("year")["mt"]
    finally:
        con.close()
    return out, renamed, h, ey, year_totals


def same_entity(ey: pd.DataFrame, *names: str) -> bool:
    return ey[ey["name"].isin(names)]["entity_id"].nunique() == 1


def test_known_links(real):
    _, _, _, ey, _ = real
    assert same_entity(ey, "Caltex Australia Limited", "CALTEX AUSTRALIA LIMITED", "AMPOL LIMITED")
    assert same_entity(ey, "OzGen Holdings Australia Pty Ltd", "OZGEN HOLDINGS AUSTRALIA PTY LTD", "GENUITY PTY LTD")
    assert same_entity(ey, "THE UNIVERSITY OF QUEENSLAND")                          # across the 2013-14 typo
    assert same_entity(ey, "The Trustee for FMR Unit Trust", "FMR INVESTMENTS PTY LIMITED")
    assert ey.groupby(["entity_id", "year"]).size().max() == 1                    # never two rows in a year


def test_borrowed_numbers_not_followed(real):
    out, _, _, ey, _ = real
    nsw = ey[ey["name"].str.startswith("NSW ELECTRICITY NETWORKS OPERATIONS PTY")]["entity_id"].unique()
    figela = ey[ey["name"].str.upper() == "FIGELA PTY LTD"]["entity_id"].unique()
    assert len(nsw) == 1 and len(figela) == 1 and nsw[0] != figela[0]
    sus = out["suspect_ids"]
    assert list(zip(sus["year"], sus["id_number"])) == [("2013-14", "63842912684"), ("2020-21", "110934891"),
                                                       ("2020-21", "003179986")]


def test_decomposition_reconciles_with_part1(real):
    out, _, _, _, totals = real
    by = out["change_by_year"]
    for r in by.itertuples():
        assert r.from_mt == pytest.approx(totals[r.from_year]) and r.to_mt == pytest.approx(totals[r.to_year])
        assert r.continuing_change_mt + r.entered_mt + r.left_mt == pytest.approx(r.change_mt)
        assert r.continuing_cuts_mt + r.continuing_rises_mt == pytest.approx(r.continuing_change_mt)
    p = out["change_period"].iloc[0]
    assert p["continuing_change_mt"] + p["entered_mt"] + p["left_mt"] == pytest.approx(p["change_mt"])
    assert p["cut"] + p["rose"] + p["unchanged"] == p["continuing"]
    mv = out["movers"]
    assert len(mv) == p["continuing"] and mv["change_mt"].sum() == pytest.approx(p["continuing_change_mt"])
    ee = out["entries_exits"]
    assert (ee["direction"] == "entered").sum() == p["entered"] and (ee["direction"] == "left").sum() == p["left"]


def test_headline_values(real):
    _, _, h, _, _ = real
    assert (h["start_year"], h["latest_year"]) == ("2018-19", "2024-25")
    assert (h["continuing"], h["cut"], h["rose"], h["entered"], h["left"]) == (273, 135, 138, 125, 145)
    assert h["cutters_for_half"] == 6 and h["biggest_cutter"] == "AGL ENERGY LIMITED"
    assert round(h["continuing_change_mt"], 1) == -48.9 and round(h["turnover_net_mt"], 1) == 4.9
    assert h["shared_movers"] == ["GENUITY PTY LTD", "C S ENERGY LIMITED"]
    assert h["shared_dropped"] == ["GENUITY PTY LTD"] and h["shared_entrants"] == ["IG POWER HOLDINGS LIMITED"]
    assert h["continuing_cut_every_pair_from"] == "2016-17 to 2017-18" and h["top10_in_step"] == 6


def test_cutters_for_half_is_the_fewest(real):
    out, _, h, _, _ = real
    cuts = out["movers"].query("change_mt < 0").sort_values("change_mt")["change_mt"]
    k = h["cutters_for_half"]
    assert cuts.head(k).sum() <= cuts.sum() / 2 < cuts.head(k - 1).sum()


def test_fixed_wording_matches_data(real):
    """Statements in the report that name things rather than read them from a variable."""
    out, _, h, _, _ = real
    mv, ee = out["movers"].set_index("name"), out["entries_exits"]
    apa = mv.loc["APA INFRASTRUCTURE LIMITED"]
    assert apa["name_in_start_year"] == "APT PIPELINES LIMITED" and apa["shared_facility_start"] == "Daandine Power Station"
    shown = {d: ee[ee["direction"] == d].head(report.TOP_TURNOVER)["name"].str.upper().tolist()
             for d in ("entered", "left")}
    for brand in ("CONOCOPHILLIPS", "VIVA ENERGY"):
        assert any(brand in n for n in shown["entered"]) and any(brand in n for n in shown["left"])
    assert (out["change_period"].iloc[0]["continuing_change_mt"] < out["change_period"].iloc[0]["change_mt"])  # >100%
    assert ("C S Energy Limited" in out["renamed_entities"].set_index("latest_name").loc["C S ENERGY LIMITED", "history"]
            and "CS Energy Limited" in out["renamed_entities"].set_index("latest_name").loc["C S ENERGY LIMITED", "history"])
    assert h["period_energy_change_pct"] < h["period_intensity_change_pct"] < 0          # "mostly less energy"


def test_results_regenerate_exactly(real):
    out, renamed, h, _, _ = real
    assert report.render(out, renamed, h, out["_dedup"]) == (RESULTS / "CHANGES.md").read_text()
    for name in report.CSV_NAMES:
        committed = pd.read_csv(RESULTS / f"{name}.csv", dtype={"entity_id": str, "id_number": str,
                                                                "usual_id_for_name": str})
        fresh = pd.read_csv(pd.io.common.StringIO(out[name].to_csv(index=False)),
                            dtype={"entity_id": str, "id_number": str, "usual_id_for_name": str})
        pd.testing.assert_frame_equal(fresh, committed, check_dtype=False)


# ---------------------------------------------------------------- counting each power station once

@pytest.fixture(scope="module")
def gen_db(real, tmp_path_factory):
    """The real database again, for the power-station checks (read-only queries)."""
    db = build.build(tmp_path_factory.mktemp("real2g") / "nger.duckdb")
    con = changes.connect(db)
    yield con
    con.close()


def test_generation_files_parse_and_add_up(gen_db):
    g = gen_db.execute("SELECT * FROM generation").df()
    assert sorted(g["year"].unique()) == [y for y in source.YEARS if y >= "2012-13"]
    st = g[g["type"].isin(["F", "FA"])].groupby(["year", "reporter_key"])["scope1_t"].sum()
    tot = g[g["type"] == "C"].groupby(["year", "reporter_key"])["scope1_t"].sum()
    diff = (st - tot).abs()
    assert len(st) == len(tot)
    # every corporation's stations add up to its "Corporate Total" row, except one 2015-16 row in the file
    assert list(diff[diff > 2].index) == [("2015-16", "POWER AND WATER CORPORATION")]


def test_double_counted_stations(real):
    out, _, _, _, _ = real
    dc = out["double_counted"]
    counted = dc[dc["double_counted_mt"] > 0]
    by = counted.groupby("facility")["year"].apply(list).to_dict()
    assert set(by) == {"Callide C Power Station", "Daandine Power Station"}
    assert "2015-16" not in by["Callide C Power Station"] and len(by["Callide C Power Station"]) == 12
    assert by["Daandine Power Station"] == ["2016-17", "2017-18", "2018-19", "2019-20", "2020-21"]
    c = counted.set_index(["year", "facility"]).loc[("2018-19", "Callide C Power Station")]
    assert c["scope1_mt"] * 1e6 == pytest.approx(5_782_739)
    # every one is the same figures under two corporations, both in the corporate table
    assert (counted["reporters"] == 2).all() and (counted["reporters_in_table"] == 2).all()


def test_dedup_reconciles(real):
    out, _, h, _, totals = real
    d = out["_dedup"]
    dy = out["dedup_by_year"].set_index("year")
    for y, r in dy.iterrows():
        assert r["corp_scope1_mt"] == pytest.approx(totals[y])
    cov = dy.dropna(subset=["cer_scope1_mt"])
    assert (cov["once_covered_pct"] < 100).all() and (cov["published_covered_pct"] > 100).sum() == 6
    p = out["dedup_period"].iloc[0]
    steps = p["continuing_change_mt"] + p["entered_mt"] + p["left_mt"] + p["stations_change_mt"]
    assert p["from_once_mt"] + steps == pytest.approx(p["to_once_mt"])
    assert p["from_once_mt"] == pytest.approx(dy.loc[h["start_year"], "corp_scope1_once_mt"])
    assert p["to_once_mt"] == pytest.approx(dy.loc[h["latest_year"], "corp_scope1_once_mt"])
    assert p["continuing_cuts_mt"] + p["continuing_rises_mt"] == pytest.approx(p["continuing_change_mt"])
    mv = out["movers"]
    assert mv["change_excl_shared_mt"].sum() == pytest.approx(p["continuing_change_mt"])
    assert d["peak_once_year"] == h["start_year"]                  # "still the peak"
    ee = out["entries_exits"]
    entered = ee[ee["direction"] == "entered"]
    assert (entered["scope1_mt"] - entered["shared_scope1_mt"]).sum() == pytest.approx(p["entered_mt"])


def test_dedup_headline_values(real):
    out, _, _, _, _ = real
    d = out["_dedup"]
    assert round(d["change_once_mt"], 1) == -41.8 and round(d["once_turnover_net_mt"], 1) == 1.3
    assert (d["once_cov_min"], d["once_cov_max"]) == (98.2, 98.9)
    assert d["shared_mover_ranks"]["GENUITY PTY LTD"] == 21 and d["published_rank_genuity"] == 2
    assert round(d["genuity_station_share_pct"]) == 89
    assert d["once_cutters_for_half"] == 6
    cuts = out["movers"].query("change_excl_shared_mt < 0").sort_values("change_excl_shared_mt")["change_excl_shared_mt"]
    k = d["once_cutters_for_half"]
    assert cuts.head(k).sum() <= cuts.sum() / 2 < cuts.head(k - 1).sum()


def test_dedup_fixed_wording(real, gen_db):
    """Statements in the double-counting section that name things rather than read them from a variable."""
    out, _, _, _, _ = real
    d = out["_dedup"]
    # Bayswater and Liddell 2014-15 under AGL Energy and Macquarie Generation, different figures
    sp = out["split_stations"]
    for station in ("BAYSWATER POWER STATION", "LIDDELL POWER STATION"):
        r = sp[(sp["year"] == "2014-15") & (sp["facility"] == station)].iloc[0]
        assert r["reporter_names"] == "AGL ENERGY LIMITED and MACQUARIE GENERATION" and r["figure_sets"] == 2
    # 2015-16: Callide C under CS Energy only; OzGen's total about half the years either side
    callide = gen_db.execute("""SELECT reporter FROM station_reports WHERE year = '2015-16'
                                AND facility_key = 'CALLIDE C POWER STATION'""").fetchall()
    assert callide == [("C S ENERGY LIMITED",)]
    oz = d["ozgen"]
    assert 0.4 < oz["mid"] / oz["before"] < 0.6 and 0.4 < oz["mid"] / oz["after"] < 0.6
    # Daandine 2016-17: no note in the corporate table, a note in the power-station table
    corp_note = gen_db.execute("""SELECT count(*) FROM filings WHERE year = '2016-17' AND note ILIKE '%Daandine%'""")
    assert corp_note.fetchone()[0] == 0
    gen_note = gen_db.execute("""SELECT count(*) FROM generation WHERE year = '2016-17'
                                 AND facility ILIKE 'Daandine%' AND note ILIKE 'Please note%'""").fetchone()[0]
    assert gen_note == 2
    # 2021-22: Clarke Energy is under the threshold, not in the table, and named by the corporate note
    nc = {(r["year"], r["facility"]): r for r in d["dup_not_counted"]}
    clarke = nc[("2021-22", "Daandine Power Station")]
    assert clarke["gen_scope12_t"] < report.PUBLICATION_THRESHOLD_T
    note = gen_db.execute("""SELECT count(*) FROM filings WHERE year = '2021-22' AND note ILIKE '%CLARKE ENERGY%'""")
    assert note.fetchone()[0] >= 1
    assert set(nc) == {("2021-22", "Daandine Power Station"), ("2020-21", "Oakey 1 Solar Farm")}
    assert nc[("2020-21", "Oakey 1 Solar Farm")]["scope1_mt"] == 0
    # the movers whose change includes a shared station are exactly the three named
    assert {r["name"] for r in d["shared_movers"]} == {"GENUITY PTY LTD", "C S ENERGY LIMITED",
                                                       "APA INFRASTRUCTURE LIMITED"}
    # IG Power's whole 2024-25 figure is Callide C
    ee = out["entries_exits"].set_index("name")
    assert ee.loc["IG POWER HOLDINGS LIMITED", "shared_scope1_mt"] == pytest.approx(
        ee.loc["IG POWER HOLDINGS LIMITED", "scope1_mt"])
