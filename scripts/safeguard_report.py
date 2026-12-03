"""Part 3: sectors and the Safeguard Mechanism. Writes results/SAFEGUARD.md, its CSVs and charts 07-10.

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
from nger import build, owners as OW, safeguard as SG, sectors as S, source  # noqa: E402
from scripts.profile_report import (BLUE, INK, INK_2, MUTED, ORANGE, SAVE, _clean_axes, _titles,  # noqa: E402
                                    md_table)

RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"
TOP_FACILITIES = 15
TOP_CORPS = S.TOP_CORPS
OVER_SCOPE1_NOTE = ("The likely reasons are a facility whose control changed during the year, so that part of "
                    "its year is in another corporation's total, or a report resubmitted between the two tables' "
                    "publication dates. Neither table says which.")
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


def chart_gap_bridge(h: dict, path: Path) -> None:
    """Waterfall: the scheme's gap against baselines (before units), first year to latest, by cause."""
    steps = [("Baselines fell\n(same facilities)", h["baseline_effect_mt"]),
             ("Emissions change\n(same facilities)", h["emissions_effect_mt"]),
             (f"{h['left_sites']} facilities\nleft the scheme", h["gap_left_mt"]),
             (f"{h['entered_sites']} facilities\nentered", h["gap_entered_mt"])]
    if h["other_same_site_mt"]:
        steps.insert(2, ("Same facilities,\nno baseline in a year", h["other_same_site_mt"]))
    fig, ax = plt.subplots(figsize=(10, 5.0))
    pad = 0.12
    ax.bar(0, h["gap_first_mt"], color=MUTED, width=0.62)
    ax.text(0, max(h["gap_first_mt"], 0) + pad, mt(h["gap_first_mt"], 2, True), ha="center", fontsize=9.5, color=INK)
    level = h["gap_first_mt"]
    for i, (_label, v) in enumerate(steps, start=1):
        ax.bar(i, abs(v), bottom=level + min(v, 0), color=ORANGE if v > 0 else BLUE, width=0.62)
        ax.text(i, level + max(v, 0) + pad, mt(v, 2, True), ha="center", fontsize=9.5, color=INK)
        ax.plot([i - 1 + 0.31, i - 0.31], [level, level], color=INK_2, linewidth=0.8)
        level += v
    last = len(steps) + 1
    ax.plot([last - 1 + 0.31, last - 0.31], [level, level], color=INK_2, linewidth=0.8)
    ax.bar(last, h["gap_latest_mt"], color=MUTED, width=0.62)
    ax.text(last, h["gap_latest_mt"] + pad, mt(h["gap_latest_mt"], 2, True), ha="center", fontsize=9.5, color=INK)
    ax.axhline(0, color=INK_2, linewidth=0.8)
    ax.set_xticks(range(last + 1))
    ax.set_xticklabels([h["first_year"]] + [s[0] for s in steps] + [h["latest_year"]], fontsize=8.8)
    ax.set_ylim(min(0, h["gap_first_mt"]) - 0.4, h["gap_latest_mt"] * 1.12)
    ax.set_ylabel("Emissions minus baselines, Mt CO2-e")
    _clean_axes(ax, "y")
    _titles(fig, f"{h['baseline_effect_share_pct']:.0f}% of the widening gap is baselines falling at the same "
                 f"facilities, {h['first_year']} to {h['latest_year']}",
            f"Safeguard facilities' covered emissions plus ACCUs issued, minus baselines, before carbon units "
            f"(orange widens the gap, blue narrows it).\n{h['same_sites']} facilities are in the scheme both "
            f"years; their emissions on this measure changed by {mt(h['emissions_effect_mt'], 2, True)}.", 0.935)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    fig.savefig(path, **SAVE)
    plt.close(fig)


def and_list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def short_name(name: str) -> str:
    """Corporate-table names without the legal suffix, for chart labels."""
    for suf in (" PTY LIMITED", " PTY LTD", " PTY. LTD.", " LIMITED", " LTD"):
        if name.endswith(suf):
            return name[: -len(suf)]
    return name


def chart_corp_exposure(ex: pd.DataFrame, h: dict, path: Path) -> None:
    """The biggest corporations by scope 1, split into covered emissions at their Safeguard facilities and the rest."""
    d = ex.iloc[::-1].reset_index(drop=True)              # largest at the top
    y = list(range(len(d)))
    rest = d["scope1_mt"] - d["safeguard_covered_mt"]
    fig, ax = plt.subplots(figsize=(10, 7.4))
    ax.barh(y, d["safeguard_covered_mt"], color=BLUE, height=0.66, label="Covered emissions at its Safeguard facilities")
    ax.barh(y, rest.clip(lower=0), left=d["safeguard_covered_mt"], color=MUTED, height=0.66,
            label="Rest of its scope 1")
    for i, r in d.iterrows():
        ax.text(r["scope1_mt"] + 0.3, i, f"{r['share_in_safeguard_pct']:.0f}%", va="center", ha="left",
                fontsize=8.4, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([short_name(n) for n in d["corporation"]], fontsize=8.2, color=INK)
    ax.set_xlim(0, d["scope1_mt"].max() * 1.08)
    ax.set_xlabel("Scope 1, million tonnes CO2-e (label: share at Safeguard facilities)")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    _clean_axes(ax, "x")
    lead = ("All" if h["exposure_low_power"] == h["exposure_low"]
            else f"{h['exposure_low_power']} of the {h['exposure_low']}")
    _titles(fig, f"{h['exposure_low']} of the {h['exposure_n']} biggest emitters have under {S.LOW_SHARE_PCT}% of "
                 f"scope 1 at Safeguard facilities, {h['latest_year']}",
            f"The {h['exposure_n']} corporations with the most scope 1 in the corporate table, and the covered "
            f"emissions of the Safeguard facilities linked to them (section 7).\n{lead} under "
            f"{S.LOW_SHARE_PCT}% report {S.POWER_SHARE_PCT}%+ of their scope 1 at power stations; grid-connected "
            "stations share one sector-wide baseline instead.", 0.94)
    fig.tight_layout(rect=(0, 0, 1, 0.915))
    fig.savefig(path, **SAVE)
    plt.close(fig)


# ---------------------------------------------------------------- report

STATE_NAMES = {"QLD": "Queensland", "WA": "Western Australia", "NSW": "New South Wales", "VIC": "Victoria",
               "SA": "South Australia", "TAS": "Tasmania", "NT": "the Northern Territory"}
STATUS_LABELS = {
    "entered: new to the table": "Entered: new to the table",
    "entered: rose above threshold": "Entered: rose above the 100,000 t threshold",
    "left: not in the table": "Left: not in the latest table",
    "left: fell below threshold": "Left: fell below the threshold (58B eligible facility)",
}


def site_section(out: dict, h: dict) -> list[str]:
    """Section 5: the same facilities in both years."""
    first, latest = h["first_year"], h["latest_year"]
    sites, br, links = out["safeguard_sites"], out["safeguard_sector_bridge"], out["safeguard_site_links"]
    n_punct = int((links["link_rule"] == SG.RULE_PUNCT).sum())
    by_status = sites.groupby("status")["covered_change_mt"].agg(["size", "sum"])
    rows = [(f"Covered emissions, {first}", "", br.iloc[-1]["covered_start_mt"]),
            ("Change at facilities in the scheme both years", h["same_sites"], h["same_sites_change_mt"])]
    rows += [(STATUS_LABELS[s], int(by_status.loc[s, "size"]), by_status.loc[s, "sum"])
             for s in STATUS_LABELS if s in by_status.index]
    rows.append((f"Covered emissions, {latest}", "", br.iloc[-1]["covered_latest_mt"]))
    cov_tbl = pd.DataFrame({"": [r[0] for r in rows], "Facilities": [r[1] for r in rows],
                            "Mt": [f"{v:,.2f}" if i in (0, len(rows) - 1) else f"{v:+,.2f}"
                                   for i, (_a, _b, v) in enumerate(rows)]})
    gap_rows = [(f"Emissions minus baselines, {first}", h["gap_first_mt"]),
                ("Baselines fell at the same facilities", h["baseline_effect_mt"]),
                ("Emissions change at the same facilities (covered + ACCUs issued)", h["emissions_effect_mt"])]
    if h["other_same_site_mt"]:
        gap_rows.append(("Same facilities without a baseline in one year", h["other_same_site_mt"]))
    gap_rows += [("Facilities that left the scheme", h["gap_left_mt"]),
                 ("Facilities that entered the scheme", h["gap_entered_mt"]),
                 (f"Emissions minus baselines, {latest}", h["gap_latest_mt"])]
    gap_tbl = pd.DataFrame({"": [r[0] for r in gap_rows], "Mt": [f"{r[1]:+,.2f}" for r in gap_rows]})
    sec = br[br["sector"] != "All sectors"]
    secs_i = sec.set_index("sector")
    other_rises = secs_i.loc[(secs_i["same_sites_change_mt"] > 0) & (secs_i.index != "Coal mining"),
                             "same_sites_change_mt"]
    base_rose = list(secs_i.index[secs_i["baseline_effect_mt"] < 0])
    sec_tbl = pd.DataFrame({
        "Sector": sec["sector"],
        "Same facilities": sec["same_sites"],
        "Their covered change": [f"{m:+,.2f} Mt ({p:+.1f}%)" for m, p in zip(sec["same_sites_change_mt"],
                                                                         sec["same_sites_change_pct"])],
        "Cut / rose": [f"{a} / {b}" for a, b in zip(sec["same_sites_cut"], sec["same_sites_rose"])],
        "Entered (Mt)": sec["entered_mt"].map(lambda v: f"{v:+,.2f}"),
        "Left (Mt)": sec["left_mt"].map(lambda v: f"{v:+,.2f}"),
        "Gap from baselines (Mt)": sec["baseline_effect_mt"].map(lambda v: f"{v:+,.2f}"),
        "Gap from emissions (Mt)": sec["emissions_effect_mt"].map(lambda v: f"{v:+,.2f}"),
        "Crossed above / below": [f"{a} / {b}" for a, b in zip(sec["crossed_above"], sec["crossed_below"])],
    })
    fell = sites[sites["status"] == "left: fell below threshold"].sort_values("covered_start_mt", ascending=False)
    gone = sites[sites["status"] == "left: not in the table"].sort_values("covered_start_mt", ascending=False)
    acc = out["_same_site_accus"]
    hand = links[links["link_rule"] == SG.RULE_HAND]
    nl = out["_not_linked"]
    left_gap = sites[sites["status"].str.startswith("left")]
    biggest_headroom_left = left_gap.nsmallest(1, "gap_start_mt").iloc[0]
    lines = [
        "## 5. The same facilities in both years",
        "",
        f"Section 3 compares each year's facilities. Here each facility is followed from {first} to {latest}, so a "
        "sector's change splits into what happened at the same facilities and what came from facilities entering or "
        "leaving the scheme.",
        "",
        f"**Following facilities.** Most keep their name. {n_punct} names differ only in punctuation (an en dash for "
        f"a hyphen) and are matched on letters and digits. {len(hand)} more facility names are linked by hand in "
        "[`data/reference/safeguard_facility_links.csv`](../data/reference/safeguard_facility_links.csv), each with "
        "its reason: names changed after a sale (Blackwater and Daunia, which moved from BMA to Whitehaven), a "
        "misspelling (\"Collinsvile\"), a company name used as the facility name (Kestrel), Rio Tinto's Gudai-Darri "
        "mine listed under its former name Koodaideri (source in the file), and Fisherman's Landing, reported as two "
        f"facilities in {latest} and followed as one. Every linked name is in `safeguard_site_links.csv`; every "
        "facility and its change is in `safeguard_sites.csv`.",
    ]
    for r in nl.itertuples():
        lines += ["", f"Not linked: {r.facility_from} ({r.year_from}) and {r.facility_to} ({r.year_to}). {r.reason}"]
    lines += [
        "",
        "### Covered emissions",
        "",
        md_table(cov_tbl, "lrr"),
        "",
        f"The facilities in the scheme both years cut covered emissions by only {pct(-h['same_sites_change_pct'])} "
        f"({h['same_sites_cut']} cut, {h['same_sites_rose']} rose). Most of the fall in the scheme total comes from "
        f"facilities leaving ({mt(h['left_mt'], 2, True)}, against {mt(h['entered_mt'], 2, True)} from facilities "
        f"entering). {h['left_threshold']} of those leaving fell below the 100,000 t threshold and stayed in the table as "
        f"58B eligible facilities. They had {mt(h['fell_mt'], 2)} of covered emissions in {first} and "
        f"{mt(h['fell_still_mt'], 2)} in {latest}, so their emissions did fall, by {mt(h['fell_mt'] - h['fell_still_mt'], 2)}. "
        f"The biggest were {', '.join(fell['site_name'].head(2))} and {fell['site_name'].iloc[2]}; the table does "
        "not say why. "
        f"The other {len(gone)} are not in the {latest} table at all (the biggest, {gone['site_name'].iloc[0]}, "
        f"{mt(gone['covered_start_mt'].iloc[0], 2)}).",
        "",
        "### Position against baselines",
        "",
        md_table(gap_tbl, "lr"),
        "",
        "![What widened the gap against baselines](charts/09_safeguard_gap_bridge.png)",
        "",
        f"Almost all of the widening is baselines falling at facilities that were there both years. Their covered "
        f"emissions fell {mt(-h['same_sites_change_mt'], 2)}, but ACCUs issued to them for abatement at the facility "
        f"rose from {acc[first]:.2f} million to {acc[latest]:.2f} million, and the scheme adds those back (abatement "
        "credited as ACCUs is not also a cut against the baseline). On that measure their emissions changed by "
        f"{mt(h['emissions_effect_mt'], 2, True)}. Facilities that left had been net below their baselines, so their "
        f"exit removed {mt(h['gap_left_mt'], 2)} of net headroom from the total (the most: "
        f"{biggest_headroom_left['site_name']}, {mt(-biggest_headroom_left['gap_start_mt'], 2)}).",
        "",
        "### By sector",
        "",
        md_table(sec_tbl, "lrrrrrrrr"),
        "",
        f"Coal mining had the biggest rise at the same facilities: {mt(h['coal_same_sites_mt'], 2, True)} "
        f"({pct(h['coal_same_sites_pct'], sign=True)}), masked in section 3 by the mines that left "
        f"({mt(secs_i.loc['Coal mining', 'left_mt'], 2, True)}). The only other sectors whose same facilities rose "
        f"were {' and '.join(f'{s.lower()} ({mt(v, 2, True)})' for s, v in other_rises.items())}. Oil and gas "
        f"extraction cut {mt(-h['oilgas_same_sites_mt'], 2)} ({pct(h['oilgas_same_sites_pct'], sign=True)}) at the "
        f"same facilities, less than its baselines fell ({mt(secs_i.loc['Oil and gas extraction', 'baseline_effect_mt'], 2)}). "
        "Gap columns: the change in emissions minus baselines at the same facilities, split into the part from "
        "baselines changing and the part from emissions (covered + ACCUs issued) changing; positive widens the gap. "
        + (f"Baselines at the same facilities rose slightly in {len(base_rose)} "
           f"sector{'s' if len(base_rose) > 1 else ''} ({'; '.join(s.lower() for s in base_rose)}). "
           if base_rose else "")
        + "Crossed above / below: facilities that moved from below their baseline to above it, and back.",
        "",
    ]
    return lines


def state_section(out: dict, h: dict) -> list[str]:
    """Section 6: states and territories, latest year."""
    st = out["safeguard_states"]
    first, latest = h["first_year"], h["latest_year"]
    sl, s0 = st[st["year"] == latest], st[st["year"] == first].set_index("state")
    tbl = pd.DataFrame({
        "State": sl["state"], "Facilities": sl["facilities"],
        "Covered (Mt)": sl["covered_mt"].map(lambda v: f"{v:,.2f}"),
        "Share": sl["covered_share_pct"].map(lambda v: f"{v:.0f}%"),
        "Methane": sl["methane_pct"].map(lambda v: f"{v:.0f}%"),
        "Net (Mt)": sl["net_gap_mt"].map(lambda v: f"{v:+,.2f}"),
        "Above baseline": [f"{a} ({p:.0f}%)" for a, p in zip(sl["above"], sl["above_pct"])],
        "Shortfall (Mt)": sl["shortfall_mt"].map(lambda v: f"{v:,.2f}"),
        "Share of shortfall": sl["shortfall_share_pct"].map(lambda v: f"{v:.0f}%"),
        f"Shortfall {first} (Mt)": [f"{s0.loc[s, 'shortfall_mt']:,.2f}" if s in s0.index else "-"
                                    for s in sl["state"]],
        "Headroom (Mt)": sl["headroom_mt"].map(lambda v: f"{v:,.2f}"),
        "Biggest sector": [f"{s} ({p:.0f}%)" for s, p in zip(sl["top_sector"], sl["top_sector_pct"])],
    })
    sli = sl.set_index("state")
    both = [s for s in sli.index if s in s0.index]
    head_drop = max(both, key=lambda s: s0.loc[s, "headroom_mt"] - sli.loc[s, "headroom_mt"])
    top = h["top_short_state"]
    return [
        f"## 6. States and territories, {latest}",
        "",
        md_table(tbl, "lrrrrrrrrrrl"),
        "",
        f"{STATE_NAMES.get(top, top)} has {sli.loc[top, 'shortfall_share_pct']:.0f}% of the shortfall with "
        f"{sli.loc[top, 'covered_share_pct']:.0f}% of covered emissions: its shortfall went from "
        f"{mt(s0.loc[top, 'shortfall_mt'], 2)} to {mt(sli.loc[top, 'shortfall_mt'], 2)}, and "
        f"{sli.loc[top, 'top_sector'].lower()} is {sli.loc[top, 'top_sector_pct']:.0f}% of its covered emissions. "
        f"{STATE_NAMES.get(h['top_covered_state'], h['top_covered_state'])} has the most covered emissions "
        f"({sli.loc[h['top_covered_state'], 'covered_share_pct']:.0f}%), mostly "
        f"{sli.loc[h['top_covered_state'], 'top_sector'].lower()}. The biggest fall in headroom was in "
        f"{STATE_NAMES.get(head_drop, head_drop)}, from {mt(s0.loc[head_drop, 'headroom_mt'], 2)} to "
        f"{mt(sli.loc[head_drop, 'headroom_mt'], 2)}. \"National\" is how the table lists transport facilities "
        "that run across states (airlines, rail freight); a facility listed in two states is its own row.",
        "",
    ]


def owner_section(out: dict, h: dict) -> list[str]:
    """Section 7: the controlling corporations behind the Safeguard facilities."""
    m, cp = out["safeguard_owner_match"], out["safeguard_corporations"]
    first, latest = h["first_year"], h["latest_year"]
    m_tbl = pd.DataFrame({
        "Year": m["year"], "Linked by": m["how"].str.capitalize(), "Responsible emitters": m["emitters"],
        "Facility rows": m["rows"], "Covered (Mt)": m["covered_mt"].map(lambda v: f"{v:,.2f}"),
        "Share of covered": m["covered_share_pct"].map(lambda v: f"{v:.1f}%"),
    })
    cl = cp[cp["year"] == latest].head(TOP_CORPS)
    c_tbl = pd.DataFrame({
        "Corporation": cl["corporation"], "Facilities": cl["facilities"],
        "Covered (Mt)": cl["covered_mt"].map(lambda v: f"{v:,.2f}"),
        "Share of its scope 1": cl["share_of_scope1_pct"].map(lambda v: f"{v:.0f}%"),
        "Methane": cl["methane_pct"].map(lambda v: f"{v:.0f}%"),
        "Shortfall (Mt)": cl["shortfall_mt"].map(lambda v: f"{v:,.2f}"),
        "Headroom (Mt)": cl["headroom_mt"].map(lambda v: f"{v:,.2f}"),
        "Net (Mt)": cl["net_gap_mt"].map(lambda v: f"{v:+,.2f}"),
    })
    ex = out["safeguard_corp_exposure"]
    e_tbl = pd.DataFrame({
        "Rank": ex["rank"], "Corporation": ex["corporation"], "Scope 1 (Mt)": ex["scope1_mt"].map(lambda v: f"{v:,.2f}"),
        "At Safeguard facilities (Mt)": ex["safeguard_covered_mt"].map(lambda v: f"{v:,.2f}"),
        "Share": ex["share_in_safeguard_pct"].map(lambda v: f"{v:.0f}%"),
        "Facilities": ex["safeguard_facilities"],
        "At power stations": ex["share_at_power_stations_pct"].map(lambda v: f"{v:.0f}%"),
    })
    low = ex[ex["share_in_safeguard_pct"] < S.LOW_SHARE_PCT]
    low_other = [short_name(n) for n in low.loc[low["share_at_power_stations_pct"] < S.POWER_SHARE_PCT, "corporation"]]
    high = [short_name(n) for n in ex.loc[ex["share_in_safeguard_pct"] >= S.HIGH_SHARE_PCT, "corporation"]]
    low_power_lead = (f"All {h['exposure_low']}" if h["exposure_low_power"] == h["exposure_low"]
                      else f"{h['exposure_low_power']} of the {h['exposure_low']}")
    un = out["safeguard_unlinked"]
    unl = un[un["year"] == latest].head(5)
    over = cp[cp["covered_above_scope1"]]
    lines = [
        "## 7. The corporations behind the facilities",
        "",
        "The Safeguard table names each facility's *responsible emitter*, the company with operational control, "
        "often an operating subsidiary (\"Hamersley Iron Pty. Limited\"). Parts 1 and 2 follow *controlling "
        "corporations*, the top Australian company of each group (\"RIO TINTO LIMITED\"). Neither table carries the "
        "other's identifier, so each year's responsible emitters are linked to that year's corporate table "
        "(`nger/owners.py`) by the same name, or by a hand-checked link in "
        "[`data/reference/safeguard_emitter_links.csv`](../data/reference/safeguard_emitter_links.csv) with its "
        "evidence: the group's name in the emitter's or facility's name, or a published ownership source (annual "
        "reports, ASX announcements, company sites). Links are made per year, because ownership changes: "
        "Appin and Dendrobium (Illawarra Metallurgical Coal) are South32's in "
        f"{first} and Golden M NSW's in {latest}. No link is made from matching figures alone.",
        "",
        "Every link is checked against the corporate table. Covered emissions are part of scope 1, so a "
        "corporation's linked covered emissions should not be more than the scope 1 it published; a hand link that "
        f"puts a corporation more than {OW.SCOPE1_TOLERANCE:.0%} over stops the build. "
        + (("Corporation-years over their scope 1: " + "; ".join(f"{c} in {y}" for y, c in over[["year", "corporation"]].values)
            + ". " + OVER_SCOPE1_NOTE) if len(over) else "None is over."),
        "",
        md_table(m_tbl, "llrrrr"),
        "",
        f"### The {TOP_CORPS} corporations with the most covered emissions, {latest}",
        "",
        md_table(c_tbl, "lrrrrrrr"),
        "",
        f"{h['owner_corps_latest']} corporations have Safeguard facilities in {latest}. Grouped by corporation, "
        f"the Safeguard is more concentrated than by facility: the {TOP_CORPS} biggest corporations have "
        f"{h['owner_top_corps_covered_pct']:.0f}% of covered emissions, and the {TOP_CORPS} with the biggest "
        f"shortfalls have {h['owner_top_corps_shortfall_pct']:.0f}% of the shortfall (the {TOP_CORPS} biggest "
        f"facilities: {h['top10_shortfall_share_pct']:.0f}%, section 4). All shares are of the whole scheme, "
        "including facilities not linked to a corporation. The biggest shortfall is "
        f"{h['owner_top_short_corp']}'s ({mt(h['owner_top_short_corp_mt'], 2)}). "
        f"{h['owner_corps_short_covered_by_own_headroom']} corporations had a facility above its baseline but were "
        "at or below their baselines across all their facilities: on paper, the headroom of their other "
        "facilities would cover it, if those facilities earn SMCs for it. Net = shortfall minus headroom, before carbon units.",
        "",
        f"### How much of the biggest emitters' scope 1 faces a Safeguard baseline, {latest}",
        "",
        "![Share of the biggest corporations' scope 1 at Safeguard facilities](charts/10_safeguard_corp_exposure.png)",
        "",
        md_table(e_tbl, "rlrrrrr"),
        "",
        f"Of the {h['exposure_n']} corporations with the most scope 1, {h['exposure_low']} have under "
        f"{S.LOW_SHARE_PCT}% of it at Safeguard facilities and {h['exposure_high']} have {S.HIGH_SHARE_PCT}% or "
        f"more. Together {pct(h['exposure_share_pct'], 0)} of their {mt(h['exposure_scope1_mt'])} is at Safeguard "
        f"facilities. {low_power_lead} with under {S.LOW_SHARE_PCT}% report "
        f"{S.POWER_SHARE_PCT}% or more of their scope 1 at power stations (the CER's power-station table, Part 2): "
        "electricity generators, whose grid-connected stations come under the sector-wide baseline, not facility "
        f"baselines" + (f"; the other{'s are' if len(low_other) > 1 else ' is'} {', '.join(low_other)}"
                        if low_other else "") + ". "
        f"The {h['exposure_high']} with {S.HIGH_SHARE_PCT}% or more are {and_list(high)}. Across the corporate "
        f"table, the linked facilities hold {pct(h['owner_linked_share_of_corp_scope1_pct'], 0)} of all "
        f"corporations' scope 1 in {latest}.",
        "",
        "The corporations are as the corporate table publishes them, and it lists some groups under more than one "
        "controlling corporation: Rio Tinto's Queensland Alumina and Tomago stakes are reported by RTA Holdco "
        "Australia 5 and Pechiney Consolidated Australia, both wholly-owned Rio Tinto companies, not by Rio Tinto "
        "Limited.",
        "",
        f"### Not linked, {latest}",
        "",
        f"{h['unlinked_latest']} responsible emitters ({mt(h['unlinked_latest_mt'], 2)} covered) are not linked. "
        "The largest: " + "; ".join(f"{r.emitter} ({r.covered_mt:.2f} Mt)" for r in unl.itertuples())
        + ". Two are left unlinked on purpose. Hunter Valley Operations (HV Operations) is a joint venture of Yancoal "
        "(51%) and Glencore (49%) under its own management, and neither table shows which partner reports it. "
        "Delta's colliery (Chain Valley in 2023-24, listed as \"Vales Point Power Station\" in 2024-25) belongs to "
        "Sev.en Global Investments, but Sev.en's published scope 1 is within 0.02 Mt of its Vales Point power "
        "station's alone in both years, which leaves no room for the colliery's 0.56-0.59 Mt. The rest are mostly mid-sized mines and plants "
        "owned by a group whose name they do not carry, each of which would need its own ownership source. All "
        "are listed in `safeguard_unlinked.csv`.",
        "",
    ]
    return lines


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
        f"{od_sectors.get('Coal mining', 0)} are coal mines. At the mines in the scheme both years, covered "
        f"emissions rose {pct(h['coal_same_sites_pct'])} ({mt(h['coal_same_sites_mt'], 2)}).",
        f"- **Most of the fall in covered emissions is facilities leaving the scheme, not cuts.** The "
        f"{h['same_sites']} facilities in the scheme both years changed their covered emissions by "
        f"{mt(h['same_sites_change_mt'], 2, True)} ({pct(h['same_sites_change_pct'], sign=True)}). The "
        f"{h['left_sites']} that left took {mt(-h['left_mt'], 2)} out of the total ({h['left_threshold']} of them "
        f"by falling below the 100,000 t threshold) and the {h['entered_sites']} that entered added "
        f"{mt(h['entered_mt'], 2)}: a net {mt(-h['turnover_mt'], 2)} of the {mt(-h['covered_change_mt'], 2)} fall "
        "(section 5).",
        f"- **The gap is widening because baselines fall, not because emissions rise.** Of the "
        f"{mt(h['gap_change_mt'], 2, True)} change in the scheme's position against its baselines, "
        f"{mt(h['baseline_effect_mt'], 2, True)} ({h['baseline_effect_share_pct']:.0f}%) is baselines falling at the "
        f"same facilities; their emissions on the baseline measure changed by {mt(h['emissions_effect_mt'], 2, True)}. "
        f"{h['crossed_above']} facilities went from below their baseline to above it, {h['crossed_below']} the "
        "other way.",
        f"- **{STATE_NAMES.get(h['top_short_state'], h['top_short_state'])} carries "
        f"{h['top_short_state_share_pct']:.0f}% of the shortfall** ({mt(h['top_short_state_mt'], 2)}) with "
        f"{h['top_short_state_covered_share_pct']:.0f}% of covered emissions; "
        f"{h['top_short_state_sector'].lower()} is its biggest sector. "
        f"{STATE_NAMES.get(h['top_covered_state'], h['top_covered_state'])} has the most covered emissions "
        f"({h['top_covered_state_share_pct']:.0f}%) (section 6).",
        f"- **Ten corporations hold {h['owner_top_corps_covered_pct']:.0f}% of the scheme's covered emissions.** Linking each facility's "
        f"responsible emitter to the "
        f"corporations of Parts 1 and 2 covers {pct(h['owner_linked_pct'][latest], 0)} of {latest}'s covered "
        f"emissions. The {TOP_CORPS} biggest corporations have {h['owner_top_corps_covered_pct']:.0f}% of covered "
        f"emissions, and the {TOP_CORPS} with the biggest shortfalls {h['owner_top_corps_shortfall_pct']:.0f}% of "
        f"the shortfall. Of the {h['exposure_n']} biggest corporate emitters, the {h['exposure_low']} with under "
        f"{S.LOW_SHARE_PCT}% of their scope 1 at Safeguard facilities "
        + ("are all electricity generators, " if h["exposure_low_power"] == h["exposure_low"] else
           f"include {h['exposure_low_power']} electricity generators, ")
        + f"whose grid-connected power stations come under the sector-wide baseline; {h['exposure_high']} have "
        f"{S.HIGH_SHARE_PCT}% or more (section 7).",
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
        "Section 5 separates the two.",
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
        *site_section(out, h),
        *state_section(out, h),
        *owner_section(out, h),
        "## What it means for the business",
        "",
        f"- **Compliance costs are set to rise for most Safeguard facilities, not a few.** Baselines keep falling "
        f"each year, {h['above_latest_pct']:.0f}% of facilities are already above their baseline, and the "
        f"shortfall grew {h['shortfall_change_pct']:.0f}% in one year. A lender or investor should treat Safeguard units as a "
        "growing operating cost and ask each borrower how much of its baseline it will cover with its own cuts.",
        f"- **A facility with flat emissions falls further behind every year.** At the {h['same_sites']} facilities "
        f"in the scheme both years, emissions on the baseline measure were flat ({mt(h['emissions_effect_mt'], 2, True)}) "
        f"while their baselines fell {mt(h['baseline_effect_mt'], 2)}. Judging a borrower or holding by whether its "
        "emissions are falling is not enough; the question is whether they fall faster than its baseline.",
        "- **Read a falling total with care.** Most of the fall in covered emissions came from facilities leaving "
        "the scheme, not from facilities that stayed. For a portfolio or a sector, the same-facility change is the "
        "measure of progress.",
        "- **Coal mining has the widest gap between its emissions and its limits.** For a coal-exposed portfolio, "
        "the questions are each mine's shortfall as a share of its baseline and whether its methane "
        f"({h['biggest_short_sector_methane_pct']:.0f}% of the sector's covered emissions) can be captured; for "
        f"{od_sectors.get('Coal mining', 0)} mines the shortfall is at least as large as the baseline itself.",
        "- **The credit market is lopsided.** Most units surrendered are ACCUs, while SMCs issued outrun SMCs "
        f"surrendered. Facilities below their baselines ({h['biggest_smc_sector'].lower()} was issued the most) "
        "earn SMCs that, on the CER's reading, are mostly banked rather than sold, so facilities with a shortfall "
        "depend on the ACCU market and its prices.",
        f"- **{STATE_NAMES.get(h['top_short_state'], h['top_short_state'])} is where the cost concentrates.** It has "
        f"{h['top_short_state_share_pct']:.0f}% of the shortfall from {h['top_short_state_covered_share_pct']:.0f}% "
        "of covered emissions, so regional lenders, suppliers and the state budget are more exposed to Safeguard "
        "costs there than the state's share of emissions suggests.",
        f"- **Engage at group level, and judge a group by its net position.** {TOP_CORPS} corporations hold "
        f"{h['owner_top_corps_covered_pct']:.0f}% of covered emissions, and the {TOP_CORPS} with the biggest shortfalls "
        f"hold {h['owner_top_corps_shortfall_pct']:.0f}% of the shortfall, so a lender or investor reaches a large part of "
        "the scheme through a handful of groups. A group's facilities below their baselines can offset its facilities "
        "above them through SMCs, so its net position across all facilities measures its exposure better than any "
        "one site.",
        "- **The same tonne carries different compliance risk.** The biggest corporate emitters, the electricity "
        "generators, have almost none of their scope 1 under a facility baseline; LNG, steel and mining groups have "
        "most or all of theirs. Ranking a portfolio by scope 1 alone overstates the generators' Safeguard exposure "
        "and understates the resource groups'.",
        "- **The Safeguard is not the whole story.** It covers under half of the corporate table's scope 1. A "
        "company's corporate total (Parts 1 and 2) and its Safeguard position answer different questions, and "
        "both are needed to judge its progress.",
        "",
        "## Limits",
        "",
        "- Two years of data: the reformed scheme started in 2023-24.",
        "- Facilities are followed across years by name, plus hand-checked links for renames (section 5). A "
        "facility renamed with no other clue would count as one leaving and one entering; the one possible case "
        "found is listed, not linked.",
        "- The broad sectors are this project's grouping of ANZSIC codes. The CER's own sector chart uses its own, "
        "unpublished grouping, so sector totals are not compared with it.",
        f"- Responsible emitters are linked to corporations by name and by checked ownership sources (section 7); "
        f"{h['unlinked_latest']} emitters ({pct(100 - h['owner_linked_pct'][latest], 0)} of {latest}'s covered emissions) are "
        "not linked. Where an ownership source is dated outside 2023-24 and 2024-25 (Glencore's entity list is as at "
        "March 2026), it is used for both years only where no change of owner was found.",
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
        out["safeguard_site_links"] = S.site_links(con)
        out["_not_linked"] = con.execute("""SELECT * FROM safeguard_links WHERE decision = 'not linked'
                                            ORDER BY year_from, facility_from""").df()
        out["_same_site_accus"] = dict(con.execute("""
            SELECT f.year, sum(f.accus_issued_t) / 1e6 FROM safeguard_facilities f
            JOIN safeguard_sites s USING (year, facility_key) JOIN safeguard_site_change c USING (site_id)
            WHERE c.status = 'continuing' GROUP BY f.year ORDER BY f.year""").fetchall())
        out["_eligible"] = dict(con.execute("""SELECT year, count(DISTINCT facility_key) FROM safeguard
                                               WHERE eligible_58b GROUP BY year ORDER BY year""").fetchall())
    finally:
        con.close()
    return out, h


def write(out: dict, h: dict) -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "SAFEGUARD.md").write_text(render(out, h))
    for name in list(S.QUERIES) + ["safeguard_site_links"]:
        out[name].to_csv(RESULTS / f"{name}.csv", index=False)
    sec = out["safeguard_sectors"]
    chart_sector_change(out["safeguard_sector_change"], h, CHARTS / "07_safeguard_sector_change.png")
    chart_sector_gap(sec[sec["year"] == h["latest_year"]], h, CHARTS / "08_safeguard_sector_gap.png")
    chart_gap_bridge(h, CHARTS / "09_safeguard_gap_bridge.png")
    chart_corp_exposure(out["safeguard_corp_exposure"], h, CHARTS / "10_safeguard_corp_exposure.png")


def main() -> int:
    build.build()
    out, h = compute()
    write(out, h)
    print(f"wrote {RESULTS / 'SAFEGUARD.md'}: {h['reconcile_matched']}/{h['reconcile_checked']} CER totals match; "
          f"{h['latest_year']} shortfall {mt(h['shortfall_latest_mt'], 2)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
