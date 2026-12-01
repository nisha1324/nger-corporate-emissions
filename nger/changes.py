"""Part 2, who is cutting: run the change queries against the DuckDB database.

Years are compared from 2013-14, the first year the corporation table has identifiers, so a
renamed corporation is followed instead of looking like one company leaving and another
joining. The period compared in detail runs from the recent peak in published scope 1
(found in Part 1: the highest year since 2013-14) to the latest year.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from nger import source
from nger.profile import FIRST_ID_YEAR

SQL_DIR = source.ROOT / "sql"

QUERIES = {
    "change_by_year": "change_by_year.sql",
    "change_period": "change_period.sql",
    "movers": "movers.sql",
    "entries_exits": "entries_exits.sql",
    "intensity": "intensity.sql",
    "double_counted": "double_counted.sql",
    "split_stations": "split_stations.sql",
    "dedup_by_year": "dedup_by_year.sql",
    "period_stations": "period_stations.sql",
    "dedup_period": "dedup_period.sql",
}


def peak_year(con: duckdb.DuckDBPyConnection, since: str = FIRST_ID_YEAR) -> str:
    """The year with the highest published corporate scope 1 from `since` on (Part 1's recent peak)."""
    return con.execute("""SELECT year FROM filings WHERE "table" = 'corp' AND year >= ?
                          GROUP BY year ORDER BY sum(scope1_t) DESC, year LIMIT 1""", [since]).fetchone()[0]


def first_net_year(con: duckdb.DuckDBPyConnection) -> str:
    return con.execute("""SELECT min(year) FROM filings
                          WHERE "table" = 'corp' AND energy_measure = 'net energy consumed'""").fetchone()[0]


def connect(db_path: Path = source.DB_PATH, latest_year: str = source.LATEST_YEAR,
            start_year: str | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path), read_only=True)
    con.execute("SET enable_progress_bar = false")
    con.execute("SET VARIABLE first_year = ?", [FIRST_ID_YEAR])
    con.execute("SET VARIABLE latest_year = ?", [latest_year])
    con.execute("SET VARIABLE start_year = ?", [start_year or peak_year(con)])
    con.execute("SET VARIABLE first_net_year = ?", [first_net_year(con)])
    return con


def run_all(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    out = {name: con.execute((SQL_DIR / f).read_text()).df() for name, f in QUERIES.items()}
    out["suspect_ids"] = con.execute("SELECT * FROM suspect_ids ORDER BY year, name").df()
    return out


def headline(out: dict[str, pd.DataFrame], links: dict, renames: pd.DataFrame) -> dict:
    """Single figures quoted in the report and README, all read from the results."""
    p = out["change_period"].iloc[0]
    by = out["change_by_year"]
    mv = out["movers"].assign(shared_facility=out["movers"]["shared_facility_start"].fillna(
        out["movers"]["shared_facility_latest"]))
    cuts = mv[mv["change_mt"] < 0].sort_values("change_mt")
    rises = mv[mv["change_mt"] > 0].sort_values("change_mt", ascending=False)
    gross_cut = -cuts["change_mt"].sum()
    top = lambda k: 100 * -cuts["change_mt"].head(k).sum() / gross_cut  # noqa: E731
    n_half = int((-cuts["change_mt"].cumsum() < gross_cut / 2).sum() + 1)   # fewest cutters for half
    inten = out["intensity"].set_index("year")
    first, last, start = inten.index[0], inten.index[-1], p["from_year"]
    top10 = cuts.head(10)
    in_step = top10[(top10["intensity_change_pct"].abs() < 10)]
    neg = (by["continuing_change_mt"] < 0).tolist()
    run_from = len(neg) - next((i for i, v in enumerate(reversed(neg)) if not v), len(neg))
    ee = out["entries_exits"]
    return {
        **{f"links_{k}": v for k, v in links.items()},
        "renamed_entities": len(renames),
        "start_year": p["from_year"], "latest_year": p["to_year"],
        "from_mt": p["from_mt"], "to_mt": p["to_mt"], "change_mt": p["change_mt"],
        "change_pct": 100 * p["change_mt"] / p["from_mt"],
        "continuing": int(p["continuing"]), "cut": int(p["cut"]), "rose": int(p["rose"]),
        "unchanged": int(p["unchanged"]),
        "continuing_change_mt": p["continuing_change_mt"],
        "continuing_cuts_mt": p["continuing_cuts_mt"], "continuing_rises_mt": p["continuing_rises_mt"],
        "continuing_share_of_change_pct": 100 * p["continuing_change_mt"] / p["change_mt"],
        "continuing_change_pct": 100 * p["continuing_change_mt"] / p["continuing_from_mt"],
        "entered": int(p["entered"]), "entered_mt": p["entered_mt"],
        "left": int(p["left"]), "left_mt": p["left_mt"],
        "turnover_net_mt": p["entered_mt"] + p["left_mt"],
        "top5_cut_share": top(5), "top10_cut_share": top(10), "cutters_for_half": n_half,
        "biggest_cutter": cuts.iloc[0]["name"], "biggest_cut_mt": cuts.iloc[0]["change_mt"],
        "biggest_riser": rises.iloc[0]["name"], "biggest_rise_mt": rises.iloc[0]["change_mt"],
        "years_continuing_fell": int((by["continuing_change_mt"] < 0).sum()),
        "year_pairs": len(by),
        "intensity_first_year": first, "intensity_last_year": last,
        "intensity_first": inten.loc[first, "scope1_kt_per_pj"], "intensity_last": inten.loc[last, "scope1_kt_per_pj"],
        "energy_change_pct": 100 * (inten.loc[last, "net_energy_pj"] / inten.loc[first, "net_energy_pj"] - 1),
        "intensity_change_pct": 100 * (inten.loc[last, "scope1_kt_per_pj"] / inten.loc[first, "scope1_kt_per_pj"] - 1),
        "period_energy_change_pct": 100 * (inten.loc[last, "net_energy_pj"] / inten.loc[start, "net_energy_pj"] - 1),
        "period_intensity_change_pct": 100 * (inten.loc[last, "scope1_kt_per_pj"] / inten.loc[start, "scope1_kt_per_pj"] - 1),
        "period_intensity_start": inten.loc[start, "scope1_kt_per_pj"],
        "top10_in_step": len(in_step),
        "continuing_cut_every_pair_from": f"{by['from_year'].iloc[run_from]} to {by['to_year'].iloc[run_from]}",
        "top10_not_in_step": top10.loc[~top10.index.isin(in_step.index), "name"].tolist(),
        "shared_movers": cuts[cuts["shared_facility"].notna()]["name"].tolist(),
        "shared_dropped": cuts[cuts["shared_facility_start"].notna() & cuts["shared_facility_latest"].isna()]["name"].tolist(),
        "shared_facilities_starred": sorted(set(mv["shared_facility"].dropna().str.split(", ").sum())),
        "shared_entrants": ee[(ee["direction"] == "entered") & ee["shared_facility"].notna()]["name"].tolist(),
        "shared_entrants_mt": ee[(ee["direction"] == "entered") & ee["shared_facility"].notna()]["scope1_mt"].sum(),
        "intensity_max_year": inten["scope1_kt_per_pj"].idxmax(), "intensity_max": inten["scope1_kt_per_pj"].max(),
    }


def dedup_headline(out: dict[str, pd.DataFrame], h: dict) -> dict:
    """Figures for the 'counting each power station once' section, all read from the results."""
    dy = out["dedup_by_year"]
    dc = out["double_counted"]
    dp = out["dedup_period"].iloc[0]
    ps = out["period_stations"]
    mv = out["movers"]
    counted = dc[dc["double_counted_mt"] > 0]
    cov = dy.dropna(subset=["cer_scope1_mt"])
    cuts = mv[mv["change_excl_shared_mt"] < 0].sort_values("change_excl_shared_mt", ignore_index=True)
    gross = -cuts["change_excl_shared_mt"].sum()
    top = lambda k: 100 * -cuts["change_excl_shared_mt"].head(k).sum() / gross  # noqa: E731
    n_half = int((-cuts["change_excl_shared_mt"].cumsum() < gross / 2).sum() + 1)
    rank = {n: i + 1 for i, n in enumerate(cuts["name"])}
    shared_movers = mv[(mv["shared_scope1_start_mt"] != 0) | (mv["shared_scope1_latest_mt"] != 0)]
    peak_once = dy.loc[dy["corp_scope1_once_mt"].idxmax(), "year"]
    years_by_station = {f: sorted(g["year"]) for f, g in counted.groupby("facility")}
    split = out["split_stations"]
    no_table = dc[(dc["reporters_in_table"] < dc["reporters"])]
    return {
        "gen_first_year": dy["year"].iloc[0], "gen_years": len(dy),
        "dc_station_years": len(counted), "dc_stations": sorted(counted["facility"].unique()),
        "dc_years_by_station": years_by_station,
        "dc_years_none": sorted(set(dy["year"]) - set(counted["year"])),
        "dc_max_mt": counted.groupby("year")["double_counted_mt"].sum().max(),
        "dc_max_year": counted.groupby("year")["double_counted_mt"].sum().idxmax(),
        "dup_not_counted": no_table[["year", "facility", "reporters_not_in_table", "scope1_mt"]].to_dict("records"),
        "split_station_years": len(split), "split_years": split["year"].nunique(),
        "published_cov_min": cov["published_covered_pct"].min(), "published_cov_max": cov["published_covered_pct"].max(),
        "once_cov_min": cov["once_covered_pct"].min(), "once_cov_max": cov["once_covered_pct"].max(),
        "published_over_100": int((cov["published_covered_pct"] > 100).sum()),
        "once_over_100": int((cov["once_covered_pct"] > 100).sum()),
        "cov_years": len(cov), "cov_first_year": cov["year"].iloc[0],
        "peak_once_year": peak_once,
        "from_once_mt": dp["from_once_mt"], "to_once_mt": dp["to_once_mt"],
        "change_once_mt": dp["change_once_mt"], "change_once_pct": 100 * dp["change_once_mt"] / dp["from_once_mt"],
        "dc_start_mt": dp["double_counted_start_mt"], "dc_latest_mt": dp["double_counted_latest_mt"],
        "once_continuing_mt": dp["continuing_change_mt"], "once_cuts_mt": dp["continuing_cuts_mt"],
        "once_rises_mt": dp["continuing_rises_mt"], "once_entered_mt": dp["entered_mt"], "once_left_mt": dp["left_mt"],
        "once_turnover_net_mt": dp["entered_mt"] + dp["left_mt"],
        "once_stations_mt": dp["stations_change_mt"],
        "once_continuing_and_stations_mt": dp["continuing_change_mt"] + dp["stations_change_mt"],
        "once_continuing_and_stations_share_pct": 100 * (dp["continuing_change_mt"] + dp["stations_change_mt"])
                                                  / dp["change_once_mt"],
        "once_cut": int(dp["cut"]), "once_rose": int(dp["rose"]),
        "period_stations": ps.to_dict("records"),
        "once_top5_share": top(5), "once_cutters_for_half": n_half,
        "once_top5": cuts["name"].head(5).tolist(),
        "shared_movers": shared_movers[["name", "change_mt", "change_excl_shared_mt",
                                        "shared_scope1_start_mt", "shared_scope1_latest_mt"]].to_dict("records"),
        "shared_mover_ranks": {n: rank.get(n) for n in shared_movers["name"]},
        "published_top5_share": h["top5_cut_share"], "published_cutters_for_half": h["cutters_for_half"],
        "published_rank_genuity": int(mv.sort_values("change_mt", ignore_index=True)["name"].tolist()
                                      .index("GENUITY PTY LTD") + 1),
    }
