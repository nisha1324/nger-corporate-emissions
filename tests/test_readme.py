"""Every figure in the README's findings (Parts 1 to 4), rebuilt from the committed results."""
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
    return README.split("## Part 2 findings")[1].split("## Part 3 findings")[0]


def findings3() -> str:
    """Part 3's findings with line breaks folded, so a statement can wrap anywhere."""
    return " ".join(README.split("## Part 3 findings")[1].split("## Part 4")[0].split())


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
    assert "**Status: complete.** All five parts are done" in README
    assert "work in progress" not in README.lower() and "planned" not in README
    roadmap = README.split("## Roadmap")[1].split("## Part 1 findings")[0]
    rows = [line for line in roadmap.splitlines() if re.match(r"\| [1-5] \|", line)]
    assert len(rows) == 5 and rows[0].endswith("done: [`results/PROFILE.md`](results/PROFILE.md) |")
    assert rows[1].endswith("| done: [`results/CHANGES.md`](results/CHANGES.md) |")
    assert rows[2].endswith("| done: [`results/SAFEGUARD.md`](results/SAFEGUARD.md) |")
    assert rows[3].endswith("| done: [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md) |")
    assert rows[4].endswith("| done: [Summary](#summary) and [Limits](#limits) |")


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


def part3_statements() -> list[str]:
    """The README's Part 3 figures, rebuilt from the committed CSVs (whitespace folded)."""
    rec, sch = csv("safeguard_reconcile"), csv("safeguard_scheme").set_index("year")
    sec, ch = csv("safeguard_sectors"), csv("safeguard_sector_change").set_index("sector")
    first, latest = sch.index[0], sch.index[-1]
    a, b = sch.loc[first], sch.loc[latest]
    sl = sec[sec["year"] == latest].set_index("sector")
    coal, og = sl.loc["Coal mining"], sl.loc["Oil and gas extraction"]
    corp = csv("year_summary").set_index("year").loc[latest, "corp_scope1_mt"]
    assert sl["shortfall_mt"].idxmax() == "Coal mining" and sl["covered_mt"].idxmax() == "Oil and gas extraction"
    assert abs(og["net_gap_mt"]) < 0.1 * og["shortfall_mt"]                  # "roughly at its baselines"
    assert rec.loc[~rec["matches"], "metric"].isin(["total_excess", "facilities_above_baseline"]).all()
    assert b["smcs_issued_m"] > 2 * b["smcs_surrendered_m"]                  # "well above"
    assert coal["methane_pct"] > 50                                          # "methane is most of the emissions"
    return [
        f"{rec['matches'].sum()} of the {len(rec)} scheme totals the CER states for {first} and {latest} match",
        f"({int(a['facilities'])} and {int(b['facilities'])} facilities; {b['covered_mt']:.1f} Mt of covered emissions in {latest})",
        f"The {(~rec['matches']).sum()} that do not are its \"total excess\" figures",
        f"From {first} to {latest}, covered emissions fell {-100 * (b['covered_mt'] / a['covered_mt'] - 1):.1f}% and "
        f"baselines {-100 * (b['baseline_mt'] / a['baseline_mt'] - 1):.1f}%",
        f"went from {a['net_gap_mt']:+.2f} Mt against their baselines to {b['net_gap_mt']:+.2f} Mt",
        f"{int(b['above'])} of {int(b['facilities'])} ({100 * b['above'] / (b['facilities'] - b['no_baseline']):.0f}%) were "
        f"above their baseline in {latest}, with a combined shortfall of {b['shortfall_mt']:.2f} Mt, up "
        f"{100 * (b['shortfall_mt'] / a['shortfall_mt'] - 1):.0f}% in a year",
        f"It has {100 * coal['shortfall_mt'] / b['shortfall_mt']:.0f}% of the shortfall ({coal['shortfall_mt']:.2f} Mt)",
        f"Its covered emissions rose {ch.loc['Coal mining', 'covered_change_pct']:.1f}% while its baselines fell "
        f"{-ch.loc['Coal mining', 'baseline_change_pct']:.1f}%, and {coal['methane_pct']:.0f}% of its covered "
        "emissions are methane",
        f"the biggest emitter ({og['covered_mt']:.1f} Mt)",
        f"ACCUs were {b['accu_share_pct']:.0f}% of the {b['units_surrendered_m']:.1f} million units surrendered in "
        f"{latest}, and SMCs issued ({b['smcs_issued_m']:.1f} million) were well above SMCs surrendered "
        f"({b['smcs_surrendered_m']:.1f} million)",
        f"**The Safeguard covers {100 * b['covered_mt'] / corp:.0f}% of the corporate table's scope 1** in {latest}",
    ]


def part3_site_statements() -> list[str]:
    """The README's figures from following the same facilities and from the state view (whitespace folded)."""
    br = csv("safeguard_sector_bridge").set_index("sector")
    a, coal = br.loc["All sectors"], br.loc["Coal mining"]
    sites, links = csv("safeguard_sites"), csv("safeguard_site_links")
    st = csv("safeguard_states")
    stl = st[st["year"] == st["year"].max()].set_index("state")
    q = stl.loc["QLD"]
    assert stl["shortfall_mt"].idxmax() == "QLD" and q["top_sector"] == "Coal mining"
    assert 45 <= q["top_sector_pct"] <= 55                                   # "half of its covered emissions"
    assert a["entered_mt"] + a["left_mt"] < 0 and -a["left_mt"] > -(a["covered_latest_mt"] - a["covered_start_mt"]) / 2
    gap_change = a["gap_latest_mt"] - a["gap_start_mt"]
    fell = (sites["status"] == "left: fell below threshold").sum()
    return [
        f"({len(links)} facility names that changed between the years are linked, "
        f"{(links['link_rule'] == 'hand-checked link').sum()} of them by hand with a reason)",
        f"the {int(a['same_sites'])} in the scheme both years cut covered emissions by only "
        f"{-a['same_sites_change_pct']:.1f}% ({-a['same_sites_change_mt']:.2f} Mt)",
        f"Facilities leaving took out {-a['left_mt']:.2f} Mt, {fell} of them by falling below the 100,000 t "
        f"threshold, and facilities entering added {a['entered_mt']:.2f} Mt",
        f"{100 * a['baseline_effect_mt'] / gap_change:.0f}% of the {gap_change:+.2f} Mt change in the scheme's "
        "position against its baselines is baselines falling at the same facilities",
        f"their emissions changed by {a['emissions_effect_mt']:+.2f} Mt",
        f"At the coal mines in the scheme both years, covered emissions rose {coal['same_sites_change_pct']:.1f}%",
        f"**Queensland has {q['shortfall_share_pct']:.0f}% of the shortfall** ({q['shortfall_mt']:.2f} Mt) with "
        f"{q['covered_share_pct']:.0f}% of covered emissions",
    ]


@pytest.mark.parametrize("statement", part3_site_statements())
def test_part3_site_statement_in_readme(statement):
    assert statement in findings3(), statement


@pytest.mark.parametrize("statement", part3_statements())
def test_part3_statement_in_readme(statement):
    assert statement in findings3(), statement


def part3_owner_statements() -> list[str]:
    """The README's figures from linking responsible emitters to corporations (whitespace folded)."""
    m, cp, ex = csv("safeguard_owner_match"), csv("safeguard_corporations"), csv("safeguard_corp_exposure")
    links = pd.read_csv(source.SG_EMITTER_LINKS_CSV)
    linked = m[m["how"] != "not linked"].groupby("year")["covered_mt"].sum() / m.groupby("year")["covered_mt"].sum()
    assert (linked.round(2) == 0.92).all()                                   # "92% ... in both years"
    latest = cp["year"].max()
    cl = cp[cp["year"] == latest]
    top_short = cl.sort_values("shortfall_mt", ascending=False)
    low = ex[ex["share_in_safeguard_pct"] < 5]
    high = ex[ex["share_in_safeguard_pct"] >= 80]
    assert (low["share_at_power_stations_pct"] >= 95).all()                  # "all report 95% or more"
    assert {"CHEVRON AUSTRALIA HOLDINGS PTY LTD", "WOODSIDE ENERGY GROUP LTD", "INPEX HOLDINGS AUSTRALIA PTY LTD",
            "BLUESCOPE STEEL LIMITED", "QANTAS AIRWAYS LIMITED"} <= set(high["corporation"])
    assert top_short.iloc[0]["corporation"] == "WOODSIDE ENERGY GROUP LTD"
    sites = pd.read_csv(R / "safeguard_top_shortfall.csv")
    return [
        f"by one of {len(links)} hand-checked links, covering {100 * linked.iloc[0]:.0f}% of covered emissions in both "
        "years",
        f"**Ten corporations hold {cl['covered_share_pct'].head(10).sum():.0f}% of the scheme's covered emissions.**",
        f"The 10 biggest corporations have {cl['covered_share_pct'].head(10).sum():.0f}% of {latest}'s covered "
        f"emissions, and the 10 with the biggest shortfalls have {top_short['shortfall_share_pct'].head(10).sum():.0f}% "
        f"of the shortfall, against {100 * sites['shortfall_mt'].head(10).sum() / sites['shortfall_mt'].sum():.0f}% for "
        "the 10 biggest facilities",
        f"Woodside has the biggest shortfall ({top_short.iloc[0]['shortfall_mt']:.2f} Mt)",
        f"Of the {len(ex)} corporations with the most scope 1, the {len(low)} with under 5% of it at Safeguard "
        f"facilities all report 95% or more at power stations; {len(high)},",
    ]


@pytest.mark.parametrize("statement", part3_owner_statements())
def test_part3_owner_statement_in_readme(statement):
    assert statement in findings3(), statement


def test_part4_table_rows_match_the_manifest():
    import json
    manifest = json.loads((source.ROOT / "powerbi" / "data" / "MANIFEST.json").read_text())["tables"]
    part4 = README.split("## Part 4")[1].split("## How to run")[0]
    rows = dict(re.findall(r"^\| `(\w+)` \|.*\| ([\d,]+) \|$", part4, re.M))
    assert {k: int(v.replace(",", "")) for k, v in rows.items()} == {k: v["rows"] for k, v in manifest.items()}


def test_part4_corporation_counts():
    import duckdb
    part4 = " ".join(README.split("## Part 4")[1].split("## How to run")[0].split())
    path = source.ROOT / "powerbi" / "data" / "dim_corporation.parquet"
    with duckdb.connect() as con:
        counts = dict(con.execute(f"select reporter_type, count(*) from read_parquet('{path}') group by 1").fetchall())
        same_name = con.execute(f"""select count(*) from read_parquet('{path}') r
                                     join read_parquet('{path}') c using (corporation_name)
                                     where r.reporter_type = 'RTC holder'
                                       and c.reporter_type = 'Controlling corporation'""").fetchone()[0]
    assert f"controlling corporation followed across years ({counts['Controlling corporation']})" in part4
    assert f"RTC holder ({counts['RTC holder']})" in part4
    assert counts["Not linked"] == 1
    assert f"{['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'][same_name]} companies also hold an RTC" in part4


def test_part4_planted_error_count():
    from tests.test_star import MUTATIONS
    part4 = " ".join(README.split("figure in this README matches")[1].split())
    assert f"{len(MUTATIONS)} errors planted in a built star" in part4


def test_part4_measure_and_check_query_counts():
    dax = (source.ROOT / "powerbi" / "measures.dax").read_text(encoding="utf-8")
    part4 = " ".join(README.split("## Part 4")[1].split("## How to run")[0].split())
    measures = len(re.findall(r"^    MEASURE ", dax, re.M))
    queries = len(re.findall(r"^EVALUATE", dax, re.M))
    assert f"defines {measures} DAX measures" in part4
    assert f"each of its {queries} check queries" in part4
    assert f"the DAX measures and {queries} check queries" in README


def test_part4_diagram_is_the_guides_diagram():
    guide = (source.ROOT / "powerbi" / "POWERBI_GUIDE.md").read_text(encoding="utf-8")
    part4 = README.split("## Part 4")[1].split("## How to run")[0]
    block = re.search(r"```mermaid\n(.*?)```", part4, re.S).group(1)
    assert block in guide


def test_part4_guide_summary_counts():
    guide = (source.ROOT / "powerbi" / "POWERBI_GUIDE.md").read_text(encoding="utf-8")
    part4 = " ".join(README.split("## Part 4")[1].split("## How to run")[0].split())
    tables = len(re.findall(r"^\| `(\w+)` \| `\w+\.parquet` \|", guide, re.M))
    rels = len(re.findall(r"^\| `\w+\[\w+\]` \| `\w+\[\w+\]` \| Many to one", guide, re.M))
    pages = len(re.findall(r"^\| \*\*\d\. ", guide, re.M))
    words = ["zero", "one", "two", "three", "four", "five", "six", "seven"]
    assert f"load the {words[tables]} tables" in part4 and f"create {words[rels]} relationships" in part4
    assert f"to a {words[pages]}-page report" in part4


# ---- Part 5: the summary, ranked recommendations and limits --------------------------------------------------

def fold(text: str) -> str:
    return " ".join(text.split())


def summary() -> str:
    """The Summary section, from its heading to the data section (whitespace folded)."""
    return fold(README.split("## Summary")[1].split("## The data")[0])


def summary_findings() -> str:
    return summary().split("### What to do, in order")[0]


def recommendations() -> list[list[str]]:
    table = README.split("### What to do, in order")[1].split("### The limits that matter most")[0]
    return [[c.strip() for c in line.strip("|").split("|")] for line in table.splitlines() if re.match(r"\| \d+ \|", line)]


def body() -> str:
    """Everything except the Summary: Parts 1 to 4, Limits and the reports, where every summary figure must also be."""
    rest = README.split("## Summary")[0] + README.split("## The data")[1]
    reports = "".join((R / f).read_text() for f in ("PROFILE.md", "CHANGES.md", "SAFEGUARD.md"))
    return fold(rest + reports + (source.ROOT / "powerbi" / "CHECKS.md").read_text())


def summary_statements() -> list[str]:
    """The summary's figures, rebuilt from the committed CSVs and Power BI files (whitespace folded)."""
    ys = csv("year_summary").set_index("year")
    s1 = ys["corp_scope1_mt"]
    peak, latest = s1.loc["2013-14":].idxmax(), s1.index[-1]
    p, dp = csv("change_period").iloc[0], csv("dedup_period").iloc[0]
    assert (p["from_year"], p["to_year"]) == (peak, latest) and -p["continuing_change_mt"] > -p["change_mt"]
    mv = csv("movers")
    cuts = mv[mv["change_mt"] < 0].sort_values("change_mt")
    half = int((-cuts["change_mt"].cumsum() < -cuts["change_mt"].sum() / 2).sum() + 1)
    inten = csv("intensity").set_index("year")
    energy = -100 * (inten.loc[latest, "net_energy_pj"] / inten.loc[peak, "net_energy_pj"] - 1)
    per_unit = -100 * (inten.loc[latest, "scope1_kt_per_pj"] / inten.loc[peak, "scope1_kt_per_pj"] - 1)
    dc = csv("double_counted")
    counted = dc[dc["double_counted_mt"] > 0]
    worst = counted.groupby("year")["double_counted_mt"].sum().max()
    per_station = counted.groupby("facility")["year"].nunique()
    assert set(per_station.index) == {"Callide C Power Station", "Daandine Power Station"}
    g = mv[mv["name"] == "GENUITY PTY LTD"].iloc[0]
    sch = csv("safeguard_scheme").set_index("year")
    a, b = sch.iloc[0], sch.iloc[-1]
    br = csv("safeguard_sector_bridge").set_index("sector").loc["All sectors"]
    sec = csv("safeguard_sectors")
    coal = sec[(sec["year"] == sch.index[-1]) & (sec["sector"] == "Coal mining")].iloc[0]
    st = csv("safeguard_states")
    q = st[(st["year"] == st["year"].max()) & (st["state"] == "QLD")].iloc[0]
    cp = csv("safeguard_corporations")
    top10 = cp[cp["year"] == cp["year"].max()]["covered_share_pct"].head(10).sum()
    ex = csv("safeguard_corp_exposure")
    low, high = ex[ex["share_in_safeguard_pct"] < 5], ex[ex["share_in_safeguard_pct"] >= 80]
    assert (low["share_at_power_stations_pct"] >= 95).all()
    dax = (source.ROOT / "powerbi" / "measures.dax").read_text(encoding="utf-8")
    tables = len(list((source.ROOT / "powerbi" / "data").glob("*.parquet")))
    words = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven"]
    return [
        f"emitted {s1.loc[latest]:.1f} Mt of scope 1 in {latest}, "
        f"{100 * (1 - s1.loc[latest] / s1.loc[peak]):.1f}% below the {peak} peak",
        f"more than the whole fall ({p['continuing_change_mt']:.1f} Mt against {p['change_mt']:.1f} Mt)",
        f"the fall is {dp['change_once_mt']:.1f} Mt ({100 * dp['change_once_mt'] / dp['from_once_mt']:.1f}%)",
        f"{half} corporations made half of all cuts, led by AGL Energy ({cuts.iloc[0]['change_mt']:.1f} Mt), while "
        f"{p['rose']} of the {p['continuing']} corporations in both years emitted more",
        f"Net energy fell {energy:.1f}% and emissions per unit of energy only {per_unit:.1f}%",
        f"(Callide C, and Daandine in {per_station['Daandine Power Station']} years) put up to {worst:.1f} Mt a year "
        f"into the table twice, and {100 * (g['change_mt'] - g['change_excl_shared_mt']) / g['change_mt']:.0f}% of "
        "Genuity's apparent cut is Callide C moving",
        f"{int(b['above'])} of {int(b['facilities'])} facilities "
        f"({100 * b['above'] / (b['facilities'] - b['no_baseline']):.0f}%) were above their baseline in {sch.index[-1]}",
        f"grew {100 * (b['shortfall_mt'] / a['shortfall_mt'] - 1):.0f}% in a year, to {b['shortfall_mt']:.2f} Mt",
        f"At the {int(br['same_sites'])} facilities in the scheme both years, emissions on the scheme's measure changed "
        f"by {br['emissions_effect_mt']:+.2f} Mt while their baselines fell by {br['baseline_effect_mt']:.2f} Mt: "
        f"{100 * br['baseline_effect_mt'] / (br['gap_latest_mt'] - br['gap_start_mt']):.0f}% of the widening gap",
        f"Coal mining has {100 * coal['shortfall_mt'] / b['shortfall_mt']:.0f}% of the shortfall, and "
        f"{coal['methane_pct']:.0f}% of its covered emissions are methane",
        f"Queensland has {q['shortfall_share_pct']:.0f}% of the shortfall with {q['covered_share_pct']:.0f}% of covered",
        f"Ten corporations hold {top10:.0f}% of the scheme's covered emissions",
        f"Of the {len(ex)} corporations with the most scope 1, the {len(low)} with under 5% of it at Safeguard "
        f"facilities all report 95% or more at power stations; {len(high)} have 80% or more",
        f"The Safeguard covers {100 * b['covered_mt'] / s1.loc[latest]:.0f}% of the corporate table's scope 1",
        f"{words[tables]} tables as Parquet, {len(re.findall(r'^    MEASURE ', dax, re.M))} DAX measures",
        f"{len(re.findall(r'^EVALUATE', dax, re.M))} check queries whose expected values",
    ]


@pytest.mark.parametrize("statement", summary_statements())
def test_summary_statement(statement):
    assert statement in summary_findings(), statement


def test_every_summary_number_is_in_the_body():
    """The summary adds no figure of its own: each number in it is also in Parts 1-4, Limits or the reports."""
    text = re.sub(r"\d{4}-\d{2}", "", summary())                     # reporting years
    text = re.sub(r"\]\([^)]*\)", "]", text)                           # link targets
    text = re.sub(r"\(Parts? [\d ,and]+\)|Parts? \d( (and|to) \d)?", "", text)
    numbers = {n.rstrip(",") for n in re.findall(r"\d[\d,]*(?:\.\d+)?%?", text)}
    whole = r"(?<![\d.,])" + "{}" + r"(?![\d]|[.,]\d)"                 # 7.5 must not match inside 17.58
    missing = [n for n in numbers if not re.search(whole.format(re.escape(n)), body())]
    assert not missing, missing


def test_recommendations_table():
    rows = recommendations()
    assert [r[0] for r in rows] == [str(i) for i in range(1, 8)]
    assert all(len(r) == 4 and r[1] and r[2] for r in rows)
    assert all(re.search(r"\bPart [1-4]:", r[3]) for r in rows), "every evidence cell names a Part"


def recommendation_evidence() -> list[tuple[int, str]]:
    sch = csv("safeguard_scheme").set_index("year")
    a, b = sch.iloc[0], sch.iloc[-1]
    br = csv("safeguard_sector_bridge").set_index("sector").loc["All sectors"]
    ch = csv("safeguard_sector_change").set_index("sector").loc["Coal mining"]
    sec = csv("safeguard_sectors")
    coal = sec[(sec["year"] == sch.index[-1]) & (sec["sector"] == "Coal mining")].iloc[0]
    q = csv("safeguard_states").query("year == @sch.index[-1] and state == 'QLD'").iloc[0]
    conc = csv("concentration").set_index("year").iloc[-1]
    cp = csv("safeguard_corporations")
    cl = cp[cp["year"] == cp["year"].max()]
    ex = csv("safeguard_corp_exposure")
    mv = csv("movers")
    g = mv[mv["name"] == "GENUITY PTY LTD"].iloc[0]
    top10 = mv[mv["change_mt"] < 0].sort_values("change_mt").head(10)
    dc = csv("double_counted")
    counted = dc[dc["double_counted_mt"] > 0]
    callide_years = counted[counted["facility"] == "Callide C Power Station"]["year"].nunique()
    years = csv("dedup_by_year")
    dax = (source.ROOT / "powerbi" / "measures.dax").read_text(encoding="utf-8")
    return [
        (1, f"at the {int(br['same_sites'])} facilities in the scheme both years, emissions "
            f"{br['emissions_effect_mt']:+.2f} Mt against baselines {-br['baseline_effect_mt']:.2f} Mt; "
            f"{100 * b['above'] / (b['facilities'] - b['no_baseline']):.0f}% of facilities above their baseline; "
            f"shortfall up {100 * (b['shortfall_mt'] / a['shortfall_mt'] - 1):.0f}%"),
        (2, f"coal mining {100 * coal['shortfall_mt'] / b['shortfall_mt']:.0f}% of the shortfall "
            f"({coal['shortfall_mt']:.2f} Mt), covered emissions {ch['covered_change_pct']:+.1f}% against baselines "
            f"{ch['baseline_change_pct']:.1f}%, {coal['methane_pct']:.0f}% methane; Queensland "
            f"{q['shortfall_share_pct']:.0f}% of the shortfall with {q['covered_share_pct']:.0f}% of covered emissions"),
        (3, f"Part 1: {int(conc['corporations_for_half'])} corporations emit half of scope 1. Part 3: 10 corporations hold "
            f"{cl['covered_share_pct'].head(10).sum():.0f}% of covered emissions, and the 10 with the biggest "
            f"shortfalls {cl.sort_values('shortfall_mt', ascending=False)['shortfall_share_pct'].head(10).sum():.0f}% "
            "of the shortfall"),
        (4, f"of the {len(ex)} biggest scope 1 emitters, {(ex['share_in_safeguard_pct'] < 5).sum()} have under 5% at "
            f"Safeguard facilities and {(ex['share_in_safeguard_pct'] >= 80).sum()} have 80% or more"),
        (5, f"{100 * (g['change_mt'] - g['change_excl_shared_mt']) / g['change_mt']:.0f}% of Genuity's "
            f"{g['change_mt']:.2f} Mt is Callide C moving to another report; for "
            f"{(top10['intensity_change_pct'].abs() < 10).sum()} of the 10 biggest cutters, emissions per unit of "
            "energy changed by less than 10%"),
        (6, f"Callide C counted twice in {callide_years} of {len(years)} years and Daandine in "
            f"{counted[counted['facility'] == 'Daandine Power Station']['year'].nunique()}, up to "
            f"{counted.groupby('year')['double_counted_mt'].sum().max():.1f} Mt a year"),
        (7, f"Part 4: {len(re.findall(r'^EVALUATE', dax, re.M))} check queries tied to Parts 1 to 3"),
    ]


@pytest.mark.parametrize("row,statement", recommendation_evidence())
def test_recommendation_evidence(row, statement):
    assert statement in recommendations()[row - 1][3], statement


def test_coal_baseline_fall_matches():
    # the evidence cell writes the baseline change with its sign; Part 3 writes "fell 11.2%"
    ch = csv("safeguard_sector_change").set_index("sector").loc["Coal mining"]
    assert ch["baseline_change_pct"] < 0 and f"fell {-ch['baseline_change_pct']:.1f}%" in findings3()


def test_limits():
    lim = fold(README.split("\n## Limits")[1].split("## How to run")[0])
    for part in ("(Part 1)", "(Parts 1 and 2)", "(Part 2)", "(Part 3)", "(Part 4)"):
        assert part in lim, part
    m = csv("safeguard_owner_match")
    latest = m["year"].max()
    ml = m[m["year"] == latest]
    unlinked = ml[ml["how"] == "not linked"]
    share = f"{100 * unlinked['covered_mt'].sum() / ml['covered_mt'].sum():.0f}%"
    statement = f"{int(unlinked['emitters'].sum())} responsible emitters ({share} of {latest}'s covered emissions)"
    assert statement in lim and statement in summary()
    assert csv("intensity")["year"].min() == "2013-14" and "energy is compared only from 2013-14 on" in lim
    for report in ("CHANGES.md", "SAFEGUARD.md"):                      # the #limits anchors resolve
        assert "\n## Limits\n" in (R / report).read_text()
    assert README.count("\n## Summary\n") == 1 and README.count("\n## Limits\n") == 1


def test_summary_chart():
    charts = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", README.split("## Summary")[1].split("## The data")[0])
    assert charts == ["results/charts/09_safeguard_gap_bridge.png"] and (source.ROOT / charts[0]).exists()
