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
    "safeguard_sites": "safeguard_sites.sql",
    "safeguard_sector_bridge": "safeguard_sector_bridge.sql",
    "safeguard_states": "safeguard_states.sql",
    "safeguard_owner_match": "safeguard_owner_match.sql",
    "safeguard_corporations": "safeguard_corporations.sql",
    "safeguard_corp_exposure": "safeguard_corp_exposure.sql",
    "safeguard_unlinked": "safeguard_unlinked.sql",
}
TOP_CORPS = 10          # "the 10 biggest corporations" in the owner section
LOW_SHARE_PCT = 5       # a large emitter with under this share of its scope 1 in the Safeguard
HIGH_SHARE_PCT = 80     # ... and with at least this share
POWER_SHARE_PCT = 95    # a corporation with at least this share of its scope 1 at power stations


def connect(db_path: Path = source.DB_PATH, latest_year: str | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path), read_only=True)
    con.execute("SET enable_progress_bar = false")
    latest = latest_year or con.execute("SELECT max(year) FROM safeguard").fetchone()[0]
    con.execute("SET VARIABLE sg_latest_year = ?", [latest])
    return con


def run_all(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    return {name: con.execute((SQL_DIR / f).read_text()).df() for name, f in QUERIES.items()}


def site_links(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Every facility that joined an earlier year's site under another name: punctuation or a hand-checked link."""
    return con.execute("""
        SELECT s.year, s.facility, s.site_name AS linked_to, s.link_rule
        FROM safeguard_sites s
        WHERE s.link_rule IS NOT NULL AND s.link_rule <> 'same name'
        ORDER BY s.link_rule, s.site_name, s.facility""").df()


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
        **site_headline(out),
        **owner_headline(out, corp_scope1_latest_mt),
    }


def site_headline(out: dict[str, pd.DataFrame]) -> dict:
    """Figures from following the same facilities (sites) across the two years, and the state view."""
    br = out["safeguard_sector_bridge"].set_index("sector")
    a = br.loc["All sectors"]
    secs = br.drop(index="All sectors")
    sites = out["safeguard_sites"]
    fell = sites[sites["status"] == "left: fell below threshold"]
    rose = sites[sites["status"] == "entered: rose above threshold"]
    st = out["safeguard_states"]
    latest = st["year"].max()
    stl = st[st["year"] == latest].set_index("state")
    top_short_state = stl["shortfall_mt"].idxmax()
    turnover = a["entered_mt"] + a["left_mt"]
    gap_change = a["gap_latest_mt"] - a["gap_start_mt"]
    return {
        "sites": len(sites[sites["status"] != "outside the scheme"]),
        "same_sites": int(a["same_sites"]),
        "entered_new": int(a["entered_new"]), "entered_threshold": int(a["entered_threshold"]),
        "left_gone": int(a["left_gone"]), "left_threshold": int(a["left_threshold"]),
        "entered_sites": int(a["entered_new"] + a["entered_threshold"]),
        "left_sites": int(a["left_gone"] + a["left_threshold"]),
        "same_sites_cut": int(a["same_sites_cut"]), "same_sites_rose": int(a["same_sites_rose"]),
        "crossed_above": int(a["crossed_above"]), "crossed_below": int(a["crossed_below"]),
        "same_sites_change_mt": a["same_sites_change_mt"], "same_sites_change_pct": a["same_sites_change_pct"],
        "entered_mt": a["entered_mt"], "left_mt": a["left_mt"], "turnover_mt": turnover,
        "covered_change_mt": a["covered_latest_mt"] - a["covered_start_mt"],
        "left_share_of_fall_pct": 100 * a["left_mt"] / (a["covered_latest_mt"] - a["covered_start_mt"]),
        "baseline_effect_mt": a["baseline_effect_mt"], "emissions_effect_mt": a["emissions_effect_mt"],
        "other_same_site_mt": a["other_same_site_mt"],
        "gap_entered_mt": a["gap_entered_mt"], "gap_left_mt": a["gap_left_mt"],
        "gap_change_mt": gap_change,
        "baseline_effect_share_pct": 100 * a["baseline_effect_mt"] / gap_change,
        "accus_issued_effect_mt": a["emissions_effect_mt"] - a["same_sites_change_mt"],
        "fell_mt": -fell["covered_change_mt"].sum(), "fell_still_mt": fell["covered_latest_58b_mt"].sum(),
        "rose_from_58b_mt": rose["covered_start_58b_mt"].sum(),
        "coal_same_sites_pct": secs.loc["Coal mining", "same_sites_change_pct"],
        "coal_same_sites_mt": secs.loc["Coal mining", "same_sites_change_mt"],
        "oilgas_same_sites_pct": secs.loc["Oil and gas extraction", "same_sites_change_pct"],
        "oilgas_same_sites_mt": secs.loc["Oil and gas extraction", "same_sites_change_mt"],
        "sectors_same_sites_rose": int((secs["same_sites_change_mt"] > 0).sum()),
        "top_short_state": top_short_state,
        "top_short_state_share_pct": stl.loc[top_short_state, "shortfall_share_pct"],
        "top_short_state_mt": stl.loc[top_short_state, "shortfall_mt"],
        "top_short_state_covered_share_pct": stl.loc[top_short_state, "covered_share_pct"],
        "top_short_state_sector": stl.loc[top_short_state, "top_sector"],
        "top_covered_state": stl["covered_mt"].idxmax(),
        "top_covered_state_share_pct": stl["covered_share_pct"].max(),
    }


def owner_headline(out: dict[str, pd.DataFrame], corp_scope1_latest_mt: float) -> dict:
    """Figures from linking responsible emitters to controlling corporations (section 7)."""
    m = out["safeguard_owner_match"]
    linked = m[m["how"] != "not linked"].groupby("year")
    em_all = m.groupby("year")["emitters"].sum()
    cp = out["safeguard_corporations"]
    latest = cp["year"].max()
    cl = cp[cp["year"] == latest].sort_values("covered_mt", ascending=False)
    by_short = cl.sort_values("shortfall_mt", ascending=False)
    ex = out["safeguard_corp_exposure"]
    un = out["safeguard_unlinked"]
    unl = un[un["year"] == latest]
    hand = m[m["how"].str.startswith("hand-checked")].groupby("year")["emitters"].sum()
    return {
        "owner_linked_pct": (100 * linked["covered_mt"].sum() / m.groupby("year")["covered_mt"].sum()).dropna().to_dict(),
        "owner_linked_emitters": linked["emitters"].sum().to_dict(),
        "owner_emitters": em_all.to_dict(),
        "owner_hand_emitters": hand.to_dict(),
        "owner_corps_latest": len(cl),
        "owner_top_corp": cl.iloc[0]["corporation"], "owner_top_corp_mt": cl.iloc[0]["covered_mt"],
        "owner_top_corps_covered_pct": cl["covered_share_pct"].head(TOP_CORPS).sum(),
        "owner_top_corps_shortfall_pct": by_short["shortfall_share_pct"].head(TOP_CORPS).sum(),
        "owner_top_short_corp": by_short.iloc[0]["corporation"],
        "owner_top_short_corp_mt": by_short.iloc[0]["shortfall_mt"],
        "owner_corps_net_short": int((cl["net_gap_mt"] > 0).sum()),
        "owner_corps_short_covered_by_own_headroom": int(((cl["shortfall_mt"] > 0)
                                                          & (cl["net_gap_mt"] <= 0)).sum()),
        "owner_linked_share_of_corp_scope1_pct": 100 * cl["covered_mt"].sum() / corp_scope1_latest_mt,
        "owner_over_scope1": cp.loc[cp["covered_above_scope1"], ["year", "corporation"]].values.tolist(),
        "exposure_n": len(ex),
        "exposure_low": int((ex["share_in_safeguard_pct"] < LOW_SHARE_PCT).sum()),
        "exposure_high": int((ex["share_in_safeguard_pct"] >= HIGH_SHARE_PCT).sum()),
        "exposure_low_power": int(((ex["share_in_safeguard_pct"] < LOW_SHARE_PCT)
                                   & (ex["share_at_power_stations_pct"] >= POWER_SHARE_PCT)).sum()),
        "exposure_share_pct": 100 * ex["safeguard_covered_mt"].sum() / ex["scope1_mt"].sum(),
        "exposure_scope1_mt": ex["scope1_mt"].sum(),
        "unlinked_latest": len(unl), "unlinked_latest_mt": unl["covered_mt"].sum(),
    }
