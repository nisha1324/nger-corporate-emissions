"""Every figure in the README's Part 1 and Part 2 findings, rebuilt from the committed results."""
from __future__ import annotations

import re

import pandas as pd
import pytest

from nger import source

R = source.ROOT / "results"
README = (source.ROOT / "README.md").read_text()


def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(R / f"{name}.csv")


def findings() -> str:
    return README.split("## Part 1 findings")[1].split("## Part 2 findings")[0]


def findings2() -> str:
    return README.split("## Part 2 findings")[1].split("## How to run")[0]


def expected_statements() -> list[str]:
    ys = csv("year_summary").set_index("year")
    cov, conc = csv("coverage"), csv("concentration").set_index("year")
    bands, mix = csv("size_bands").set_index("size"), csv("scope_mix").set_index("grp")
    qc, shared = csv("quality_checks"), csv("qc_shared_facility")
    s1, s2 = ys["corp_scope1_mt"], ys["corp_scope2_mt"]
    peak = s1.loc["2013-14":].idxmax()
    latest = conc.index[-1]
    s2grp = [g for g in (3, 4) if g in mix.index]
    callide = shared[shared["facility"] == "Callide C Power Station"]
    daandine = shared[shared["facility"] == "Daandine Power Station"]
    tested = qc[qc["expected"].notna()]
    return [
        f"**{s1.loc[latest]:.1f} Mt**",
        f"down **{100 * (1 - s1.loc[latest] / s1.loc[peak]):.1f}%** from the {peak} peak of {s1.loc[peak]:.1f} Mt",
        f"fell faster, {100 * (1 - s2.loc[latest] / s2.loc[peak]):.1f}% over the same years, to {s2.loc[latest]:.1f} Mt",
        f"{cov['scope1_covered_pct'].min():.1f}% to {cov['scope1_covered_pct'].max():.1f}% of the",
        f"{cov['scope2_covered_pct'].min():.1f}% to {cov['scope2_covered_pct'].max():.1f}% of scope 2",
        f"The 10 largest emitted {conc.loc[latest, 'top10_share_pct']:.1f}% of scope 1 in {latest}",
        f"{conc.loc[latest, 'corporations_for_half']}\n  corporations account for half and "
        f"{conc.loc[latest, 'corporations_for_80pct']} for 80%, out of {conc.loc[latest, 'corporations']}",
        f"The {bands.loc['5 Mt or more', 'corporations']} corporations with 5 Mt or more",
        f"have {bands.loc['5 Mt or more', 'scope1_pct']:.1f}% of scope 1",
        f"For {int(mix.loc[s2grp, 'corporations'].sum())} of the {conc.loc[latest, 'corporations']}",
        f"{mix.loc[s2grp, 'scope1_pct'].sum():.1f}% of scope 1 but {mix.loc[s2grp, 'scope2_pct'].sum():.1f}% of scope 2",
        f"{ys.loc['2011-12', 'corp_energy_pj']:,.0f} PJ to {ys.loc['2012-13', 'corp_energy_pj']:,.0f} PJ",
        f"{(tested['status'] == 'pass').sum()} of {len(tested)} tested",
        f"({ys.loc['2010-11':, 'corporations'].min()} to {ys.loc['2010-11':, 'corporations'].max()} since\n2010-11)",
        f"noted in {len(callide)} of the {len([y for y in ys.index if '2013-14' <= y])} years from 2013-14",
        f"Daandine ({daandine['year'].min()}\n  to {daandine['year'].max()})",
        f"{conc.loc[latest, 'corporations_for_half']} corporations cover half",
    ]


@pytest.mark.parametrize("statement", expected_statements())
def test_statement_in_readme(statement):
    assert statement in findings(), statement


def test_falls_every_year_since_peak():
    s1 = csv("year_summary").set_index("year")["corp_scope1_mt"]
    after = s1.loc[s1.loc["2013-14":].idxmax():]
    assert (after.diff().dropna() < 0).all()
    assert "with a fall every year since" in findings()


def test_only_note_is_the_abn_typo():
    qc = csv("quality_checks")
    notes = qc[qc["status"] == "note"]
    assert list(notes["check_no"]) == [12] and "the one \"note\" is the ABN typo" in findings()
    assert len(csv("qc_bad_check_digit")) == 1


def test_status_and_roadmap():
    assert "**Status: work in progress (Parts 1 and 2 of 5 done).**" in README
    rows = [line for line in README.splitlines() if re.match(r"\| [1-5] \|", line)]
    assert len(rows) == 5 and rows[0].endswith("done: [`results/PROFILE.md`](results/PROFILE.md) |")
    assert rows[1].endswith("| done: [`results/CHANGES.md`](results/CHANGES.md) |")
    assert all(r.endswith("| planned |") for r in rows[2:])


def part2_statements() -> list[str]:
    p = csv("change_period").iloc[0]
    mv = csv("movers")
    cuts = mv[mv["change_mt"] < 0].sort_values("change_mt")
    rises = mv[mv["change_mt"] > 0].sort_values("change_mt", ascending=False)
    gross = -cuts["change_mt"].sum()
    half = int((-cuts["change_mt"].cumsum() < gross / 2).sum() + 1)
    top10 = cuts.head(10)
    inten = csv("intensity").set_index("year")
    ee = csv("entries_exits")
    ig = ee[ee["name"] == "IG POWER HOLDINGS LIMITED"].iloc[0]
    sus = csv("suspect_ids")
    ren = csv("renamed_entities")
    agl, gen = cuts.iloc[0], cuts.iloc[1]
    start, latest = p["from_year"], p["to_year"]
    assert agl["name"] == "AGL ENERGY LIMITED" and gen["name"] == "GENUITY PTY LTD"
    assert ig["direction"] == "entered" and ig["shared_facility"] == "Callide C Power Station"
    assert list(sus["reason"].str.startswith("number used")) == [False, True, True] and set(sus["year"][1:]) == {"2020-21"}
    for old, new in (("Caltex", "AMPOL"), ("Adelaide Brighton", "ADBRI"), ("OzGen", "GENUITY")):
        assert ren["history"].str.contains(old).where(ren["latest_name"].str.contains(new), False).any(), old
    return [
        f"From {start} to {latest}, the {p['continuing']} corporations in the table in both\n  years changed scope 1 "
        f"by **{p['continuing_change_mt']:.1f} Mt**, more than the whole fall of {-p['change_mt']:.1f} Mt",
        f"The {p['entered']} corporations that entered\n  the table and the {p['left']} that left net to "
        f"{p['entered_mt'] + p['left_mt']:+.1f} Mt",
        f"{p['cut']} of the {p['continuing']} cut and {p['rose']} rose",
        f"The 5 biggest cutters made **{100 * -cuts['change_mt'].head(5).sum() / gross:.1f}%**\n  of all cuts and "
        f"{half} make half, led by AGL Energy ({agl['change_mt']:.1f} Mt, {agl['change_pct']:.1f}%)",
        f"The biggest rise by a corporation in both years was {rises['change_mt'].iloc[0]:.2f} Mt",
        f"For {(top10['intensity_change_pct'].abs() < 10).sum()} of the 10 biggest cutters",
        f"net energy fell {-100 * (inten.loc[latest, 'net_energy_pj'] / inten.loc[start, 'net_energy_pj'] - 1):.1f}% "
        f"and emissions per unit of energy\n  only "
        f"{-100 * (inten.loc[latest, 'scope1_kt_per_pj'] / inten.loc[start, 'scope1_kt_per_pj'] - 1):.1f}%",
        f"to IG Power Holdings, which entered the table with {ig['scope1_mt']:.1f} Mt",
        f"Three\n  identifiers are set aside" if len(sus) == 3 else "never",
        f"{len(ren)} were published under more than one\n  name",
        *dedup_statements(),
    ]


def ordinal(k: int) -> str:
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def dedup_statements() -> list[str]:
    """The README's figures from 'counting each power station once', rebuilt from the committed CSVs."""
    dp = csv("dedup_period").iloc[0]
    dy = csv("dedup_by_year").set_index("year")
    dc = csv("double_counted")
    mv = csv("movers")
    counted = dc[dc["double_counted_mt"] > 0]
    per_station = counted.groupby("facility")["year"].nunique()
    cov = dy.dropna(subset=["cer_scope1_mt"])
    g = mv[mv["name"] == "GENUITY PTY LTD"].iloc[0]
    cuts_pub = mv.sort_values("change_mt", ignore_index=True)["name"].tolist()
    cuts_once = mv[mv["change_excl_shared_mt"] < 0].sort_values("change_excl_shared_mt", ignore_index=True)["name"].tolist()
    worst = counted.groupby("year")["double_counted_mt"].sum()
    assert cuts_pub.index("GENUITY PTY LTD") == 1 and cuts_once.index("GENUITY PTY LTD") == 20
    by_daandine = sorted(counted[counted["facility"] == "Daandine Power Station"]["year"])
    assert by_daandine[0] == "2016-17"                                            # the year with no note
    return [
        f"**{dp['change_once_mt']:.1f} Mt** ({100 * dp['change_once_mt'] / dp['from_once_mt']:.1f}%) and companies "
        f"entering and leaving net to only {dp['entered_mt'] + dp['left_mt']:+.1f} Mt",
        f"So **{100 * (g['change_mt'] - g['change_excl_shared_mt']) / g['change_mt']:.0f}%** of\n  Genuity's "
        f"{g['change_mt']:.2f} Mt is Callide C leaving its report",
        f"Callide C is counted twice in {per_station['Callide C Power Station']} of {len(dy)} years and\n  "
        f"Daandine in {per_station['Daandine Power Station']}, up to {worst.max():.1f} Mt a year "
        f"({100 * worst.max() / dy.loc[worst.idxmax(), 'corp_scope1_mt']:.1f}% of that year's scope 1)",
        f"Genuity drops from the {ordinal(cuts_pub.index('GENUITY PTY LTD') + 1)} biggest cutter to "
        f"{ordinal(cuts_once.index('GENUITY PTY LTD') + 1)}",
        f"over 100% in {(cov['published_covered_pct'] > 100).sum()} of {len(cov)} years; counting each station once, "
        f"{cov['once_covered_pct'].min():.1f}% to {cov['once_covered_pct'].max():.1f}% every year",
    ]


@pytest.mark.parametrize("statement", part2_statements())
def test_part2_statement_in_readme(statement):
    assert statement in findings2(), statement


def test_part2_corporation_count():
    # 724 is the link summary in CHANGES.md, which test_changes_real checks regenerates exactly
    assert "724 corporations since 2013-14" in findings2()
    assert "**724 corporations**" in (source.ROOT / "results" / "CHANGES.md").read_text()


def test_links_resolve():
    for target in re.findall(r"\]\(((?!https?://)[^)#]+)\)", README):
        assert (source.ROOT / target).exists(), target
