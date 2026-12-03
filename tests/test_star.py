"""Part 4, the star schema for Power BI: values on the hand-made fixture (tests/conftest.py) worked out by hand,
errors planted in a built star that the build check must catch, and on the real data, that the star adds up to the
committed results of Parts 1 to 3 and that the committed Parquet files regenerate byte for byte."""
from __future__ import annotations

import json

import duckdb
import pandas as pd
import pytest

from nger import build, source, star
from scripts import export_powerbi

RESULTS = source.ROOT / "results"
POWERBI = source.ROOT / "powerbi" / "data"


def _rows(con, sql: str) -> list[tuple]:
    return con.execute(sql).fetchall()


# ---------------------------------------------------------------- fixture, worked by hand

@pytest.fixture(scope="module")
def fx(fixture_dirs):
    con = star.build(fixture_dirs["db"], latest_year="2024-25")
    yield con
    con.close()


def test_fixture_row_counts(fx):
    counts = {t: _rows(fx, f"select count(*) from {t}")[0][0] for t, _ in star.TABLES}
    assert counts == {
        "fct_corporate_year": 8,          # 3 corporations in 2023-24, 4 in 2024-25, 1 RTC holder
        "fct_safeguard_facility": 11,     # 6 Safeguard rows in 2023-24 (Beta Mine twice), 5 in 2024-25
        "fct_double_count": 3,            # Test Power Station both years, Other Station in 2024-25
        "dim_year": 2,
        "dim_corporation": 7,             # ALPHA, BETA, GAMMA, DELTA, EPSILON, ZETA (RTC) and "not linked"
        "dim_safeguard_site": 7,          # Alpha, Beta, Gamma (renamed), Delta, Epsilon, Zeta, Eta
    }


def test_fixture_years(fx):
    assert _rows(fx, "select year_key, year_label, year_start, part2_role, cer_national_scope1_mt "
                     "from dim_year order by year_key") == [
        (2024, "2023-24", pd.Timestamp("2023-07-01").date(), "start", None),   # the peak: 1.25 Mt vs 1.06 Mt
        (2025, "2024-25", pd.Timestamp("2024-07-01").date(), "latest", 1.1),
    ]


def test_fixture_corporations(fx):
    got = fx.execute("""select corporation_label, reporter_type, part2_group, latest_size_band, years_published,
                               has_safeguard_facility
                        from dim_corporation where corporation_key > 0 order by corporation_label""").df()
    assert got.values.tolist() == [
        # renamed corporations carry their latest name
        ["ALPHA LIMITED", "Controlling corporation", "in both years", "250 kt-1 Mt", 2, True],     # 908 kt
        ["BETA HOLDINGS PTY LTD", "Controlling corporation", "in both years", "250 kt-1 Mt", 2, True],  # 500 kt
        ["DELTA CAFÉ PTY LTD", "Controlling corporation", "entered", "50-100 kt", 1, False],
        ["EPSILON LTD", "Controlling corporation", "entered", None, 1, False],   # listed with no figures
        ["GAMMA LIMITED", "Controlling corporation", "left", None, 1, False],
        ["ZETA PTY LTD (RTC holder)", "RTC holder", None, None, 1, False],
    ]
    assert _rows(fx, "select corporation_key, corporation_label, has_safeguard_facility from dim_corporation "
                     "where reporter_type = 'Not linked'") == [
        (-1, "(Safeguard emitter not linked to a corporation)", False)]


def test_fixture_corporate_facts(fx):
    assert _rows(fx, """select year_key, reporter_type, count(*), sum(scope1_t), sum(scope2_t), count(scope2_t)
                        from fct_corporate_year group by all order by all""") == [
        (2024, "Controlling corporation", 3, 1_250_000, 310_000, 2),    # GAMMA's scope 2 is blank
        (2025, "Controlling corporation", 4, 1_060_000, 408_000, 3),    # EPSILON has no figures
        (2025, "RTC holder", 1, 30_000, 1_000, 1),
    ]
    # ALPHA LTD and ALPHA LIMITED are one corporation
    assert _rows(fx, """select f.year_key, f.published_name from fct_corporate_year f
                        join dim_corporation d using (corporation_key)
                        where d.corporation_label = 'ALPHA LIMITED' order by 1""") == [
        (2024, "ALPHA LTD"), (2025, "ALPHA LIMITED")]


def test_fixture_double_counts(fx):
    assert _rows(fx, "select year_key, station_name, reporters_in_table, double_counted_t "
                     "from fct_double_count order by double_count_id") == [
        (2024, "Test Power Station", 2, 150_000),
        (2025, "Other Station", 1, 0),          # OMEGA is not in the corporate table
        (2025, "Test Power Station", 2, 50_000),
    ]


def test_fixture_safeguard_by_corporation(fx):
    got = _rows(fx, """select f.year_key, d.corporation_label, count(*), sum(covered_t), sum(shortfall_t),
                              sum(headroom_t)
                       from fct_safeguard_facility f join dim_corporation d using (corporation_key)
                       where in_scheme group by all order by all""")
    assert got == [
        # 2023-24: Alpha Mine (260 kt + 10 kt ACCUs issued - 200 kt = 70 kt short) and Beta Mine's new owner's
        # row (90 kt, 10 kt of headroom); Beta Mine's old owner (120 kt, 20 kt short) stays with BETA
        (2024, "(Safeguard emitter not linked to a corporation)", 2, 1_250_000, 50_000, 100_000),
        (2024, "ALPHA LIMITED", 2, 350_000, 70_000, 10_000),
        (2024, "BETA HOLDINGS PTY LTD", 1, 120_000, 20_000, 0),
        (2025, "(Safeguard emitter not linked to a corporation)", 3, 1_470_000, 0, 40_000),
        (2025, "ALPHA LIMITED", 1, 270_000, 90_000, 0),
    ]
    # Beta Mine is one site and one facility, with two rows
    assert _rows(fx, """select count(*), count(distinct facility_key), count(distinct site_key)
                        from fct_safeguard_facility where facility_name = 'Beta Mine'""") == [(2, 1, 1)]


def test_fixture_sites(fx):
    assert _rows(fx, "select site_name, sector, state, status, years_in_scheme from dim_safeguard_site "
                     "order by site_name") == [
        ("Alpha Mine", "Coal mining", "QLD", "continuing", 2),
        ("Beta Mine", "Metal ore mining", "WA", "left: not in the table", 1),
        ("Delta Smelter – Small", "Metals manufacturing", "NSW", "outside the scheme", 0),
        ("Epsilon Plant", "Fuels, chemicals and fertiliser", "QLD", "left: fell below threshold", 1),
        ("Eta Air National Transport Facility", "Transport", "National", "entered: new to the table", 1),
        # a site carries the name it was first published under; the renamed name is in names_published
        ("Gamma Gas Plant", "Oil and gas extraction", "WA", "continuing", 2),
        ("Zeta Works", "Food, paper and other manufacturing", "QLD", "entered: new to the table", 1),
    ]
    assert _rows(fx, "select names_published from dim_safeguard_site where site_name = 'Gamma Gas Plant'") == [
        ("Gamma Gas Plant; Gamma Gas Plant - Train 1",)]


# ---------------------------------------------------------------- planted errors

MUTATIONS = [
    ("delete from fct_corporate_year where corporate_row_id = (select min(corporate_row_id) from fct_corporate_year)",
     "fct_corporate_year rows"),
    ("update fct_corporate_year set scope1_t = scope1_t + 1 "
     "where corporate_row_id = (select min(corporate_row_id) from fct_corporate_year)",
     "scope1_t by year and table"),
    ("update fct_corporate_year set corporation_key = 9999 "
     "where corporate_row_id = (select min(corporate_row_id) from fct_corporate_year)",
     "fct_corporate_year rows with no dim_corporation"),
    # ALPHA's 2024-25 row moved into 2023-24: two rows in one year
    ("update fct_corporate_year set year_key = 2024 where published_name = 'ALPHA LIMITED'",
     "corporations with two rows in a year"),
    ("insert into dim_year select * from dim_year where year_key = 2025", "dim_year: duplicate"),
    ("update dim_corporation set corporation_label = 'ALPHA LIMITED' where corporation_label = 'GAMMA LIMITED'",
     "duplicate corporation_label"),
    ("update fct_double_count set double_counted_t = double_counted_t + 1 where year_key = 2025",
     "double counted by year"),
    ("update fct_safeguard_facility set shortfall_t = shortfall_t + 1 where facility_name = 'Alpha Mine'",
     "shortfall - headroom = gap"),
    ("update fct_safeguard_facility set covered_t = covered_t * 2 where facility_name = 'Zeta Works'",
     "Safeguard covered_t by year and scheme"),
    ("update fct_safeguard_facility set corporation_key = -1 where facility_name = 'Alpha Mine'",
     "linked Safeguard rows that lost their corporation"),
    ("update fct_safeguard_facility set corporation_key = 2 where facility_name = 'Zeta Works'",
     "unlinked Safeguard rows given a corporation"),
    # GAMMA LIMITED (2023-24 only) given Alpha Mine's 2024-25 row
    ("update fct_safeguard_facility set corporation_key = "
     "(select corporation_key from dim_corporation where corporation_label = 'GAMMA LIMITED') "
     "where facility_name = 'Alpha Mine' and year_key = 2025",
     "not in that year's table"),
    ("update fct_safeguard_facility set site_key = 99 where facility_name = 'Zeta Works'",
     "fct_safeguard_facility rows with no dim_safeguard_site"),
    ("update dim_year set part2_role = null", "Part 2 years"),
]


@pytest.mark.parametrize("sql, message", MUTATIONS, ids=[m[1] for m in MUTATIONS])
def test_check_catches_planted_errors(fixture_dirs, sql, message):
    con = star.build(fixture_dirs["db"], latest_year="2024-25")
    try:
        con.execute(sql)
        with pytest.raises(star.StarError, match=message.replace("(", r"\(").replace(")", r"\)")):
            star.check(con)
    finally:
        con.close()


def test_export_round_trip(fx, tmp_path):
    tables = star.export(fx, tmp_path)
    assert set(tables) == {t for t, _ in star.TABLES}
    assert tables["fct_corporate_year"]["rows"] == 8
    with duckdb.connect() as c:
        back = c.execute(f"select corporation_key, corporation_label from "
                         f"read_parquet('{tmp_path / 'dim_corporation.parquet'}')").fetchall()
    assert back[0] == (-1, "(Safeguard emitter not linked to a corporation)")   # written in key order
    assert len(back) == 7


# ---------------------------------------------------------------- real data

@pytest.fixture(scope="module")
def real(tmp_path_factory):
    db = build.build(tmp_path_factory.mktemp("real4") / "nger.duckdb")
    con = star.build(db)
    yield db, con
    con.close()


def test_real_corporate_totals_match_part1(real):
    _, con = real
    got = con.execute("""
        select y.year_label as year,
               count(*) filter (where reporter_type = 'Controlling corporation') as corporations,
               count(*) filter (where reporter_type = 'RTC holder') as rtc_holders,
               sum(scope1_t) filter (where reporter_type = 'Controlling corporation') / 1e6 as corp_scope1_mt,
               sum(scope2_t) filter (where reporter_type = 'Controlling corporation') / 1e6 as corp_scope2_mt
        from fct_corporate_year join dim_year y using (year_key) group by all order by 1""").df()
    want = pd.read_csv(RESULTS / "year_summary.csv")[got.columns.tolist()]
    pd.testing.assert_frame_equal(got.round(6), want, check_dtype=False)


def test_real_size_bands_match_part1(real):
    _, con = real
    got = con.execute("""
        select latest_size_band_sort as band, latest_size_band as size, count(*) as corporations,
               round(sum(f.scope1_t) / 1e6, 1) as scope1_mt
        from dim_corporation d join fct_corporate_year f using (corporation_key)
        join dim_year y using (year_key)
        where y.part2_role = 'latest' and d.latest_size_band is not null
        group by all order by 1""").df()
    want = pd.read_csv(RESULTS / "size_bands.csv")[got.columns.tolist()]
    pd.testing.assert_frame_equal(got, want, check_dtype=False)


def test_real_part2_groups(real):
    _, con = real
    cp = pd.read_csv(RESULTS / "change_period.csv").iloc[0]
    groups = dict(_rows(con, "select part2_group, count(*) from dim_corporation "
                             "where part2_group is not null group by 1"))
    assert (groups["in both years"], groups["entered"], groups["left"]) == (cp["continuing"], cp["entered"],
                                                                             cp["left"])
    assert _rows(con, "select year_label from dim_year where part2_role = 'start'")[0][0] == cp["from_year"]
    # the same corporations, from the fact table: the continuing corporations' start-year total
    start = _rows(con, """select sum(f.scope1_t) / 1e6 from fct_corporate_year f
                          join dim_corporation d using (corporation_key) join dim_year y using (year_key)
                          where d.part2_group = 'in both years' and y.part2_role = 'start'""")[0][0]
    assert start == pytest.approx(cp["continuing_from_mt"], abs=1e-6)


def test_real_double_counts_match_part2(real):
    _, con = real
    got = con.execute("""select y.year_label as year, sum(double_counted_t) / 1e6 as double_counted_mt
                         from fct_double_count join dim_year y using (year_key) group by all order by 1""").df()
    want = pd.read_csv(RESULTS / "dedup_by_year.csv")
    want = want.loc[want["double_counted_mt"] > 0, ["year", "double_counted_mt"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(got.round(6), want, check_dtype=False)


def test_real_safeguard_scheme_matches_part3(real):
    _, con = real
    got = con.execute("""
        select y.year_label as year,
               count(distinct facility_key) as facilities, count(*) as rows,
               round(sum(covered_t) / 1e6, 2) as covered_mt, round(sum(baseline_t) / 1e6, 2) as baseline_mt,
               round(sum(gap_t) / 1e6, 2) as net_gap_mt,
               count(distinct facility_key) filter (where gap_t > 0) as above,
               round(sum(shortfall_t) / 1e6, 2) as shortfall_mt, round(sum(headroom_t) / 1e6, 2) as headroom_mt,
               round(sum(units_surrendered_t) / 1e6, 2) as units_surrendered_m,
               round(sum(smcs_issued_t) / 1e6, 2) as smcs_issued_m
        from fct_safeguard_facility join dim_year y using (year_key)
        where in_scheme group by all order by 1""").df()
    want = pd.read_csv(RESULTS / "safeguard_scheme.csv")[got.columns.tolist()]
    pd.testing.assert_frame_equal(got, want, check_dtype=False)


def test_real_safeguard_corporations_match_part3(real):
    _, con = real
    got = con.execute("""
        select y.year_label as year, d.corporation_id as entity_id,
               count(distinct f.facility_key) as facilities,
               round(sum(covered_t) / 1e6, 3) as covered_mt, round(sum(shortfall_t) / 1e6, 3) as shortfall_mt,
               round(sum(headroom_t) / 1e6, 3) as headroom_mt
        from fct_safeguard_facility f join dim_corporation d using (corporation_key) join dim_year y using (year_key)
        where in_scheme and corporation_key <> -1 group by all order by 1, 2""").df()
    want = (pd.read_csv(RESULTS / "safeguard_corporations.csv", dtype={"entity_id": str})
            [got.columns.tolist()].sort_values(["year", "entity_id"]).reset_index(drop=True))
    pd.testing.assert_frame_equal(got, want, check_dtype=False)


def test_real_sites_match_part3(real):
    _, con = real
    got = dict(_rows(con, "select status, count(*) from dim_safeguard_site group by 1"))
    want = pd.read_csv(RESULTS / "safeguard_sites.csv")["status"].value_counts().to_dict()
    assert got == want


def test_committed_powerbi_files_regenerate_exactly(real, tmp_path):
    db, _ = real
    manifest = export_powerbi.export(tmp_path, db)
    assert manifest == json.loads((POWERBI / "MANIFEST.json").read_text())
    for table, _ in star.TABLES:
        assert (tmp_path / f"{table}.parquet").read_bytes() == (POWERBI / f"{table}.parquet").read_bytes(), table


def test_real_renamed_corporations_carry_their_latest_name(real):
    """Part 2 lists every corporation published under more than one cleaned name since 2013-14 (Caltex -> Ampol
    and so on). The star counts cleaned names over all years, so it finds at least as many for each."""
    _, con = real
    renamed = pd.read_csv(RESULTS / "renamed_entities.csv", dtype={"entity_id": str})
    got = con.execute("""select corporation_id as entity_id, corporation_label, names_used, last_year as star_last_year
                         from dim_corporation where reporter_type = 'Controlling corporation'""").df()
    merged = renamed.merge(got, on="entity_id", how="left")
    assert len(merged) == len(renamed) > 100
    assert (merged["corporation_label"] == merged["latest_name"]).all()
    assert (merged["star_last_year"] == merged["last_year"]).all()
    assert (merged["names_used"] >= merged["names"]).all()
    assert merged.loc[merged["latest_name"] == "AMPOL LIMITED", "names_used"].item() >= 2
