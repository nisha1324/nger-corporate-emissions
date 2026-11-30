"""Part 1 profile: run the profile queries against the DuckDB database and return DataFrames."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from nger import load, source

SQL_DIR = source.ROOT / "sql"
TOP_N = 15
FIRST_ID_YEAR = "2013-14"     # first year the corporation table has an ABN / identifier column

# Output name -> SQL file.
QUERIES = {
    "year_summary": "year_summary.sql",
    "coverage": "coverage.sql",
    "concentration": "concentration.sql",
    "concentration_curve": "concentration_curve.sql",
    "top_emitters": "top_emitters.sql",
    "size_bands": "size_bands.sql",
    "scope_mix": "scope_mix.sql",
    "identifiers": "identifiers.sql",
    "quality_checks": "quality_checks.sql",
}


def connect(db_path: Path = source.DB_PATH, latest_year: str = source.LATEST_YEAR,
            top_n: int = TOP_N) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path), read_only=True)
    con.execute("SET enable_progress_bar = false")
    con.execute("SET VARIABLE latest_year = ?", [latest_year])
    con.execute("SET VARIABLE top_n = ?", [top_n])
    return con


def run_all(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    out = {name: con.execute((SQL_DIR / f).read_text()).df() for name, f in QUERIES.items()}
    qc = out["quality_checks"]
    qc["expected"] = qc["expected"].astype("Int64")
    qc["status"] = ["info" if pd.isna(e) else ("pass" if f == e else "note")
                    for f, e in zip(qc["found"], qc["expected"])]
    return out


def partners_missing(con: duckdb.DuckDBPyConnection, year: str, note_names: str) -> list[str]:
    """Corporations named in a shared-facility note that are not in that year's corporation table."""
    present = {r[0] for r in con.execute(
        "SELECT name_key FROM filings WHERE \"table\" = 'corp' AND year = ?", [year]).fetchall()}
    names = [x.strip() for x in note_names.rstrip(",").split(" and ") if x.strip()]
    return [x for x in names if load.name_key(x) not in present]


def named_rows(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    """The individual rows behind the quality checks that are not 'pass', for the report."""
    q = lambda s: con.execute(s).df()  # noqa: E731
    out = {
        "no_figures": q("SELECT year, name, status FROM filings WHERE status <> 'reported' ORDER BY year"),
        "blank_figures": q("""SELECT year, name,
                                  concat_ws(', ', CASE WHEN scope1_t IS NULL THEN 'scope 1' END,
                                                  CASE WHEN scope2_t IS NULL THEN 'scope 2' END,
                                                  CASE WHEN energy_gj IS NULL THEN 'energy' END) AS blank
                              FROM filings WHERE status = 'reported'
                                AND (scope1_t IS NULL OR scope2_t IS NULL OR energy_gj IS NULL)
                              ORDER BY year, name"""),
        "bad_check_digit": q("""SELECT b.year, b.name, b.id_type, b.id_raw,
                                       (SELECT string_agg(DISTINCT o.id_number, ', ') FROM filings o
                                        WHERE o.name_key = b.name_key AND o.id_valid) AS valid_id_other_years
                                FROM filings b WHERE b.id_valid = false ORDER BY b.year"""),
        "shared_facility": q("""SELECT year,
                                       coalesce(nullif(regexp_extract(note, 'same data for the (.+?) in their', 1), ''),
                                                'not named') AS facility,
                                       string_agg(name, ' and ' ORDER BY name) AS corporations
                                FROM filings
                                WHERE note ILIKE '%same data%' OR note ILIKE '%appearing twice%'
                                GROUP BY ALL
                                ORDER BY year, facility"""),
    }
    notes = q("""SELECT DISTINCT year,
                        regexp_extract(note, 'same data for the (.+?) in their', 1) AS facility,
                        regexp_extract(note, 'multiple times\\.\\s*(.+?),? have each included', 1) AS named
                 FROM filings WHERE note ILIKE '%same data%'""")
    named = notes[notes["named"] != ""].groupby(["year", "facility"])["named"].apply(list).to_dict()
    sf = out["shared_facility"]
    sf["missing"] = [sorted({m for nm in named.get((y, f), []) for m in partners_missing(con, y, nm)})
                     for y, f in zip(sf["year"], sf["facility"])]
    return out


def headline(out: dict[str, pd.DataFrame]) -> dict:
    """Single figures quoted in the report and README, all read from the query results."""
    ys = out["year_summary"].set_index("year")
    latest = source.LATEST_YEAR
    s1 = ys["corp_scope1_mt"]
    # The recent peak: the highest year since identifiers start (2013-14), and the low before it
    # (from 2010-11, once the corporation count had settled at about 400).
    peak_year = s1.loc[FIRST_ID_YEAR:].idxmax()
    low_year = s1.loc["2010-11":peak_year].idxmin()
    after_peak = s1.loc[peak_year:]
    cov = out["coverage"]
    conc = out["concentration"].set_index("year").loc[latest]
    mix = out["scope_mix"].set_index("grp")
    s2_groups = [g for g in (3, 4) if g in mix.index]      # mostly scope 2, scope 2 only
    first_net = ys.index[ys["energy_measure"] == "net energy consumed"][0]
    return {
        "years": len(ys), "first_year": ys.index[0], "latest_year": latest,
        "rows": int(ys["corporations"].sum() + ys["rtc_holders"].sum()),
        "corporations_latest": int(ys.loc[latest, "corporations"]),
        "corporations_min_2010": int(ys.loc["2010-11":, "corporations"].min()),
        "corporations_max_2010": int(ys.loc["2010-11":, "corporations"].max()),
        "corporations_first": int(ys["corporations"].iloc[0]),
        "scope1_latest": s1.loc[latest], "scope2_latest": ys.loc[latest, "corp_scope2_mt"],
        "scope1_first": s1.iloc[0], "scope1_max_year": s1.idxmax(), "scope1_max": s1.max(),
        "scope1_low_year": low_year, "scope1_low": s1.loc[low_year],
        "peak_year": peak_year, "scope1_peak": s1.loc[peak_year],
        "falls_every_year_since_peak": bool((after_peak.diff().dropna() < 0).all()),
        "scope1_change_since_peak_pct": 100 * (s1.loc[latest] / s1.loc[peak_year] - 1),
        "scope2_peak_year": peak_year, "scope2_at_peak": ys.loc[peak_year, "corp_scope2_mt"],
        "scope2_change_since_peak_pct": 100 * (ys.loc[latest, "corp_scope2_mt"] / ys.loc[peak_year, "corp_scope2_mt"] - 1),
        "rtc_scope1_max": ys["rtc_scope1_mt"].max(),
        "coverage_scope1_min": cov["scope1_covered_pct"].min(), "coverage_scope1_max": cov["scope1_covered_pct"].max(),
        "coverage_scope2_min": cov["scope2_covered_pct"].min(), "coverage_scope2_max": cov["scope2_covered_pct"].max(),
        "coverage_first_year": cov["year"].iloc[0],
        "top10_share": conc["top10_share_pct"], "top20_share": conc["top20_share_pct"],
        "for_half": int(conc["corporations_for_half"]), "for_80": int(conc["corporations_for_80pct"]),
        "top10_min": out["concentration"]["top10_share_pct"].min(),
        "top10_max": out["concentration"]["top10_share_pct"].max(),
        "mostly_scope2": int(mix.loc[s2_groups, "corporations"].sum()),
        "mostly_scope2_s1_pct": mix.loc[s2_groups, "scope1_pct"].sum(),
        "mostly_scope2_s2_pct": mix.loc[s2_groups, "scope2_pct"].sum(),
        "energy_first_net_year": first_net,
    }
