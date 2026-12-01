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
        committed = pd.read_csv(RESULTS / f"{name}.csv", dtype={"anzsic_code": str})
        pd.testing.assert_frame_equal(out[name].reset_index(drop=True), committed, check_dtype=False)
