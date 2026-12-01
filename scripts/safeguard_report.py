"""Part 3: sectors and the Safeguard Mechanism. Writes results/SAFEGUARD.md, its CSVs and charts 07-08.

    python scripts/safeguard_report.py

Builds the local database first (as the other reports do), so it runs on its own.
Every figure in the report is read from the query results; none is typed in.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nger import build, sectors as S, source  # noqa: E402
from scripts.profile_report import (BLUE, INK, INK_2, MUTED, ORANGE, SAVE, _clean_axes, _titles,  # noqa: E402
                                    md_table)

RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"
TOP_FACILITIES = 15
METRIC_LABELS = {
    "covered_facilities": "Facilities covered",
    "covered_emissions": "Covered emissions (Mt)",
    "net_emissions": "Net emissions (Mt)",
    "baselines": "Baselines (Mt)",
    "facilities_above_baseline": "Facilities above baseline",
    "total_excess": "Total excess over baselines (Mt)",
    "accus_surrendered": "ACCUs surrendered (million)",
    "smcs_surrendered": "SMCs surrendered (million)",
    "units_surrendered": "Units surrendered (million)",
    "facilities_surrendering": "Facilities surrendering units",
    "smcs_issued": "SMCs issued (million)",
}


def mt(x: float, nd: int = 1, sign: bool = False) -> str:
    return f"{x:+,.{nd}f} Mt" if sign else f"{x:,.{nd}f} Mt"


def pct(x: float, nd: int = 1, sign: bool = False) -> str:
    return f"{x:+.{nd}f}%" if sign else f"{x:.{nd}f}%"


# ---------------------------------------------------------------- charts

def chart_sector_change(ch: pd.DataFrame, h: dict, path: Path) -> None:
    """Per sector: % change in covered emissions next to % change in baselines."""
    d = ch.iloc[::-1].reset_index(drop=True)              # largest sector at the top
    y = range(len(d))
    hgt = 0.36
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.barh([i + hgt / 2 + 0.02 for i in y], d["baseline_change_pct"], height=hgt, color=MUTED,
            label="Baselines")
    ax.barh([i - hgt / 2 - 0.02 for i in y], d["covered_change_pct"], height=hgt, color=BLUE,
            label="Covered emissions")
    for i, (b, c) in enumerate(zip(d["baseline_change_pct"], d["covered_change_pct"])):
        for v, off in ((b, hgt / 2 + 0.02), (c, -hgt / 2 - 0.02)):
            ax.text(v + (-0.25 if v < 0 else 0.25), i + off, pct(v, sign=True), va="center",
                    ha="right" if v < 0 else "left", fontsize=8.4, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels([f"{s} ({n})" for s, n in zip(d["sector"], d["facilities_latest"])], fontsize=8.8, color=INK)
    ax.axvline(0, color=INK_2, linewidth=0.8)
    lo = min(d["baseline_change_pct"].min(), d["covered_change_pct"].min())
    hi = max(d["baseline_change_pct"].max(), d["covered_change_pct"].max(), 0)
    ax.set_xlim(lo - 3.5, hi + 3.5)
    ax.set_xlabel(f"Change from {h['first_year']} to {h['latest_year']}")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0"))
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    _clean_axes(ax, "x")
    _titles(fig, f"Baselines fell faster than emissions in {h['sectors_baseline_fell_faster']} of "
                 f"{h['sectors']} sectors, {h['first_year']} to {h['latest_year']}",
            f"Safeguard facilities, by broad sector (facilities in {h['latest_year']} in brackets). All of the scheme: "
            f"covered emissions {pct(h['covered_change_pct'], sign=True)}, baselines "
            f"{pct(h['baseline_change_pct'], sign=True)}.\nEach year's facilities, so a facility entering or "
            "leaving the scheme counts as a change.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.885))
    fig.savefig(path, **SAVE)
    plt.close(fig)


def chart_sector_gap(sl: pd.DataFrame, h: dict, path: Path) -> None:
    """Per sector, latest year: headroom of facilities below baseline vs shortfall of facilities above."""
    d = sl.sort_values("shortfall_mt").reset_index(drop=True)
    y = range(len(d))
    fig, ax = plt.subplots(figsize=(10, 5.8))
    ax.barh(list(y), -d["headroom_mt"], color=BLUE, height=0.62, label="Headroom: below baseline")
    ax.barh(list(y), d["shortfall_mt"], color=ORANGE, height=0.62, label="Shortfall: above baseline")
    for i, r in d.iterrows():
        ax.text(-r["headroom_mt"] - 0.12, i, f"{r['headroom_mt']:.2f}", va="center", ha="right", fontsize=8.4,
                color=INK)
        ax.text(r["shortfall_mt"] + 0.12, i, f"{r['shortfall_mt']:.2f}  ({r['above']:.0f} of "
                f"{r['facilities']:.0f} facilities above; net {r['net_gap_mt']:+.2f})", va="center", ha="left",
                fontsize=8.4, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(d["sector"], fontsize=8.8, color=INK)
    ax.axvline(0, color=INK_2, linewidth=0.8)
    ax.set_xlim(-d["headroom_mt"].max() - 1.4, d["shortfall_mt"].max() + 6.2)
    ax.set_xlabel("Headroom (left) and shortfall (right), million tonnes CO2-e, before carbon units")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):.0f}"))
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    _clean_axes(ax, "x")
    _titles(fig, f"{h['biggest_short_sector']} carries {h['biggest_short_sector_share_pct']:.0f}% of the "
                 f"shortfall against Safeguard baselines, {h['latest_year']}",
            f"Shortfall: facilities above their baseline, which must surrender carbon units for the difference "
            f"(all sectors: {mt(h['shortfall_latest_mt'])}).\nHeadroom: facilities below it, which can earn "
            f"credits (SMCs) for it ({mt(h['headroom_latest_mt'])}). Covered emissions plus ACCUs issued, "
            "against each facility's baseline.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.885))
    fig.savefig(path, **SAVE)
    plt.close(fig)


# ---------------------------------------------------------------- report

def render(out: dict, h: dict) -> str:
    rec, sch = out["safeguard_reconcile"], out["safeguard_scheme"]
    sec, ch, top = out["safeguard_sectors"], out["safeguard_sector_change"], out["safeguard_top_shortfall"]
    first, latest = h["first_year"], h["latest_year"]
    sl = sec[sec["year"] == latest]
    f2 = lambda v: f"{v:,.2f}"  # noqa: E731

    rec_tbl = pd.DataFrame({
        "Year": rec["year"], "Figure": rec["metric"].map(METRIC_LABELS),
        "CER states": [f"{v:,.0f}" if u == "facilities" else f"{v:,.1f}" for v, u in zip(rec["cer_stated"], rec["unit"])],
        "This table": [f"{v:,.0f}" if u == "facilities" else f"{v:,.2f}" for v, u in zip(rec["this_table"], rec["unit"])],
        "Matches": rec["matches"].map({True: "yes", False: "**no**"}),
    })
    s = sch.set_index("year")
    scheme_rows = [
        ("Facilities in the scheme", "facilities", "{:,.0f}"),
        ("Covered emissions (Mt)", "covered_mt", "{:,.2f}"),
        ("ACCUs issued to facilities, added back (million)", "accus_issued_m", "{:,.2f}"),
        ("Baselines (Mt)", "baseline_mt", "{:,.2f}"),
        ("Emissions minus baselines, before units (Mt)", "net_gap_mt", "{:+,.2f}"),
        ("Facilities above baseline", "above", "{:,.0f}"),
        ("Their shortfall (Mt)", "shortfall_mt", "{:,.2f}"),
        ("Headroom of facilities below baseline (Mt)", "headroom_mt", "{:,.2f}"),
        ("ACCUs surrendered (million, incl. deemed)", "accus_m", "{:,.2f}"),
        ("SMCs surrendered (million)", "smcs_surrendered_m", "{:,.2f}"),
        ("ACCU share of units surrendered", "accu_share_pct", "{:.1f}%"),
        ("SMCs issued (million)", "smcs_issued_m", "{:,.2f}"),
        ("Facilities still above baseline after units", "still_above", "{:,.0f}"),
        ("Their remaining excess (Mt)", "still_above_mt", "{:,.2f}"),
        ("Facilities on a multi-year monitoring period", "mymp", "{:,.0f}"),
    ]
    scheme_tbl = pd.DataFrame({"": [r[0] for r in scheme_rows],
                               **{y: [r[2].format(s.loc[y, r[1]]) for r in scheme_rows] for y in s.index}})
    sec_tbl = pd.DataFrame({
        "Sector": sl["sector"], "Facilities": sl["facilities"],
        "Covered (Mt)": sl["covered_mt"].map(f2), "Methane": sl["methane_pct"].map(lambda v: f"{v:.0f}%"),
        "Before units (Mt)": sl["before_units_mt"].map(f2), "Baselines (Mt)": sl["baseline_mt"].map(f2),
        "Net (Mt)": sl["net_gap_mt"].map(lambda v: f"{v:+,.2f}"),
        "Above baseline": [f"{a:.0f} ({p:.0f}%)" for a, p in zip(sl["above"], sl["above_pct"])],
        "Shortfall (Mt)": sl["shortfall_mt"].map(f2), "Headroom (Mt)": sl["headroom_mt"].map(f2),
        "ACCUs surr. (m)": sl["accus_m"].map(f2), "SMCs surr. (m)": sl["smcs_surrendered_m"].map(f2),
        "SMCs issued (m)": sl["smcs_issued_m"].map(f2),
    })
    ch_tbl = pd.DataFrame({
        "Sector": ch["sector"],
        "Facilities": [f"{a} -> {b}" for a, b in zip(ch["facilities_start"], ch["facilities_latest"])],
        f"Covered {first} (Mt)": ch["covered_start_mt"].map(f2), f"Covered {latest} (Mt)": ch["covered_latest_mt"].map(f2),
        "Covered change": ch["covered_change_pct"].map(lambda v: pct(v, sign=True)),
        f"Baselines {first} (Mt)": ch["baseline_start_mt"].map(f2),
        f"Baselines {latest} (Mt)": ch["baseline_latest_mt"].map(f2),
        "Baseline change": ch["baseline_change_pct"].map(lambda v: pct(v, sign=True)),
    })
    t = top.head(TOP_FACILITIES)
    top_tbl = pd.DataFrame({
        "Facility": t["facility"] + [" (MYMP)" if m else "" for m in t["mymp"]],
        "Responsible emitter": t["emitter"], "Sector": t["sector"], "State": t["state"],
        "Covered (Mt)": t["covered_mt"].map(lambda v: f"{v:,.3f}"),
        "Baseline (Mt)": t["baseline_mt"].map(lambda v: f"{v:,.3f}"),
        "Shortfall (Mt)": t["shortfall_mt"].map(lambda v: f"{v:,.3f}"),
        "Shortfall / baseline": t["shortfall_pct_of_baseline"].map(lambda v: f"{v:.0f}%"),
        "Still above after units (Mt)": t["net_position_mt"].map(lambda v: f"{v:,.3f}" if v > 0 else "0"),
    })
    over_double = top[top["shortfall_pct_of_baseline"] >= 100]
    od_sectors = over_double["sector"].value_counts()
    mism = {tuple(m) for m in h["reconcile_mismatches"]}
    cer = rec.set_index(["year", "metric"])["cer_stated"].to_dict()
    sch_l = s.loc[latest]

    lines = [
        "# Part 3: sectors and the Safeguard Mechanism",
        "",
        "*Part 3 is under way: this report covers the scheme and its sectors. Following facilities from year to year "
        "and linking them to Part 2's corporations come next.*",
        "",
        "The Safeguard Mechanism covers every Australian facility that emits more than 100,000 t CO2-e of covered "
        "scope 1 a year: mines, gas plants, smelters, refineries, airlines and rail freight. Each has a **baseline**, "
        "a limit that generally falls by 4.9% a year since the 2023 reform. A facility above its "
        "baseline must surrender carbon units for the difference: Australian carbon credit units (**ACCUs**) or "
        "Safeguard Mechanism credit units (**SMCs**). A facility below it can be issued SMCs for the headroom and "
        "sell or bank them. Grid-connected power stations share one sector-wide baseline (198 Mt) instead; the CER "
        f"says their total stayed under it in {latest}, so their emissions were not covered emissions.",
        "",
        f"Data: the CER's *Baselines and emissions table* for {first} and {latest} (CC BY 4.0), one row per "
        "facility with its responsible emitter, state and industry (ANZSIC). Industries are grouped into "
        f"{h['sectors']} broad sectors by ANZSIC code (`nger/safeguard.py`, `SECTORS`); the ANZSIC detail is in "
        "`safeguard_industries.csv`.",
        "",
        "## Summary",
        "",
        f"- **The parse matches the CER.** {h['reconcile_matched']} of the {h['reconcile_checked']} scheme totals "
        "the CER states (facilities, covered and net emissions, baselines, units surrendered and issued) match the "
        "table within rounding. The CER's \"total excess\" cannot be rebuilt exactly from the table (section 1).",
        f"- **Baselines are falling {h['baseline_change_pct'] / h['covered_change_pct']:.0f} times as fast as "
        f"emissions.** From {first} to {latest}, covered emissions "
        f"fell {pct(-h['covered_change_pct'])} ({mt(h['covered_first_mt'])} to {mt(h['covered_latest_mt'])}) and "
        f"baselines {pct(-h['baseline_change_pct'])} ({mt(h['baseline_first_mt'])} to {mt(h['baseline_latest_mt'])}). "
        f"Before carbon units, the scheme went from {mt(h['gap_first_mt'], 2, True)} against its baselines to "
        f"{mt(h['gap_latest_mt'], 2, True)}.",
        f"- **Most facilities are above their baseline, and the shortfall is growing.** {h['above_latest']} of "
        f"{h['facilities_latest']} facilities ({h['above_latest_pct']:.0f}%) were above their baseline in {latest}, "
        f"with a shortfall of {mt(h['shortfall_latest_mt'], 2)}, up {h['shortfall_change_pct']:.0f}% from "
        f"{mt(h['shortfall_first_mt'], 2)}. Headroom below baselines fell from {mt(h['headroom_first_mt'], 2)} to "
        f"{mt(h['headroom_latest_mt'], 2)}.",
        f"- **Coal mining is the pressure point.** It is {h['biggest_short_sector_share_pct']:.0f}% of the "
        f"{latest} shortfall ({mt(h['biggest_short_sector_mt'], 2)}) and "
        f"{h['biggest_short_sector_gap_share_pct']:.0f}% of the scheme's net gap. Its covered emissions rose "
        f"{pct(ch.set_index('sector').loc['Coal mining', 'covered_change_pct'])} while its baselines "
        f"fell {pct(-ch.set_index('sector').loc['Coal mining', 'baseline_change_pct'])}; "
        f"{h['biggest_short_sector_methane_pct']:.0f}% of its covered emissions are methane. Of the "
        f"{len(over_double)} facilities whose shortfall was at least as large as their whole baseline, "
        f"{od_sectors.get('Coal mining', 0)} are coal mines.",
        f"- **{h['biggest_sector']} is the biggest emitter but roughly in balance.** "
        f"{mt(h['biggest_sector_mt'])} covered in {latest}; the shortfall of facilities above their baselines "
        f"({mt(h['biggest_sector_shortfall_mt'], 2)}) and the headroom of those below "
        f"({mt(h['biggest_sector_headroom_mt'], 2)}) almost cancel out.",
        f"- **Offsets do most of the work.** ACCUs were {pct(h['accu_share_latest_pct'], 0)} of the "
        f"{h['units_latest_m']:.1f} million units surrendered in {latest} ({pct(h['accu_share_first_pct'], 0)} in "
        f"{first}). SMCs issued ({h['smcs_issued_latest_m']:.1f} million) were well above SMCs surrendered "
        f"({h['smcs_surrendered_latest_m']:.1f} million), which the CER reads as emitters banking them for later "
        "years.",
        f"- **The Safeguard covers {h['safeguard_share_of_corp_pct']:.0f}% of the corporate table's scope 1.** "
        f"{mt(h['covered_latest_mt'])} of covered emissions against {mt(h['corp_scope1_latest_mt'])} of scope 1 "
        "from controlling corporations (Part 1). The rest includes grid-connected power stations and facilities "
        "under the 100,000 t threshold.",
        "",
        "## 1. Checking the parse against the CER's stated totals",
        "",
        "The CER's *2024-25 Safeguard Mechanism data insights* states scheme totals for both years, \"correct as "
        "at 1 April 2026\". Facility counts must match exactly; tonnes and units within the CER's rounding (0.05).",
        "",
        md_table(rec_tbl, "llrrl"),
        "",
        "Two things were needed to match. A facility that changed hands during the year has one row per responsible "
        "emitter (Blackwater and Daunia mines in 2023-24, Telfer in 2024-25) and is counted once. And the "
        f"\"eligible facilities under 58B\" ({', '.join(f'{n} in {y}' for y, n in out['_eligible'].items())}), "
        "below the threshold but in the table because they can earn SMCs, are left out of the totals, as the CER "
        "says it does.",
        "",
    ]
    if mism:
        lines += [
            "The CER's \"total excess\" and its count of facilities above baseline do not match. This report "
            "measures a facility's position before carbon units as covered emissions plus ACCUs issued to it, "
            "minus its baseline. The table's net emissions and net position follow from that exactly on every row "
            f"(tested). On that measure, {mt(sch_l['shortfall_mt'], 2)} and {int(sch_l['above'])} facilities in "
            f"{latest} against the CER's {mt(cer[(latest, 'total_excess')])} and "
            f"{cer[(latest, 'facilities_above_baseline')]:.0f}. Leaving out the {h['mymp_latest']} facilities on a "
            "multi-year monitoring period, whose position is assessed over several years, gives "
            f"{mt(sch_l['shortfall_excl_mymp_mt'], 2)} and {int(sch_l['above_excl_mymp'])}, but the same rule "
            f"takes {first} further from the CER's figure ({mt(s.loc[first, 'shortfall_excl_mymp_mt'], 2)} against "
            f"{mt(cer[(first, 'total_excess')])}). The CER does not publish how it calculates these, so the report uses the measure above and "
            "does not quote the CER's.",
            "",
        ]
    lines += [
        "## 2. The scheme in two years",
        "",
        md_table(scheme_tbl, "lrr"),
        "",
        f"Baselines fell faster than emissions, so the scheme as a whole moved from almost exactly at its baselines "
        f"in {first} to {mt(h['gap_latest_mt'], 2)} above them in {latest}. Facilities met their shortfalls mostly "
        f"by surrendering units; {h['still_above_latest']} were still above their baseline when the table was "
        f"published ({mt(h['still_above_latest_mt'], 2)}). Each is either on a multi-year monitoring period, "
        "which is settled over the whole period, or noted as in an \"excess emissions situation\" (still above "
        "its baseline at the 1 April compliance deadline).",
        "",
        "## 3. Sectors",
        "",
        f"### {latest}",
        "",
        md_table(sec_tbl, "lrrrrrrrrrrrr"),
        "",
        "Methane = share of covered emissions. Before units = covered emissions plus ACCUs issued to the "
        "facility, for facilities with a baseline" + "".join(
            f" (the one facility with no baseline yet, {r.no_baseline_mt:.2f} Mt, is in {r.sector.lower()})"
            for r in sl[sl["no_baseline_mt"].notna()].itertuples())
        + ". Net = before units minus baselines. Shortfall and headroom are the sums over the "
        "facilities above and below their baselines; a sector can be net below its baselines and still have a "
        "large shortfall to meet, because one facility's headroom does not offset another's shortfall unless "
        "SMCs change hands.",
        "",
        "![Shortfall and headroom by sector](charts/08_safeguard_sector_gap.png)",
        "",
        f"### Change from {first} to {latest}",
        "",
        md_table(ch_tbl, "lrrrrrrr"),
        "",
        "![Change in emissions and baselines by sector](charts/07_safeguard_sector_change.png)",
        "",
        "These are each year's facilities, so a facility joining or leaving the scheme counts as a change. "
        "Following the same facilities in both years is the next step.",
        "",
        f"## 4. The {TOP_FACILITIES} biggest shortfalls, {latest}",
        "",
        md_table(top_tbl, "llllrrrrr"),
        "",
        f"The shortfall is spread out: the 10 biggest are {h['top10_shortfall_share_pct']:.0f}% of the total, "
        f"across {h['above_latest']} facilities above their baselines. {len(over_double)} facilities had a "
        "shortfall at least as large as their baseline, " + ", ".join(f"{n} in {k.lower()}" for k, n in
                                                                       od_sectors.items()) + ".",
        "",
        "## What it means for the business",
        "",
        f"- **Compliance costs are set to rise for most Safeguard facilities, not a few.** Baselines keep falling "
        f"each year, {h['above_latest_pct']:.0f}% of facilities are already above their baseline, and the "
        f"shortfall grew {h['shortfall_change_pct']:.0f}% in one year. A lender or investor should treat Safeguard units as a "
        "growing operating cost and ask each borrower how much of its baseline it will cover with its own cuts.",
        "- **Coal mining has the widest gap between its emissions and its limits.** For a coal-exposed portfolio, "
        "the questions are each mine's shortfall as a share of its baseline and whether its methane "
        f"({h['biggest_short_sector_methane_pct']:.0f}% of the sector's covered emissions) can be captured; for "
        f"{od_sectors.get('Coal mining', 0)} mines the shortfall is at least as large as the baseline itself.",
        "- **The credit market is lopsided.** Most units surrendered are ACCUs, while SMCs issued outrun SMCs "
        f"surrendered. Facilities below their baselines ({h['biggest_smc_sector'].lower()} was issued the most) "
        "earn SMCs that, on the CER's reading, are mostly banked rather than sold, so facilities with a shortfall "
        "depend on the ACCU market and its prices.",
        "- **The Safeguard is not the whole story.** It covers under half of the corporate table's scope 1. A "
        "company's corporate total (Parts 1 and 2) and its Safeguard position answer different questions, and "
        "both are needed to judge its progress.",
        "",
        "## Limits",
        "",
        "- Two years of data: the reformed scheme started in 2023-24.",
        "- Sector changes compare each year's facilities, not the same facilities (next step).",
        "- The broad sectors are this project's grouping of ANZSIC codes. The CER's own sector chart uses its own, "
        "unpublished grouping, so sector totals are not compared with it.",
        "- Responsible emitters are the companies with operational control, not the controlling corporations of "
        "Parts 1 and 2; they are not linked yet.",
        "- Carbon unit prices are not in the data, so the report does not put a dollar figure on the shortfall.",
        "- The CER may republish a year's table after NGER resubmissions; the pinned hashes show if it has.",
        "",
    ]
    return "\n".join(lines)


def compute(db_path: Path = source.DB_PATH) -> tuple[dict, dict]:
    con = S.connect(db_path)
    try:
        out = S.run_all(con)
        latest = out["safeguard_scheme"]["year"].iloc[-1]
        h = S.headline(out, S.corporate_scope1_mt(con, latest))
        out["_eligible"] = dict(con.execute("""SELECT year, count(DISTINCT facility_key) FROM safeguard
                                               WHERE eligible_58b GROUP BY year ORDER BY year""").fetchall())
    finally:
        con.close()
    return out, h


def write(out: dict, h: dict) -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "SAFEGUARD.md").write_text(render(out, h))
    for name in S.QUERIES:
        out[name].to_csv(RESULTS / f"{name}.csv", index=False)
    sec = out["safeguard_sectors"]
    chart_sector_change(out["safeguard_sector_change"], h, CHARTS / "07_safeguard_sector_change.png")
    chart_sector_gap(sec[sec["year"] == h["latest_year"]], h, CHARTS / "08_safeguard_sector_gap.png")


def main() -> int:
    build.build()
    out, h = compute()
    write(out, h)
    print(f"wrote {RESULTS / 'SAFEGUARD.md'}: {h['reconcile_matched']}/{h['reconcile_checked']} CER totals match; "
          f"{h['latest_year']} shortfall {mt(h['shortfall_latest_mt'], 2)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
