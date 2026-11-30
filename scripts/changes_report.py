"""Part 2: who is cutting. Writes results/CHANGES.md, its CSVs and charts 04-05.

    python scripts/changes_report.py

Builds the local database first (as scripts/profile_report.py does), so it runs on its own.
Every figure in the report is read from the query results; none is typed in.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nger import build, changes as C, entities as E, load, source  # noqa: E402
from nger.profile import FIRST_ID_YEAR  # noqa: E402
from scripts.profile_report import (BLUE, INK, INK_2, MUTED, ORANGE, SAVE, SURFACE,  # noqa: E402
                                    _clean_axes, _titles, md_table)

RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"
TOP_CUTTERS, TOP_RISERS, TOP_TURNOVER, TOP_RENAMED = 15, 10, 8, 12
CSV_NAMES = ["change_by_year", "change_period", "movers", "entries_exits", "intensity", "suspect_ids",
             "renamed_entities"]


def mt(x: float, nd: int = 1, sign: bool = False) -> str:
    return f"{x:+,.{nd}f} Mt" if sign else f"{x:,.{nd}f} Mt"


def short(name: str, width: int = 38) -> str:
    return name if len(name) <= width else name[: width - 1].rstrip() + "…"


# ---------------------------------------------------------------- charts

def chart_bridge(h: dict, path: Path) -> None:
    """Waterfall from the peak year's total to the latest year's total."""
    steps = [("Cuts by corporations\nin both years", h["continuing_cuts_mt"]),
             ("Rises by corporations\nin both years", h["continuing_rises_mt"]),
             (f"{h['entered']} corporations\nentering the table", h["entered_mt"]),
             (f"{h['left']} corporations\nleaving the table", h["left_mt"])]
    fig, ax = plt.subplots(figsize=(10, 5.0))
    ax.bar(0, h["from_mt"], color=MUTED, width=0.62)
    ax.text(0, h["from_mt"] + 3, mt(h["from_mt"]), ha="center", fontsize=9.5, color=INK)
    level = h["from_mt"]
    for i, (_label, v) in enumerate(steps, start=1):
        bottom = level + min(v, 0)
        ax.bar(i, abs(v), bottom=bottom, color=BLUE if v < 0 else ORANGE, width=0.62)
        ax.text(i, level + max(v, 0) + 3, mt(v, sign=True), ha="center", fontsize=9.5, color=INK)
        ax.plot([i - 1 + 0.31, i - 0.31], [level, level], color=INK_2, linewidth=0.8)
        level += v
    last = len(steps) + 1
    ax.plot([last - 1 + 0.31, last - 0.31], [level, level], color=INK_2, linewidth=0.8)
    ax.bar(last, h["to_mt"], color=MUTED, width=0.62)
    ax.text(last, h["to_mt"] + 3, mt(h["to_mt"]), ha="center", fontsize=9.5, color=INK)
    ax.set_xticks(range(last + 1))
    ax.set_xticklabels([h["start_year"]] + [s[0] for s in steps] + [h["latest_year"]], fontsize=8.8)
    ax.set_ylim(250, h["from_mt"] * 1.05)
    ax.set_ylabel("Scope 1, million tonnes CO2-e")
    _clean_axes(ax, "y")
    _titles(fig, f"Corporations that stayed in the table cut more than the whole fall, "
                 f"{h['start_year']} to {h['latest_year']}",
            f"Published scope 1 of controlling corporations. Blue lowers the total, orange raises it. "
            f"The y-axis starts at 250 Mt.\n{h['continuing']} corporations are in the table in both years; "
            f"companies entering and leaving net to {mt(h['turnover_net_mt'], sign=True)}.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    fig.savefig(path, **SAVE)
    plt.close(fig)


def chart_movers(mv: pd.DataFrame, h: dict, path: Path) -> None:
    mv = mv.assign(shared_facility=mv["shared_facility_start"].fillna(mv["shared_facility_latest"]))
    cuts = mv[mv["change_mt"] < 0].nsmallest(10, "change_mt")
    rises = mv[mv["change_mt"] > 0].nlargest(5, "change_mt").iloc[::-1]
    d = pd.concat([rises, cuts.iloc[::-1]]).iloc[::-1].reset_index(drop=True)
    labels = [short(n) + (" *" if isinstance(s, str) else "") for n, s in zip(d["name"], d["shared_facility"])]
    fig, ax = plt.subplots(figsize=(10, 6.4))
    y = range(len(d))
    ax.barh(list(y), d["change_mt"], color=[BLUE if v < 0 else ORANGE for v in d["change_mt"]], height=0.66)
    for yi, (v, pct) in enumerate(zip(d["change_mt"], d["change_pct"])):
        ax.text(v + (-0.15 if v < 0 else 0.15), yi, f"{v:+.1f} Mt ({pct:+.0f}%)", va="center",
                ha="right" if v < 0 else "left", fontsize=8.6, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=8.6, color=INK)
    ax.invert_yaxis()
    ax.axvline(0, color=INK_2, linewidth=0.8)
    ax.set_xlim(d["change_mt"].min() * 1.3, d["change_mt"].max() + 3.2)
    ax.set_xlabel("Change in scope 1, million tonnes CO2-e")
    _clean_axes(ax, "x")
    _titles(fig, f"The 10 biggest cuts and 5 biggest rises, {h['start_year']} to {h['latest_year']}",
            f"Corporations in the table in both years, latest name. The top {h['cutters_for_half']} cutters make "
            f"half of all cuts; the biggest rise is {mt(h['biggest_rise_mt'], 2)}.\n"
            "* also reports a power station that another corporation reports in full ("
            + " or ".join(sorted({f.replace(" Power Station", "") for f in d["shared_facility"].dropna()}))
            + "), so that station's change counts twice.", 0.95)
    fig.tight_layout(rect=(0, 0, 1, 0.885))
    fig.savefig(path, **SAVE)
    plt.close(fig)


# ---------------------------------------------------------------- report

def renamed_table(renames: pd.DataFrame, latest_s1: pd.Series) -> pd.DataFrame:
    r = renames.assign(scope1_latest_mt=renames["entity_id"].map(latest_s1))
    return r.sort_values(["scope1_latest_mt", "entity_id"], ascending=[False, True], na_position="last",
                         ignore_index=True)


def render(out: dict, renamed: pd.DataFrame, h: dict) -> str:
    by, mv, ee, inten, sus = (out[k] for k in ("change_by_year", "movers", "entries_exits", "intensity",
                                               "suspect_ids"))
    mv = mv.assign(shared_facility=mv["shared_facility_start"].fillna(mv["shared_facility_latest"]))
    f1 = lambda col: col.map(lambda v: f"{v:,.1f}")  # noqa: E731
    s1 = lambda col: col.map(lambda v: f"{v:+,.1f}")  # noqa: E731
    s2 = lambda col: col.map(lambda v: f"{v:+,.2f}")  # noqa: E731
    pct = lambda col: col.map(lambda v: "" if pd.isna(v) else f"{v:+.1f}%")  # noqa: E731
    start, latest = h["start_year"], h["latest_year"]

    year_tbl = pd.DataFrame({
        "Years": by["from_year"] + " to " + by["to_year"].str[-5:],
        "Change (Mt)": s1(by["change_mt"]),
        "In both years": by["continuing"],
        "Their cuts (Mt)": s1(by["continuing_cuts_mt"]), "Their rises (Mt)": s1(by["continuing_rises_mt"]),
        "Their net (Mt)": s1(by["continuing_change_mt"]),
        "Entered": by["entered"], "Entered (Mt)": s1(by["entered_mt"]),
        "Left": by["left"], "Left (Mt)": s1(by["left_mt"]),
    })

    def mover_tbl(d: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({
            "Corporation (latest name)": [n + (f" (was {w})" if isinstance(w, str) else "") +
                                          (" *" if isinstance(s, str) else "")
                                          for n, w, s in zip(d["name"], d["name_in_start_year"], d["shared_facility"])],
            f"{start} (Mt)": f1(d["scope1_start_mt"]), f"{latest} (Mt)": f1(d["scope1_latest_mt"]),
            "Change (Mt)": s2(d["change_mt"]), "Change": pct(d["change_pct"]),
            "Share of all cuts / rises": d["share_of_gross_pct"].map(lambda v: f"{abs(v):.1f}%"),
            "Net energy": pct(d["energy_change_pct"]), "Scope 1 per unit of energy": pct(d["intensity_change_pct"]),
        })
    cuts = mv[mv["change_mt"] < 0].nsmallest(TOP_CUTTERS, "change_mt")
    rises = mv[mv["change_mt"] > 0].nlargest(TOP_RISERS, "change_mt")

    def turnover_tbl(direction: str) -> pd.DataFrame:
        d = ee[ee["direction"] == direction].head(TOP_TURNOVER)
        yr = "first_year_listed" if direction == "entered" else "last_year_listed"
        return pd.DataFrame({
            "Corporation": [n + (" *" if isinstance(s, str) else "") for n, s in zip(d["name"], d["shared_facility"])],
            f"Scope 1 in {latest if direction == 'entered' else start} (Mt)": d["scope1_mt"].map(lambda v: f"{v:.2f}"),
            "First listed" if direction == "entered" else "Last listed": d[yr],
        })
    n_dir = ee["direction"].value_counts()

    inten_tbl = pd.DataFrame({"Year": inten["year"], "Scope 1 (Mt)": f1(inten["scope1_mt"]),
                              "Net energy (PJ)": inten["net_energy_pj"].map(lambda v: f"{v:,.0f}"),
                              "kt CO2-e per PJ": f1(inten["scope1_kt_per_pj"])})
    ren = renamed.head(TOP_RENAMED)
    ren_tbl = pd.DataFrame({"Latest name": ren["latest_name"],
                            f"Scope 1 {latest} (Mt)": ren["scope1_latest_mt"].map(
                                lambda v: "" if pd.isna(v) else f"{v:.2f}"),
                            "Names, with the years each was used": ren["history"]})
    sus_tbl = pd.DataFrame({"Year": sus["year"], "Corporation": sus["name"],
                            "Identifier": sus["id_type"] + " " + sus["id_number"], "Why it is not used": sus["reason"],
                            "Its number in other years": sus["usual_id_for_name"],
                            "Number's owner in other years": sus["other_names"].fillna("")})

    shared = " and ".join(h["shared_movers"])
    dropped = " and ".join(h["shared_dropped"])
    lines = [
        "# Part 2: who is cutting",
        "",
        f"Data: the Clean Energy Regulator's published NGER corporate tables (see [PROFILE.md](PROFILE.md) for the "
        f"source and data quality). Based on Clean Energy Regulator material licensed under a Creative Commons "
        f"Attribution 4.0 licence. Built by `scripts/changes_report.py`; every number below is read from the query "
        f"results in `sql/`. Scope 1 only (a corporation's own direct emissions); controlling corporations only, "
        f"not RTC holders.",
        "",
        "## The question",
        "",
        f"Part 1 found that published scope 1 fell **{-h['change_pct']:.1f}%** from the {start} peak "
        f"({mt(h['from_mt'])}) to {latest} ({mt(h['to_mt'])}). A total like that can fall for two very different "
        f"reasons: the companies in it cut their emissions, or the list of companies changed (some fell below the "
        f"publication threshold, closed, or were bought into another group). The CER says as much: totals change "
        f"between years with \"the number of reporters and facilities that meet the publication threshold\". This "
        f"part follows each corporation from year to year to separate the two, and asks who made the cuts.",
        "",
        "## Following a corporation across years",
        "",
        f"A corporation's row is linked to its rows in other years by its identifier (ABN or ACN), by an ACN that "
        f"is part of an ABN, and by its cleaned name (`nger/entities.py`). From {FIRST_ID_YEAR}, the first year "
        f"with identifiers, the table has **{h['links_rows']:,} corporation rows**, which resolve to "
        f"**{h['links_entities']} corporations**; {h['links_entities_several_years']} of them appear in more "
        f"than one year. **{h['links_entities_several_names']} were published under more than one name** "
        f"(renames, and spelling differences that the cleaned name does not absorb, such as \"C S Energy\" and \"CS Energy\") and are followed "
        f"by their identifier; {h['links_entities_several_ids']} changed identifier and are followed by their "
        f"name. {h['links_rows_without_usable_id']} rows have no usable identifier (an address, \"Not reported\", "
        f"a blank, or one of the {len(sus)} below) and are linked by name only.",
        "",
        f"{len(sus)} identifiers are deliberately **not** used for linking:",
        "",
        md_table(sus_tbl, "llllll"),
        "",
        "The two 2020-21 numbers are each used once by a company that shows a different number in every other "
        "year, and belong to another company's name in other years. Following them would merge unrelated "
        "companies, so those rows are linked by name instead. As a safeguard, the build stops if any two rows "
        "of the same year end up linked into one corporation; none do.",
        "",
        f"The {TOP_RENAMED} largest corporations published under more than one name since {FIRST_ID_YEAR} "
        f"(all {h['renamed_entities']} are in `renamed_entities.csv`):",
        "",
        md_table(ren_tbl, "lrl"),
        "",
        "A corporation here is a legal entity, not a fixed set of power stations, mines or plants. When it buys "
        "or sells a business, its emissions change with it, so a corporation's change can be a purchase or a sale "
        "as well as a real cut. The table cannot separate these.",
        "",
        f"## {start} to {latest}: where the fall came from",
        "",
        f"![Bridge from {start} to {latest}](charts/04_change_bridge.png)",
        "",
        f"- **{h['continuing']} corporations are in the table in both years.** Between them they changed scope 1 "
        f"by **{mt(h['continuing_change_mt'], sign=True)}** ({h['continuing_change_pct']:+.1f}% of their "
        f"{start} emissions): {mt(h['continuing_cuts_mt'], sign=True)} of cuts and "
        f"{mt(h['continuing_rises_mt'], sign=True)} of rises. That is **{h['continuing_share_of_change_pct']:.0f}% "
        f"of the whole fall**, so the fall is not an artefact of companies dropping out of the table.",
        f"- **The list of companies changed a lot, but it nets out.** {h['entered']} corporations entered "
        f"({mt(h['entered_mt'], sign=True)}) and {h['left']} left ({mt(h['left_mt'], sign=True)}), a net "
        f"{mt(h['turnover_net_mt'], sign=True)}. Some of this is the same assets under a new controlling "
        f"corporation (see below), which the table cannot show directly.",
        f"- **Cuts are concentrated; rises are spread out.** {h['cut']} of the {h['continuing']} cut and "
        f"{h['rose']} rose. The 5 biggest cutters made **{h['top5_cut_share']:.1f}%** of all cuts and the 10 "
        f"biggest {h['top10_cut_share']:.1f}%; {h['cutters_for_half']} corporations make half. The biggest single "
        f"rise was {mt(h['biggest_rise_mt'], 2)} ({h['biggest_riser']}).",
        "",
        "## Year by year",
        "",
        f"The same split for each pair of years from {FIRST_ID_YEAR}. In {h['years_continuing_fell']} of the "
        f"{h['year_pairs']} pairs, corporations in the table both years cut more than they added, including every "
        f"pair from {h['continuing_cut_every_pair_from']} on.",
        "",
        md_table(year_tbl, "lrrrrrrrrr"),
        "",
        "## Who cut and who rose",
        "",
        f"![Biggest cuts and rises](charts/05_movers.png)",
        "",
        f"The {TOP_CUTTERS} biggest cuts, {start} to {latest} (all {h['continuing']} corporations are in "
        f"`movers.csv`). \"Share of all cuts\" is the share of the {mt(-h['continuing_cuts_mt'])} cut by all "
        f"corporations that cut (for rises, of the {mt(h['continuing_rises_mt'])} added by all that rose). Net energy is the table's net energy consumed (energy used minus the energy "
        f"content of fuels and energy commodities produced, as the CER defines it).",
        "",
        md_table(mover_tbl(cuts), "lrrrrrrr"),
        "",
        f"The {TOP_RISERS} biggest rises:",
        "",
        md_table(mover_tbl(rises), "lrrrrrrr"),
        "",
        f"\\* **Callide C is in the figures of both {shared}, and moved.** Each corporation with operational control "
        f"of Callide C reports the whole station (Part 1). In {latest}, the second report of Callide C came from "
        f"{', '.join(h['shared_entrants'])}, a corporation new to the table, and no longer from {dropped}. "
        f"So part of {dropped}'s cut is the station moving to another corporation's report, not a "
        f"cut, and any change in Callide C's own emissions is counted twice. APA Infrastructure (then APT "
        f"Pipelines) shared Daandine in {start} in the same way. The next step sizes both from the CER's "
        f"power-station data.",
        "",
        f"**Most big cuts moved in step with energy use.** For {h['top10_in_step']} of the 10 biggest cutters, "
        f"scope 1 per unit of net energy changed by less than 10%: they used less energy, rather than emitting "
        f"less for the energy they used. For the other {10 - h['top10_in_step']} "
        f"({', '.join(h['top10_not_in_step'])}) the ratio moved by more than 10%; the table does not say why.",
        "",
        "## Corporations entering and leaving",
        "",
        f"{n_dir.get('entered', 0)} corporations are in the table in {latest} but not {start}, and "
        f"{n_dir.get('left', 0)} the other way round (all in `entries_exits.csv`). A corporation leaves when it "
        f"falls below the publication threshold, stops operating, or is bought into another group; the table "
        f"does not say which. Several names on both lists share a brand (ConocoPhillips, Viva Energy), which "
        f"points to restructures rather than new or closed operations.",
        "",
        f"Largest entering (scope 1 in {latest}):",
        "",
        md_table(turnover_tbl("entered"), "lrr"),
        "",
        f"Largest leaving (scope 1 in {start}):",
        "",
        md_table(turnover_tbl("left"), "lrr"),
        "",
        "## Energy and emissions intensity",
        "",
        f"Across all published corporations, scope 1 per petajoule of net energy consumed was "
        f"{h['period_intensity_start']:.1f} kt in {start} and {h['intensity_last']:.1f} kt in {latest} "
        f"({h['period_intensity_change_pct']:+.1f}%), while net energy fell {-h['period_energy_change_pct']:.1f}%. "
        f"Over the longer run the ratio is back where it started: {h['intensity_first']:.1f} kt per PJ in "
        f"{h['intensity_first_year']}, a high of {h['intensity_max']:.1f} in {h['intensity_max_year']}, and "
        f"{h['intensity_last']:.1f} in {h['intensity_last_year']}. Net energy subtracts the energy a corporation produces, so for a "
        f"power station it is roughly fuel burned minus electricity produced; the ratio is a rough guide, not an "
        f"efficiency measure.",
        "",
        md_table(inten_tbl, "lrrr"),
        "",
        "## What it means for the business",
        "",
        f"- **The fall is not a change in who reports.** A bank, investor or sustainability team can read "
        f"the {-h['change_pct']:.0f}% fall since {start} as change at companies that are still reporting "
        f"({mt(h['continuing_change_mt'], sign=True)}); companies entering and leaving the table net to "
        f"{mt(h['turnover_net_mt'], sign=True)}. Some of that change is assets changing hands rather than cuts: "
        f"{', '.join(h['shared_entrants'])}, which reports Callide C, entered with "
        f"{mt(h['shared_entrants_mt'])} in {latest}. The next step nets out the double-counted stations.",
        f"- **A handful of companies made it.** {h['cutters_for_half']} corporations made half of all cuts, led by "
        f"{h['biggest_cutter']} ({mt(h['biggest_cut_mt'], 1, sign=True)}). A portfolio's progress depends on "
        f"whether it holds those few, not on the average company: {h['rose']} of {h['continuing']} continuing "
        f"corporations emitted more in {latest} than in {start}.",
        f"- **Mostly less energy used, not cleaner energy use.** {h['top10_in_step']} of the 10 biggest cuts came "
        f"with a similar fall in energy use, and across all corporations emissions per unit of energy fell only "
        f"{-h['period_intensity_change_pct']:.1f}% against a {-h['period_energy_change_pct']:.1f}% fall in energy. "
        "An investor should ask whether a company's cut comes from lower output or from cleaner processes: "
        "the first can reverse if output rises.",
        "- **Check before crediting a company.** A corporation's change can include buying, selling or "
        "re-reporting assets (as with Callide C). Engagement and lending teams should ask which facilities "
        "explain a company's change before treating it as a reduction.",
        "",
        "## Limits",
        "",
        "- Linking by name can miss a corporation that changed both its name and its identifier in the same year, "
        f"and could join two companies that used the same name in different years. The "
        f"{h['links_entities_several_ids']} corporations joined across a change of identifier were checked by hand.",
        "- Purchases, sales and restructures are inside a corporation's change and in the entering/leaving "
        "figures; the corporate table cannot separate them. Changes to the NGER measurement rules between years "
        "are also inside the figures.",
        "- Callide C (and Daandine until 2021-22) are in two corporations' figures, so their changes count twice; "
        "sized in the next step.",
        "- Net energy for energy producers subtracts what they produce, so emissions per unit of net energy is "
        "only a rough guide to efficiency.",
        "",
    ]
    return "\n".join(lines)


def compute(db_path: Path = source.DB_PATH) -> tuple[dict, pd.DataFrame, dict]:
    con = C.connect(db_path)
    try:
        out = C.run_all(con)
        ents = con.execute("SELECT * FROM entities").df()
        latest_s1 = con.execute("SELECT entity_id, scope1_t / 1e6 AS s FROM entity_years WHERE year = ?",
                                [source.LATEST_YEAR]).df().set_index("entity_id")["s"]
    finally:
        con.close()
    filings = load.load_all()
    renames = E.entity_name_history(filings, ents, FIRST_ID_YEAR)
    renamed = renamed_table(renames, latest_s1)
    out["renamed_entities"] = renamed
    h = C.headline(out, E.link_summary(filings, ents, FIRST_ID_YEAR), renames)
    return out, renamed, h


def write(out: dict, renamed: pd.DataFrame, h: dict) -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "CHANGES.md").write_text(render(out, renamed, h))
    for name in CSV_NAMES:
        out[name].to_csv(RESULTS / f"{name}.csv", index=False)
    chart_bridge(h, CHARTS / "04_change_bridge.png")
    chart_movers(out["movers"], h, CHARTS / "05_movers.png")


def main() -> int:
    build.build()
    out, renamed, h = compute()
    write(out, renamed, h)
    print(f"wrote {RESULTS / 'CHANGES.md'}: {h['start_year']} to {h['latest_year']}, "
          f"{mt(h['change_mt'], sign=True)}, continuing {mt(h['continuing_change_mt'], sign=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
