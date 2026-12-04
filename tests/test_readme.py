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
    assert "**Status: work in progress (Parts 1 to 4 of 5 done).**" in README
    rows = [line for line in README.splitlines() if re.match(r"\| [1-5] \|", line)]
    assert len(rows) == 5 and rows[0].endswith("done: [`results/PROFILE.md`](results/PROFILE.md) |")
    assert rows[1].endswith("| done: [`results/CHANGES.md`](results/CHANGES.md) |")
    assert rows[2].endswith("| done: [`results/SAFEGUARD.md`](results/SAFEGUARD.md) |")
    assert rows[3].endswith("| done: [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md) |")
    assert rows[4].endswith("| planned |")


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
