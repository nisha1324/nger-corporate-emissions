"""The committed raw files and results: hashes, known values, and that the report regenerates exactly."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import build, load, profile, source
from scripts import download_data, fetch_national_totals
from scripts import profile_report as report

RESULTS = source.ROOT / "results"


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    db = build.build(tmp_path_factory.mktemp("real") / "nger.duckdb")
    con = profile.connect(db)
    try:
        out = profile.run_all(con)
        named = profile.named_rows(con)
    finally:
        con.close()
    return out, named, load.load_all()


def test_raw_files_match_pins():
    assert download_data.check(source.RAW_DIR)


def test_row_counts(real):
    _, _, rows = real
    assert len(rows) == 6756
    n = rows.groupby(["table", "year"]).size()
    assert n[("corp", "2008-09")] == 233 and n[("corp", "2024-25")] == 398 and n[("rtc", "2015-16")] == 6


def test_known_values(real):
    _, _, rows = real
    agl = rows[(rows["year"] == "2024-25") & (rows["name"] == "AGL ENERGY LIMITED")].iloc[0]
    assert (agl["scope1_t"], agl["scope2_t"], agl["energy_gj"]) == (30_439_497, 247_661, 233_755_617)
    assert agl["id_number"] == "74115061375" and agl["id_valid"]
    boral = rows[(rows["year"] == "2009-10") & (rows["name_raw"] == "Boral Limited2")].iloc[0]
    assert boral["name"] == "Boral Limited" and pd.isna(boral["energy_gj"])
    knauf = rows[(rows["year"] == "2012-13") & (rows["name"] == "Knauf Australia Pty Ltd")].iloc[0]
    assert knauf["status"] == "withheld"


def test_every_year_has_one_energy_measure_and_expected_layout(real):
    _, _, rows = real
    corp = rows[rows["table"] == "corp"]
    assert corp.groupby("year")["energy_measure"].nunique().max() == 1
    assert corp.loc[corp["year"] < "2013-14", "id_type"].isna().all()       # no identifier column before 2013-14
    assert corp.loc[corp["year"] >= "2013-14", "status"].eq("reported").sum() == corp[corp["year"] >= "2013-14"].shape[0] - 1


def test_results_regenerate_exactly(real):
    out, named, _ = real
    h = profile.headline(out)
    assert report.render(out, named, h) == (RESULTS / "PROFILE.md").read_text()
    for name, df in out.items():
        if name == "concentration_curve":
            continue
        committed = pd.read_csv(RESULTS / f"{name}.csv")
        fresh = pd.read_csv(pd.io.common.StringIO(df.to_csv(index=False)))
        pd.testing.assert_frame_equal(fresh, committed, check_dtype=False)
    for name, df in named.items():
        committed = pd.read_csv(RESULTS / f"qc_{name}.csv")
        fresh = pd.read_csv(pd.io.common.StringIO(df.to_csv(index=False)))
        pd.testing.assert_frame_equal(fresh, committed, check_dtype=False)


def test_national_totals_reference():
    t = pd.read_csv(source.REFERENCE_DIR / "cer_national_totals.csv")
    assert list(t["year"]) == [y for y in source.YEARS if y >= "2014-15"]
    assert t.set_index("year").loc["2024-25", ["scope1_mt", "scope2_mt", "net_energy_pj"]].tolist() == [296.6, 73.0, 3580.5]


@pytest.mark.parametrize("text,expected", [
    # 2024-25 wording
    ("For the 2024–25 year, corporations reported a total of: 296.6 million tonnes of carbon dioxide equivalent "
     "(Mt CO 2 -e) direct (scope 1) greenhouse gas emissions 73.0 Mt CO 2 -e of indirect (scope 2) greenhouse gas "
     "emissions 3,580.5 petajoules (PJ) of net energy consumed", (296.6, 73.0, 3580.5)),
    # 2014-15 wording
    ("For 2014–15, corporations reported a total of: 322 million tonnes scope 1 greenhouse gas emissions (carbon "
     "dioxide equivalent) 91 million tonnes scope 2 greenhouse gas emissions (carbon dioxide equivalent), and 4041 "
     "petajoules net energy consumed.", (322, 91, 4041)),
])
def test_parse_national_totals(text, expected):
    assert fetch_national_totals.parse_totals(text) == expected


def test_headline_logic(real):
    out, _, _ = real
    h = profile.headline(out)
    s1 = out["year_summary"].set_index("year")["corp_scope1_mt"]
    assert h["peak_year"] == "2018-19" and h["scope1_low_year"] == "2013-14" and h["scope1_max_year"] == "2008-09"
    assert all(s1.loc[a] > s1.loc[b] for a, b in zip(s1.loc["2018-19":].index, s1.loc["2018-19":].index[1:]))
    assert h["mostly_scope2"] == 152 and h["for_half"] == 12 and h["for_80"] == 42
