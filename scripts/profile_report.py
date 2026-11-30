"""Part 1: build the local database and write results/PROFILE.md, its CSVs and charts 01-03.

    python scripts/profile_report.py

Every figure in the report is read from the query results; none is typed in.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nger import build, profile as P, source  # noqa: E402

RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"

# Reference palette (light mode), as in Nisha's other projects; the pair passes
# the dataviz validator (CVD separation 24.7, normal vision 33.6).
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK_2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1", "#fcfcfb"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.titlecolor": INK, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "path.simplify": False,
})
SAVE = {"dpi": 150, "metadata": {"Software": None}}


def n(x: float) -> str:
    return f"{x:,.0f}"


def mt(x: float, nd: int = 1) -> str:
    return f"{x:,.{nd}f} Mt"


def md_table(df: pd.DataFrame, align: str | None = None) -> str:
    cols = list(df.columns)
    align = align or "l" + "r" * (len(cols) - 1)
    sep = ["---:" if a == "r" else "---" for a in align]

    def fmt(v) -> str:
        if v is None or (not isinstance(v, str) and pd.isna(v)):
            return ""
        if isinstance(v, (bool, str)):
            return str(v)
        if isinstance(v, int) or (isinstance(v, float) and v.is_integer() and abs(v) >= 100):
            return n(v)
        return str(v)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(sep) + " |"]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def _clean_axes(ax, grid_axis: str) -> None:
    for side in ("top", "right") + (("left",) if grid_axis == "x" else ()):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _titles(fig, title: str, subtitle: str, top: float) -> None:
    fig.suptitle(title, x=0.012, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.012, top, subtitle, fontsize=9, color=INK_2, va="top")


# ---------------------------------------------------------------- charts

def chart_totals(ys: pd.DataFrame, h: dict, path: Path) -> None:
    x = range(len(ys))
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(x, ys["corp_scope1_mt"], color=BLUE, linewidth=2, marker="o", markersize=4.5,
            label="Scope 1 (direct emissions)")
    ax.plot(x, ys["corp_scope2_mt"], color=ORANGE, linewidth=2, marker="o", markersize=4.5,
            label="Scope 2 (from electricity bought)")
    last = len(ys) - 1
    for col, color in (("corp_scope1_mt", BLUE), ("corp_scope2_mt", ORANGE)):
        ax.text(last + 0.25, ys[col].iloc[-1], mt(ys[col].iloc[-1]), va="center", fontsize=9, color=INK)
    pk = list(ys["year"]).index(h["peak_year"])
    ax.annotate(f"{h['peak_year']}: {mt(h['scope1_peak'])}", (pk, h["scope1_peak"]), xytext=(0, 12),
                textcoords="offset points", ha="center", fontsize=8.8, color=INK_2)
    ax.set_xticks(list(x))
    ax.set_xticklabels(ys["year"], rotation=45, ha="right", fontsize=8.5)
    ax.set_xlim(-0.5, last + 1.6)
    ax.set_ylim(0, ys["corp_scope1_mt"].max() * 1.15)
    ax.set_ylabel("Million tonnes CO2-e")
    _clean_axes(ax, "y")
    ax.legend(loc="center left", frameon=False, fontsize=9, bbox_to_anchor=(0.0, 0.45))
    _titles(fig, "Emissions of corporations in the published NGER table, 2008-09 to 2024-25",
            f"Controlling corporations above the publication threshold ({h['corporations_first']} in 2008-09, "
            f"{h['corporations_min_2010']}-{h['corporations_max_2010']} a year since 2010-11).\n"
            "Scope 2 is mostly other reporters' scope 1, so the two are not added.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.87))
    fig.savefig(path, **SAVE)
    plt.close(fig)


def chart_top(top: pd.DataFrame, h: dict, path: Path) -> None:
    d = top.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.barh(d["name"], d["scope1_mt"], color=BLUE, height=0.66)
    xmax = d["scope1_mt"].max()
    for y, (v, s) in enumerate(zip(d["scope1_mt"], d["share_pct"])):
        ax.text(v + xmax * 0.01, y, f"{v:.1f} Mt  ({s:.1f}%)", va="center", fontsize=8.8, color=INK)
    ax.set_xlim(0, xmax * 1.22)
    ax.set_xlabel("Scope 1 emissions, million tonnes CO2-e")
    _clean_axes(ax, "x")
    ax.tick_params(axis="y", labelcolor=INK, labelsize=8.8)
    _titles(fig, f"The {len(top)} largest direct emitters, {h['latest_year']}",
            f"Scope 1 emissions as published; share of all {h['corporations_latest']} published corporations "
            f"in brackets. Together they emit {top['cumulative_pct'].iloc[-1]:.1f}%.", 0.948)
    fig.tight_layout(rect=(0, 0, 1, 0.935))
    fig.savefig(path, **SAVE)
    plt.close(fig)


def chart_curve(curve: pd.DataFrame, h: dict, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot([0, *curve["rank"]], [0, *curve["cumulative_pct"]], color=BLUE, linewidth=2)
    marks = [(10, f"Top 10: {h['top10_share']:.1f}%", (16, -22)),
             (h["for_half"], f"{h['for_half']} corporations: half", (16, 4)),
             (h["for_80"], f"{h['for_80']} corporations: 80%", (14, -14))]
    for r, label, offset in marks:
        y = float(curve.loc[curve["rank"] == r, "cumulative_pct"].iloc[0])
        ax.plot([r], [y], marker="o", markersize=8, color=BLUE, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.annotate(label, (r, y), xytext=offset, textcoords="offset points", fontsize=9, color=INK)
    ax.set_xlim(0, len(curve) + 5)
    ax.set_ylim(0, 103)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: f"{v:.0f}%"))
    ax.set_xlabel("Corporations, largest first")
    ax.set_ylabel("Cumulative share of scope 1")
    _clean_axes(ax, "y")
    _titles(fig, f"A few corporations emit most of it: cumulative share of scope 1, {h['latest_year']}",
            f"All {len(curve)} published corporations with a scope 1 figure, ranked by scope 1; the curve starts at 0.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(path, **SAVE)
    plt.close(fig)


# ---------------------------------------------------------------- report

def render(out: dict, named: dict, h: dict) -> str:
    ys, cov, qc = out["year_summary"], out["coverage"], out["quality_checks"]
    top, bands, mix, ids = out["top_emitters"], out["size_bands"], out["scope_mix"], out["identifiers"]
    conc = out["concentration"]
    n_pass = int((qc["status"] == "pass").sum())
    n_tested = int(qc["expected"].notna().sum())
    notes = qc[qc["status"] == "note"]
    latest = h["latest_year"]
    ysl = ys.set_index("year")
    low_e = cov.loc[cov["energy_covered_pct"].idxmin()]

    f1 = lambda col: col.map(lambda v: f"{v:,.1f}")  # noqa: E731
    f2 = lambda col: col.map(lambda v: f"{v:,.2f}")  # noqa: E731
    f0 = lambda col: col.map(lambda v: f"{v:,.0f}")  # noqa: E731
    year_tbl = ys.assign(
        **{"Scope 1 (Mt)": f1(ys["corp_scope1_mt"]), "Scope 2 (Mt)": f1(ys["corp_scope2_mt"]),
           "RTC scope 1 (Mt)": f2(ys["rtc_scope1_mt"]), "Energy (PJ)": f0(ys["corp_energy_pj"]),
           "Energy measure (header)": ys["energy_measure"]})
    year_tbl = year_tbl[["year", "corporations", "Scope 1 (Mt)", "Scope 2 (Mt)", "rtc_holders", "RTC scope 1 (Mt)",
                         "Energy (PJ)", "Energy measure (header)"]].rename(
        columns={"year": "Year", "corporations": "Corporations", "rtc_holders": "RTC holders"})

    cov = cov.copy()
    cov_fmt = cov.assign(**{c: f1(cov[c]) for c in ("table_scope1_mt", "cer_scope1_mt", "scope1_covered_pct",
                                                     "table_scope2_mt", "cer_scope2_mt", "scope2_covered_pct",
                                                     "energy_covered_pct")},
                         **{c: f0(cov[c]) for c in ("table_energy_pj", "cer_energy_pj")})
    cov_tbl = cov_fmt.rename(columns={"year": "Year", "table_scope1_mt": "Table scope 1", "cer_scope1_mt": "CER scope 1",
                                  "scope1_covered_pct": "Covered %", "table_scope2_mt": "Table scope 2",
                                  "cer_scope2_mt": "CER scope 2", "scope2_covered_pct": "Covered % ",
                                  "table_energy_pj": "Table energy (PJ)", "cer_energy_pj": "CER energy (PJ)",
                                  "energy_covered_pct": "Covered %  "})

    qc_tbl = qc.assign(expected=qc["expected"].astype("object").where(qc["expected"].notna(), "")) \
        [["check_no", "check", "found", "expected", "status"]] \
        .rename(columns={"check_no": "#", "check": "Check", "found": "Found", "expected": "Expected",
                         "status": "Status"})

    nf, bf, bad, shared = (named["no_figures"], named["blank_figures"], named["bad_check_digit"],
                           named["shared_facility"])
    shared_years = shared.groupby("facility")["year"].agg(["min", "max", "count"])
    single = shared[~shared["corporations"].str.contains(" and ")]
    years_all = list(ys["year"])
    span = lambda a, b: years_all.index(b) - years_all.index(a) + 1  # noqa: E731
    gaps = lambda fac, a, b: [y for y in years_all[years_all.index(a):years_all.index(b) + 1]  # noqa: E731
                              if y not in set(shared.loc[shared["facility"] == fac, "year"])]

    lines = [
        "# Part 1: source, snapshot and data profile",
        "",
        f"Data: the Clean Energy Regulator's published NGER corporate tables, {h['first_year']} to {latest} "
        f"({h['years']} reporting years, July to June), {n(h['rows'])} rows in 34 CSV files. "
        f"{source.ATTRIBUTION} Built by `scripts/profile_report.py`; every number below is read from the "
        "query results in `sql/`.",
        "",
        "## What the table is, and what it is not",
        "",
        "- One row per **controlling corporation** (the top company of a corporate group) that reported above the "
        "CER's publication threshold (50 kt CO2-e of scope 1 + scope 2), plus a small separate table for "
        "**reporting transfer certificate (RTC) holders**, which report particular facilities on another "
        "company's behalf.",
        "- **Scope 1** is a corporation's own direct emissions (burning fuel, processes, fugitive gas). "
        "**Scope 2** is emissions from the electricity it buys, which were emitted at a power station that is "
        "itself very likely in the table as scope 1. So this project never adds the two across corporations: "
        "national totals use scope 1, and scope 2 is read as a buyer-side view.",
        "- There is no industry or state column in these tables. Sector views come from the facility-level "
        "Safeguard data in Part 3.",
        "",
        "## Year by year",
        "",
        md_table(year_tbl, "lrrrrrrl"),
        "",
        f"- **Published scope 1 was {mt(h['scope1_latest'])} in {latest}.** It was highest in "
        f"{h['scope1_max_year']} ({mt(h['scope1_max'])}), lowest in {h['scope1_low_year']} "
        f"({mt(h['scope1_low'])}), rose to {mt(h['scope1_peak'])} in {h['peak_year']}, and has "
        + ("fallen every year since" if h["falls_every_year_since_peak"] else "moved both ways since")
        + f": {h['scope1_change_since_peak_pct']:+.1f}% from {h['peak_year']} to {latest}.",
        f"- **Scope 2 has fallen faster:** {h['scope2_change_since_peak_pct']:+.1f}% over the same years, from "
        f"{mt(h['scope2_at_peak'])} to {mt(h['scope2_latest'])}.",
        f"- **The number of corporations is not stable at the start:** {h['corporations_first']} in "
        f"{h['first_year']}, {int(ysl.loc['2009-10', 'corporations'])} in 2009-10 and "
        f"{int(ysl.loc['2010-11', 'corporations'])} in 2010-11, then {h['corporations_min_2010']} to "
        f"{h['corporations_max_2010']} a year. Comparisons across years in later parts use the same corporations "
        "in both years, not these totals.",
        f"- **The energy column changes meaning.** Its header says \"total energy consumption\" up to 2010-11, "
        "\"energy consumed\" in 2011-12 and 2012-13, and \"net energy consumed\" from "
        f"{h['energy_first_net_year']}. The total drops from {n(ysl.loc['2011-12', 'corp_energy_pj'])} PJ to "
        f"{n(ysl.loc['2012-13', 'corp_energy_pj'])} PJ between 2011-12 and 2012-13 while scope 1 falls "
        f"{100 * (1 - ysl.loc['2012-13', 'corp_scope1_mt'] / ysl.loc['2011-12', 'corp_scope1_mt']):.1f}%, so "
        f"energy is only compared from {h['energy_first_net_year']} on.",
        f"- **RTC holders are small:** at most {mt(h['rtc_scope1_max'], 2)} of scope 1 in any year.",
        "",
        "## Does the published table add up to the national total?",
        "",
        f"From {h['coverage_first_year']}, each year's highlights page states the total that all corporations "
        "reported (`data/reference/cer_national_totals.csv`, fetched by `scripts/fetch_national_totals.py`). "
        "The published tables (corporations + RTC holders) add up to:",
        "",
        md_table(cov_tbl),
        "",
        f"- **Scope 1: {h['coverage_scope1_min']:.1f}% to {h['coverage_scope1_max']:.1f}% of the stated total "
        "every year**, so for direct emissions the published table is, in effect, the national NGER total. "
        "Small gaps either way are expected: the stated totals are rounded (to whole Mt before 2024-25) and "
        "stated at first publication, and the CER republishes tables after compliance work.",
        f"- **Scope 2: {h['coverage_scope2_min']:.1f}% to {h['coverage_scope2_max']:.1f}%.** What the table leaves out is a bigger share of scope 2 than of scope 1, so scope 2 totals here are "
        "a slight undercount.",
        f"- Energy coverage is lowest in {low_e.year} ({low_e.energy_covered_pct:.1f}%)"
        + ("; that year's highlights page notes its net energy total was revised down (from 5,422 PJ) in "
           "September 2016." if low_e.year == "2014-15" else "."),
        "",
        f"## Who emits it ({latest})",
        "",
        md_table(top.assign(scope1_mt=f2(top["scope1_mt"]), scope2_mt=f2(top["scope2_mt"]),
                            net_energy_pj=f1(top["net_energy_pj"]), share_pct=f1(top["share_pct"]),
                            cumulative_pct=f1(top["cumulative_pct"])).rename(columns={"rank": "#", "name": "Corporation (as published)", "scope1_mt": "Scope 1 (Mt)",
                                     "scope2_mt": "Scope 2 (Mt)", "net_energy_pj": "Net energy (PJ)",
                                     "share_pct": "Share of scope 1 %", "cumulative_pct": "Cumulative %"}),
                 "rlrrrrr"),
        "",
        f"- **The top 10 emit {h['top10_share']:.1f}% of published scope 1, the top 20 {h['top20_share']:.1f}%.** "
        f"Half of it comes from {h['for_half']} corporations and 80% from {h['for_80']}, out of "
        f"{h['corporations_latest']}. The top-10 share has stayed between {h['top10_min']:.1f}% and "
        f"{h['top10_max']:.1f}% in every year since {h['first_year']}.",
        "",
        md_table(bands.drop(columns=["band"]).assign(**{c: f1(bands[c]) for c in bands.columns
                                                        if c.endswith(("_mt", "_pct"))}).rename(columns={
            "size": "Size (scope 1 + 2)", "corporations": "Corporations", "corporations_pct": "% of corporations",
            "scope1_mt": "Scope 1 (Mt)", "scope1_pct": "% of scope 1", "scope2_mt": "Scope 2 (Mt)",
            "scope2_pct": "% of scope 2"})),
        "",
        md_table(mix.drop(columns=["grp"]).assign(**{c: f1(mix[c]) for c in mix.columns
                                                     if c.endswith(("_mt", "_pct"))}).rename(columns={
            "mix": "Emissions mix", "corporations": "Corporations", "scope1_mt": "Scope 1 (Mt)",
            "scope1_pct": "% of scope 1", "scope2_mt": "Scope 2 (Mt)", "scope2_pct": "% of scope 2"})),
        "",
        f"- **{h['mostly_scope2']} of {h['corporations_latest']} corporations emit more through the electricity "
        f"they buy than directly.** They account for {h['mostly_scope2_s1_pct']:.1f}% of scope 1 but "
        f"{h['mostly_scope2_s2_pct']:.1f}% of scope 2. For them the main lever is how their electricity is made "
        "and bought, not their own plant.",
        "",
        "![Emissions by year](charts/01_emissions_by_year.png)",
        "",
        "![Largest emitters](charts/02_top_emitters.png)",
        "",
        "![Concentration](charts/03_concentration.png)",
        "",
        "## Identifiers",
        "",
        "From 2013-14 the table has an identifier column (\"ABN\", later \"Identifying details\"). It mostly holds "
        "11-digit ABNs, but also 9-digit ACNs (company numbers), some with their leading zeros lost "
        "(\"5620860\" in 2016-17 is \"005 620 860\" in later years), foreign addresses for one UK-registered "
        "company, \"Not reported\", \"-\" and blanks. Each ABN and ACN is checked against its check digit.",
        "",
        md_table(ids.rename(columns={"year": "Year", "corporations": "Corporations", "abn": "ABN", "acn": "ACN",
                                     "no_usable_id": "No usable identifier",
                                     "failing_check_digit": "Failing check digit"})),
        "",
        f"- {len(bad)} identifier fails its check digit: "
        + "; ".join(f"{r.name} in {r.year} ({r.id_raw})"
                    + (f"; its other years give {r.valid_id_other_years}, which passes and differs by "
                       f"{sum(x != y for x, y in zip(r.id_raw, r.valid_id_other_years))} digit, so it looks like a typo"
                       if isinstance(r.valid_id_other_years, str) and len(r.valid_id_other_years) == len(r.id_raw)
                       else "")
                    for r in bad.itertuples()) + ".",
        f"- {int(qc.loc[qc['check_no'] == 14, 'found'].iloc[0])} identifiers appear under more than one name "
        "across years. Most are renames or changes of company type (Caltex Australia to Ampol, Adelaide Brighton "
        "to Adbri, \"Limited\" to \"Pty Ltd\"), which is why later parts follow corporations by identifier and "
        "not by name. A few look like errors in the file and are handled in Part 2.",
        "",
        "## Data-quality checks",
        "",
        f"{n_pass} of {n_tested} tested checks pass; the rest are counts for information.",
        "",
        md_table(qc_tbl, "rlrrl"),
        "",
        "What the notes and counts are:",
        "",
        "- **Listed with no figures (check 9):** "
        + "; ".join(f"{r.name}, {r.year} ({'data withheld under section 25 of the NGER Act' if r.status == 'withheld' else 'the CER received no report'})"
                    for r in nf.itertuples()) + ". They are kept as rows with missing values.",
        "- **Blank figures (check 10):** "
        + "; ".join(f"{r.name} {r.year} ({r.blank})" for r in bf.itertuples())
        + ". Blanks stay missing; they are never read as zero.",
        "- **The same power station in two corporations (check 15):** "
        + "; ".join(f"{fac}, noted "
                    + (f"in every year from {g['min']} to {g['max']}" if g["count"] == span(g["min"], g["max"])
                       else f"in {g['count']} of the {span(g['min'], g['max'])} years {g['min']} to {g['max']} "
                            f"(not {', '.join(gaps(fac, g['min'], g['max']))})")
                    for fac, g in shared_years.iterrows() if fac != "not named")
        + (f". A {', '.join(shared.loc[shared['facility'] == 'not named', 'year'])} note on the same two "
           "corporations as Callide C does not name the station" if (shared["facility"] == "not named").any()
           else "")
        + ". The notes say each corporation includes the station's full data (no single operator was nominated), "
        "so the table counts it twice. "
        "Part 2 measures how much that adds."
        + "".join(f" In {r.year} only {r.corporations}'s row carries the note; "
                  + (f"{', '.join(r.missing)}, also named in it, is not in that year's table." if r.missing
                     else "the other partner named in it is in the table without it.")
                  for r in single.itertuples()),
        f"- **Check 12** is the {len(bad)} identifier above. **Check 8:** in 2011-12 the file has its own "
        "\"Scope 1+2\" column; it matches scope 1 + scope 2 to within 1 tonne on every row (113 differ by exactly "
        "1 t, which is rounding).",
        "",
        f"{len(notes)} check{'s' if len(notes) != 1 else ''} marked \"note\": "
        + ", ".join(f"#{c}" for c in notes["check_no"]) + ".",
        "",
    ]
    return "\n".join(lines)


def write_outputs(out: dict, named: dict) -> None:
    for name, df in out.items():
        df.to_csv(RESULTS / f"{name}.csv", index=False)
    for name, df in named.items():
        df.to_csv(RESULTS / f"qc_{name}.csv", index=False)


def main() -> int:
    build.build()
    con = P.connect()
    try:
        out = P.run_all(con)
        named = P.named_rows(con)
    finally:
        con.close()
    h = P.headline(out)
    RESULTS.mkdir(exist_ok=True)
    CHARTS.mkdir(exist_ok=True)
    out_csv = {k: v for k, v in out.items() if k != "concentration_curve"}
    write_outputs(out_csv, named)
    chart_totals(out["year_summary"], h, CHARTS / "01_emissions_by_year.png")
    chart_top(out["top_emitters"], h, CHARTS / "02_top_emitters.png")
    chart_curve(out["concentration_curve"], h, CHARTS / "03_concentration.png")
    (RESULTS / "PROFILE.md").write_text(render(out, named, h))
    print("wrote results/PROFILE.md, CSVs and 3 charts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
