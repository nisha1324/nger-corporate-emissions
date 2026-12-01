"""Part 3, sectors and the Safeguard Mechanism: run the Safeguard queries against the DuckDB database.

The Safeguard Mechanism covers every facility with more than 100,000 t CO2-e of covered scope 1 a
year. Each has a baseline that falls each year (by 4.9% for most). A facility above its baseline
must surrender carbon units (ACCUs or SMCs) for the difference; a facility below it can be issued
SMCs. The tables cover 2023-24 and 2024-25, the two years since the 2023 reform.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from nger import source

SQL_DIR = source.ROOT / "sql"
SG_YEARS = sorted({spec["year"] for spec in source.SG_FILES.values()})

QUERIES = {
    "safeguard_reconcile": "safeguard_reconcile.sql",
    "safeguard_scheme": "safeguard_scheme.sql",
    "safeguard_sectors": "safeguard_sectors.sql",
    "safeguard_sector_change": "safeguard_sector_change.sql",
    "safeguard_industries": "safeguard_industries.sql",
    "safeguard_top_shortfall": "safeguard_top_shortfall.sql",
}


def connect(db_path: Path = source.DB_PATH, latest_year: str | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path), read_only=True)
    con.execute("SET enable_progress_bar = false")
    latest = latest_year or con.execute("SELECT max(year) FROM safeguard").fetchone()[0]
    con.execute("SET VARIABLE sg_latest_year = ?", [latest])
    return con


def run_all(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    return {name: con.execute((SQL_DIR / f).read_text()).df() for name, f in QUERIES.items()}


def corporate_scope1_mt(con: duckdb.DuckDBPyConnection, year: str) -> float:
    """Published scope 1 of controlling corporations that year (Part 1's headline total)."""
    return con.execute("""SELECT sum(scope1_t) / 1e6 FROM filings WHERE "table" = 'corp' AND year = ?""",
                       [year]).fetchone()[0]


def headline(out: dict[str, pd.DataFrame], corp_scope1_latest_mt: float) -> dict:
    """Single figures quoted in the report and README, all read from the results."""
    sch = out["safeguard_scheme"].set_index("year")
    first, latest = sch.index[0], sch.index[-1]
    a, b = sch.loc[first], sch.loc[latest]
    sec = out["safeguard_sectors"]
    sl = sec[sec["year"] == latest].set_index("sector")
    ch = out["safeguard_sector_change"].set_index("sector")
    rec = out["safeguard_reconcile"]
    top = out["safeguard_top_shortfall"]
    biggest_short = sl["shortfall_mt"].idxmax()
    faster = ch[ch["baseline_change_pct"] < ch["covered_change_pct"]]
    return {
        "first_year": first, "latest_year": latest,
        "reconcile_checked": len(rec), "reconcile_matched": int(rec["matches"].sum()),
        "reconcile_mismatches": rec.loc[~rec["matches"], ["year", "metric"]].values.tolist(),
        "facilities_first": int(a["facilities"]), "facilities_latest": int(b["facilities"]),
        "covered_first_mt": a["covered_mt"], "covered_latest_mt": b["covered_mt"],
        "covered_change_pct": 100 * (b["covered_mt"] / a["covered_mt"] - 1),
        "baseline_first_mt": a["baseline_mt"], "baseline_latest_mt": b["baseline_mt"],
        "baseline_change_pct": 100 * (b["baseline_mt"] / a["baseline_mt"] - 1),
        "gap_first_mt": a["net_gap_mt"], "gap_latest_mt": b["net_gap_mt"],
        "above_first": int(a["above"]), "above_latest": int(b["above"]),
        "above_first_pct": 100 * a["above"] / a["facilities"],
        "above_latest_pct": 100 * b["above"] / (b["facilities"] - b["no_baseline"]),
        "shortfall_first_mt": a["shortfall_mt"], "shortfall_latest_mt": b["shortfall_mt"],
        "shortfall_change_pct": 100 * (b["shortfall_mt"] / a["shortfall_mt"] - 1),
        "headroom_first_mt": a["headroom_mt"], "headroom_latest_mt": b["headroom_mt"],
        "units_first_m": a["units_surrendered_m"], "units_latest_m": b["units_surrendered_m"],
        "accu_share_first_pct": a["accu_share_pct"], "accu_share_latest_pct": b["accu_share_pct"],
        "smcs_issued_first_m": a["smcs_issued_m"], "smcs_issued_latest_m": b["smcs_issued_m"],
        "smcs_surrendered_first_m": a["smcs_surrendered_m"], "smcs_surrendered_latest_m": b["smcs_surrendered_m"],
        "still_above_latest": int(b["still_above"]), "still_above_latest_mt": b["still_above_mt"],
        "mymp_latest": int(b["mymp"]),
        "corp_scope1_latest_mt": corp_scope1_latest_mt,
        "safeguard_share_of_corp_pct": 100 * b["covered_mt"] / corp_scope1_latest_mt,
        "sectors": len(sl),
        "biggest_sector": sl["covered_mt"].idxmax(), "biggest_sector_mt": sl["covered_mt"].max(),
        "biggest_sector_shortfall_mt": sl.loc[sl["covered_mt"].idxmax(), "shortfall_mt"],
        "biggest_sector_headroom_mt": sl.loc[sl["covered_mt"].idxmax(), "headroom_mt"],
        "biggest_smc_sector": sl["smcs_issued_m"].idxmax(),
        "biggest_short_sector": biggest_short,
        "biggest_short_sector_mt": sl.loc[biggest_short, "shortfall_mt"],
        "biggest_short_sector_share_pct": 100 * sl.loc[biggest_short, "shortfall_mt"] / b["shortfall_mt"],
        "biggest_short_sector_methane_pct": sl.loc[biggest_short, "methane_pct"],
        "biggest_short_sector_gap_share_pct": 100 * sl.loc[biggest_short, "net_gap_mt"] / b["net_gap_mt"],
        "sectors_baseline_fell_faster": len(faster),
        "sectors_net_short_latest": int((sl["net_gap_mt"] > 0).sum()),
        "top10_shortfall_share_pct": 100 * top["shortfall_mt"].head(10).sum() / top["shortfall_mt"].sum(),
    }
