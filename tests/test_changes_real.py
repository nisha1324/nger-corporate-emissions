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
    out, renamed, h = report.compute(db)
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
    assert report.render(out, renamed, h) == (RESULTS / "CHANGES.md").read_text()
    for name in report.CSV_NAMES:
        committed = pd.read_csv(RESULTS / f"{name}.csv", dtype={"entity_id": str, "id_number": str,
                                                                "usual_id_for_name": str})
        fresh = pd.read_csv(pd.io.common.StringIO(out[name].to_csv(index=False)),
                            dtype={"entity_id": str, "id_number": str, "usual_id_for_name": str})
        pd.testing.assert_frame_equal(fresh, committed, check_dtype=False)
