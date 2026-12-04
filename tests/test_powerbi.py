"""Part 4, the Power BI pack: DAX measures (powerbi/measures.dax) and their check values (powerbi/CHECKS.md).

Power BI cannot run here, so the DAX itself is not executed. What is tested: CHECKS.md is what
scripts/powerbi_checks.py writes from the committed Parquet (which test_star.py shows regenerate byte for byte);
every check value (SQL over the Parquet with the DAX's logic) agrees with the committed results of Parts 1 to 3,
which were computed by other queries on the source tables; and measures.dax is consistent with the export (tables
and columns exist, every measure used is defined, literals exist in the data, one check query per CHECKS section
with the same columns).
"""
from __future__ import annotations

import json
import re

import pandas as pd
import pytest

from nger import source, star
from scripts import powerbi_checks as P

RESULTS = source.ROOT / "results"
POWERBI = source.ROOT / "powerbi"


def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / f"{name}.csv", dtype={"entity_id": str})


@pytest.fixture(scope="module")
def con():
    c = P.connect(POWERBI / "data")
    yield c
    c.close()


@pytest.fixture(scope="module")
def checks(con):
    return {c["query"].split(". ", 1)[1]: c for c in P.checks(con)}


@pytest.fixture(scope="module")
def check(checks):
    def rows(title: str) -> pd.DataFrame:
        c = checks[title]
        return pd.DataFrame(c["rows"], columns=c["headers"])
    return rows


@pytest.fixture(scope="module")
def manifest():
    return json.loads((POWERBI / "data" / "MANIFEST.json").read_text())["tables"]


# ---------------------------------------------------------------- committed file is current

def test_committed_checks_match_the_committed_parquet():
    assert P.build(POWERBI / "data") == (POWERBI / "CHECKS.md").read_text(encoding="utf-8"), \
        "powerbi/CHECKS.md is stale: rerun scripts/powerbi_checks.py"


# ---------------------------------------------------------------- check values against Parts 1 to 3

def test_corporate_totals_match_part1_and_part2(check):
    got = check("Corporate totals by year").set_index("year_label")
    ys = csv("year_summary").set_index("year")
    dd = csv("dedup_by_year").set_index("year")
    conc = csv("concentration").set_index("year")
    assert got.index.tolist() == ys.index.tolist()
    assert (got["corporations"] == ys["corporations"]).all()
    assert got["scope 1 (Mt)"].round(6).tolist() == ys["corp_scope1_mt"].tolist()
    assert got["scope 2 (Mt)"].round(6).tolist() == ys["corp_scope2_mt"].tolist()
    # double counts: blank in years with none (dedup_by_year shows 0.0 there, from 2012-13 on)
    dc = got["double counted (Mt)"]
    assert dc.loc[dd.index].fillna(0).round(6).tolist() == dd["double_counted_mt"].tolist()
    assert dc.drop(dd.index).isna().all()
    assert got.loc[dd.index, "scope 1 counted once (Mt)"].round(6).tolist() == dd["corp_scope1_once_mt"].round(6).tolist()
    # coverage, as published and counted once (both count RTC holders, as Part 1 and 2 do)
    cov = dd.dropna(subset=["cer_scope1_mt"])
    assert (100 * got.loc[cov.index, "coverage"]).round(1).tolist() == cov["published_covered_pct"].tolist()
    assert (100 * got.loc[cov.index, "coverage counted once"]).round(1).tolist() == cov["once_covered_pct"].tolist()
    assert got.drop(cov.index)[["coverage", "coverage counted once"]].isna().all().all()
    # top 10 share, Part 1's concentration table
    assert (100 * got.loc[conc.index, "top 10 share"]).round(1).tolist() == conc["top10_share_pct"].tolist()
    # change on the previous year, from Part 1's yearly totals; blank in the first year
    s1 = ys["corp_scope1_mt"]
    assert got["scope 1 change on year"].iloc[1:].round(9).tolist() == (s1 / s1.shift() - 1).iloc[1:].round(9).tolist()
    assert pd.isna(got["scope 1 change on year"].iloc[0])
    # scope 2 coverage, Part 1's coverage table ("94.4% to 96.8% of scope 2")
    cv = csv("coverage").set_index("year")
    assert (100 * got.loc[cv.index, "scope 2 coverage"]).round(1).tolist() == cv["scope2_covered_pct"].tolist()
    assert (cv["scope2_covered_pct"].min(), cv["scope2_covered_pct"].max()) == (94.4, 96.8)


def test_no_tie_at_the_top_10_boundary(con):
    """TOPN keeps every tie at the boundary, so the DAX's top 10 = the SQL's only if the 10th and 11th differ."""
    rows = con.execute(f"""
        with per as (select year_key, corporation_key, sum(scope1_t) s from fct_corporate_year
                     where {P.CORP} group by all having s is not null),
             r as (select *, row_number() over (partition by year_key order by s desc) rn from per)
        select year_key, max(s) filter (where rn = 10), max(s) filter (where rn = 11) from r group by 1""").fetchall()
    assert len(rows) == 17 and all(a > b for _, a, b in rows)


def test_part2_groups_match_part2(check):
    got = check("Part 2 groups, start to latest year").set_index("part2_group")
    cp = csv("change_period").iloc[0]
    assert got.loc[["in both years", "entered", "left"], "corporations"].tolist() == [
        cp["continuing"], cp["entered"], cp["left"]]
    both = got.loc["in both years"]
    assert both["start (Mt)"] == pytest.approx(cp["continuing_from_mt"], abs=1e-6)
    assert both["change (Mt)"] == pytest.approx(cp["continuing_change_mt"], abs=1e-6)
    assert got.loc["entered", "change (Mt)"] == pytest.approx(cp["entered_mt"], abs=1e-6)
    assert got.loc["left", "change (Mt)"] == pytest.approx(cp["left_mt"], abs=1e-6)
    # the groups add up to the whole fall, 2018-19 to 2024-25
    assert got["change (Mt)"].sum() == pytest.approx(cp["change_mt"], abs=1e-6)
    assert got["start (Mt)"].sum() == pytest.approx(cp["from_mt"], abs=1e-6)
    assert got["latest (Mt)"].sum() == pytest.approx(cp["to_mt"], abs=1e-6)
    assert got.loc["outside the two years", ["start (Mt)", "latest (Mt)", "change (Mt)"]].isna().all()
    assert len(got) == 4


def test_size_bands_match_part1(check):
    got = check("Size bands, latest year")
    sb = csv("size_bands")
    assert got["latest_size_band"].tolist() == sb["size"].tolist()
    assert got["corporations"].tolist() == sb["corporations"].tolist()
    assert got["scope 1 (Mt)"].round(1).tolist() == sb["scope1_mt"].tolist()
    assert (100 * got["share of scope 1"]).round(1).tolist() == sb["scope1_pct"].tolist()


def test_biggest_cutters_match_part2(check, con):
    got = check("Biggest cutters, start to latest year")
    mv = csv("movers").head(P.CUTTERS)
    assert got["corporation_label"].tolist() == mv["name"].tolist()
    assert got["start (Mt)"].round(6).tolist() == mv["scope1_start_mt"].round(6).tolist()
    assert got["latest (Mt)"].round(6).tolist() == mv["scope1_latest_mt"].round(6).tolist()
    assert got["change (Mt)"].round(6).tolist() == mv["change_mt"].round(6).tolist()
    assert (100 * got["change"]).round(1).tolist() == mv["change_pct"].tolist()
    # no tie at the boundary (TOPN would keep both)
    sixth = csv("movers").iloc[P.CUTTERS]["change_mt"]
    assert got["change (Mt)"].iloc[-1] < sixth


def test_safeguard_scheme_matches_part3(check):
    got = check("Safeguard scheme by year").set_index("year_label")
    sch = csv("safeguard_scheme").set_index("year")
    assert got.index.tolist() == sch.index.tolist() == ["2023-24", "2024-25"]
    assert got["facilities"].tolist() == sch["facilities"].tolist()
    assert got["above baseline"].tolist() == sch["above"].tolist()
    for col, want in (("covered (Mt)", "covered_mt"), ("before units (Mt)", "before_units_mt"),
                      ("baseline (Mt)", "baseline_mt"), ("gap to baseline (Mt)", "net_gap_mt"),
                      ("shortfall (Mt)", "shortfall_mt"), ("headroom (Mt)", "headroom_mt"),
                      ("SMCs surrendered (m)", "smcs_surrendered_m"), ("SMCs issued (m)", "smcs_issued_m")):
        assert got[col].round(2).tolist() == sch[want].tolist(), col
    assert (100 * got["ACCU share of units"]).round(1).tolist() == sch["accu_share_pct"].tolist()
    assert (got["above baseline share"] == got["above baseline"] / got["facilities"]).all()
    # the identities the measures promise: before units - baseline = gap = shortfall - headroom
    assert (got["before units (Mt)"] - got["baseline (Mt)"]).tolist() == pytest.approx(got["gap to baseline (Mt)"].tolist())
    assert (got["shortfall (Mt)"] - got["headroom (Mt)"]).tolist() == pytest.approx(got["gap to baseline (Mt)"].tolist())
    # "The Safeguard covers 45% of the corporate table's scope 1 in 2024-25" (README, Part 3)
    ys = csv("year_summary").set_index("year")
    share = sch["covered_mt"] / ys.loc[sch.index, "corp_scope1_mt"]
    assert got["share of corporate scope 1"].round(3).tolist() == share.round(3).tolist()
    assert round(100 * got.loc["2024-25", "share of corporate scope 1"]) == 45


def test_safeguard_sectors_match_part3(check):
    got = check("Safeguard sectors, latest year").set_index("sector")
    sec = csv("safeguard_sectors")
    sl = sec[sec["year"] == "2024-25"].set_index("sector")
    ch = csv("safeguard_sector_change").set_index("sector")
    assert sorted(got.index) == sorted(sl.index) == sorted(sec.loc[sec["year"] == "2023-24", "sector"])
    sl, ch = sl.loc[got.index], ch.loc[got.index]
    assert got["facilities"].tolist() == sl["facilities"].tolist()
    assert got["above baseline"].tolist() == sl["above"].tolist()
    for col, want in (("covered (Mt)", "covered_mt"), ("gap to baseline (Mt)", "net_gap_mt"),
                      ("shortfall (Mt)", "shortfall_mt")):
        assert got[col].round(2).tolist() == sl[want].tolist(), col
    assert (100 * got["methane share"]).round(1).tolist() == sl["methane_pct"].tolist()
    assert (100 * got["covered change on year"]).round(1).tolist() == ch["covered_change_pct"].tolist()
    assert (100 * got["baseline change on year"]).round(1).tolist() == ch["baseline_change_pct"].tolist()
    # coal mining: 49% of the shortfall (README, Part 3)
    assert round(100 * got.loc["Coal mining", "shortfall share"]) == 49
    assert got["shortfall share"].sum() == pytest.approx(1)


def test_safeguard_states_match_part3(check):
    got = check("Safeguard states, latest year").set_index("state")
    st = csv("safeguard_states")
    sl = st[st["year"] == "2024-25"].set_index("state").loc[got.index]
    assert got["facilities"].tolist() == sl["facilities"].tolist()
    assert got["covered (Mt)"].round(2).tolist() == sl["covered_mt"].tolist()
    assert got["shortfall (Mt)"].round(2).tolist() == sl["shortfall_mt"].tolist()
    assert (100 * got["covered share"]).round(1).tolist() == sl["covered_share_pct"].tolist()
    assert (100 * got["shortfall share"]).round(1).tolist() == sl["shortfall_share_pct"].tolist()
    assert got["covered share"].sum() == pytest.approx(1) and got["shortfall share"].sum() == pytest.approx(1)


def test_safeguard_corporations_match_part3(check):
    got = check("Corporations with the biggest Safeguard shortfall, latest year")
    cp = csv("safeguard_corporations")
    cl = cp[cp["year"] == "2024-25"].sort_values("shortfall_mt", ascending=False, kind="stable")
    top = cl.head(P.SHORT_CORPS)
    assert cl["shortfall_mt"].iloc[P.SHORT_CORPS - 1] > cl["shortfall_mt"].iloc[P.SHORT_CORPS]   # no tie for TOPN
    assert got["corporation_label"].tolist() == top["corporation"].tolist()
    assert got["facilities"].tolist() == top["facilities"].tolist()
    for col, want in (("covered (Mt)", "covered_mt"), ("shortfall (Mt)", "shortfall_mt"),
                      ("headroom (Mt)", "headroom_mt")):
        assert got[col].round(3).tolist() == top[want].tolist(), col
    assert (100 * got["shortfall share"]).round(1).tolist() == top["shortfall_share_pct"].tolist()
    assert (100 * got["share of scope 1 at Safeguard"]).round(1).tolist() == top["share_of_scope1_pct"].tolist()
    # "Woodside has the biggest shortfall (1.11 Mt)"; the top 10 hold 48% of the scheme's shortfall
    assert got.iloc[0]["corporation_label"] == "WOODSIDE ENERGY GROUP LTD"
    assert round(100 * got["shortfall share"].sum()) == 48


def test_totals_match_the_manifest(check, manifest):
    got = dict(check("Totals").values.tolist())
    assert got["corporate fact rows"] == manifest["fct_corporate_year"]["rows"]
    assert got["Safeguard fact rows"] == manifest["fct_safeguard_facility"]["rows"]
    assert got["double count rows"] == manifest["fct_double_count"]["rows"]
    assert got["Safeguard sites"] == manifest["dim_safeguard_site"]["rows"]
    assert got["corporations and RTC holders in dim_corporation"] == manifest["dim_corporation"]["rows"] - 1
    s1 = {c["name"]: c for c in manifest["fct_corporate_year"]["columns"]}["scope1_t"]["sum"]
    assert got["scope 1 incl. RTC holders, all years (Mt)"] == pytest.approx(s1 / 1e6, abs=1e-6)
    gj = {c["name"]: c for c in manifest["fct_corporate_year"]["columns"]}["energy_gj"]["sum"]
    assert got["energy incl. RTC holders, all years (PJ)"] == pytest.approx(gj / 1e6, abs=1e-6)
    assert got["corporations, all years"] == 915
    sch = csv("safeguard_scheme")
    assert got["covered emissions, both years (Mt)"] == pytest.approx(sch["covered_mt"].sum(), abs=0.01)
    assert got["units surrendered, both years (m)"] == pytest.approx(sch["units_surrendered_m"].sum(), abs=0.01)


# ---------------------------------------------------------------- the DAX file

@pytest.fixture(scope="module")
def dax():
    return (POWERBI / "measures.dax").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def code(dax):
    """The DAX without // comments."""
    return re.sub(r"//[^\n]*", "", dax)


@pytest.fixture(scope="module")
def defined(code):
    return re.findall(r"MEASURE (\w+)\[([^\]]+)\] =", code)


@pytest.fixture(scope="module")
def measure_blocks(code):
    """name -> its expression, up to the next MEASURE or the first EVALUATE."""
    body = code[:code.index("EVALUATE")]
    parts = re.split(r"\n\s*MEASURE (\w+)\[([^\]]+)\] =", body)
    return {parts[i + 1]: (parts[i], parts[i + 2]) for i in range(1, len(parts) - 1, 3)}


def test_measures_are_unique_and_every_used_measure_is_defined(code, defined):
    names = [m for _, m in defined]
    assert len(names) == len(set(names)) >= 40
    used = set(re.findall(r"(?<![\w\]])\[([^\]]+)\]", code))
    query_columns = set(re.findall(r'"([^"]+)"\s*,', code))
    assert used - set(names) - query_columns == set()


def test_brackets_balance(code, measure_blocks, defined):
    assert code.count("(") == code.count(")")
    assert code.count("{") == code.count("}")
    assert len(measure_blocks) == len(defined)
    for name, (_, expr) in measure_blocks.items():
        assert expr.count("(") == expr.count(")"), name


def test_dax_tables_and_columns_exist_in_the_export(code, manifest):
    pairs = re.findall(r"\b([a-z_]+)\[([a-z_0-9]+)\]", code)
    assert pairs
    assert {t for t, _ in pairs} <= set(manifest)
    for table, column in pairs:
        assert column in {c["name"] for c in manifest[table]["columns"]}, f"{table}[{column}]"
    used = {t for t, _ in pairs} | set(re.findall(r"\(\s*([a-z_]+)\s*\)", code))
    assert set(manifest) <= used


def test_measures_follow_the_rules(code, defined, measure_blocks, manifest):
    assert {t for t, _ in defined} <= set(manifest)
    assert "= BLANK" not in code, "use ISBLANK: in DAX 0 = BLANK() is true"
    assert "AVERAGE" not in code, "shares are ratios of sums, never averages"
    assert not re.search(r"\d[eE][+-]?\d", code), "write 1000000, not 1e6: keep to plain DAX number literals"
    for name, (table, expr) in measure_blocks.items():
        # every Safeguard sum or count is on facilities in the scheme
        if re.search(r"(SUM|DISTINCTCOUNT) \( fct_safeguard_facility\[", expr):
            assert "fct_safeguard_facility[in_scheme] = TRUE ()" in expr, name
        # "Corporate" measures count controlling corporations only: they filter reporter_type themselves, or
        # are built on another "Corporate" measure
        if name.startswith("Corporat") and "[Corporate " not in expr:
            assert 'KEEPFILTERS ( fct_corporate_year[reporter_type] = "Controlling corporation" )' in expr, name
        # facility counts are one year at a time
        if "DISTINCTCOUNT ( fct_safeguard_facility[facility_key] )" in expr:
            assert "HASONEVALUE ( dim_year[year_key] )" in expr, name
        # the double count is by year only: blank once a corporation is in context
        if "Counted Once (t)" in name or name == "Double Counted Scope 1 (t)":
            assert "NOT ISCROSSFILTERED ( dim_corporation ) && NOT ISFILTERED ( fct_corporate_year )" in expr, name


def test_dax_literals_exist_in_the_data(code, con):
    def values(table, column):
        return {v for (v,) in con.execute(f"select distinct {column} from {table}").fetchall()}
    roles = re.findall(r'dim_year\[part2_role\] = "([^"]+)"', code) + re.findall(
        r'TREATAS \( \{ "([^"]+)" \}, dim_year\[part2_role\]', code)
    assert set(roles) == {"start", "latest"} <= values("dim_year", "part2_role")
    for v in re.findall(r'reporter_type\] = "([^"]+)"', code) + re.findall(
            r'TREATAS \( \{ "([^"]+)" \}, dim_corporation\[reporter_type\]', code):
        assert v in values("fct_corporate_year", "reporter_type") | values("dim_corporation", "reporter_type")
    for v in re.findall(r'TREATAS \( \{ "([^"]+)" \}, dim_corporation\[part2_group\]', code):
        assert v in values("dim_corporation", "part2_group")
    assert f"TOPN (\n    {P.CUTTERS}," in code and f"TOPN (\n    {P.SHORT_CORPS}," in code
    assert f"TOPN ( {P.TOP_CORPS}, VALUES ( dim_corporation[corporation_key] )" in code


def test_one_check_query_per_checks_section_with_the_same_columns(dax, checks):
    evaluates = re.findall(r"// (\d)\. ([^\n]+)\nEVALUATE", dax)
    sections = re.findall(r"^### (\d)\. (.+)$", (POWERBI / "CHECKS.md").read_text(encoding="utf-8"), re.M)
    assert evaluates == sections
    assert len(evaluates) == len(re.findall(r"^EVALUATE", dax, re.M)) == len(checks) == 9
    blocks = re.split(r"\n// \d\. [^\n]+\nEVALUATE", dax)[1:]
    for (_, title), block in zip(evaluates, blocks):
        names = re.findall(r'^\s+"([^"]+)",', block, re.M)
        c = checks[title]
        want = [r[0] for r in c["rows"]] if title == "Totals" else c["headers"][1:]
        assert names == want, title


def test_check_notes_name_only_defined_measures(checks, defined):
    names = {m for _, m in defined}
    listed_any = 0
    for c in checks.values():
        listed = re.match(r"Measures?: (.*?)\. As a visual", c["note"])
        if not listed:
            continue
        listed_any += 1
        for name in listed.group(1).split(", "):
            assert name.strip() in names, f"{c['query']}: {name!r}"
    assert listed_any == 8


def test_every_measure_is_checked_or_built_on(code, defined):
    """Each measure appears in a check query, or another measure uses it."""
    queries = code[code.index("EVALUATE"):]
    body = code[:code.index("EVALUATE")]
    unchecked = [m for _, m in defined
                 if f"[{m}]" not in queries and body.count(f"[{m}]") < 2]   # its own definition is one
    assert unchecked == []


# ---------------------------------------------------------------- the build guide

@pytest.fixture(scope="module")
def guide():
    return (POWERBI / "POWERBI_GUIDE.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def columns(manifest):
    return {t: {c["name"] for c in info["columns"]} for t, info in manifest.items()}


def section(guide: str, start: str, end: str) -> str:
    return guide[guide.index(start):guide.index(end)]


def test_guide_row_counts_match_the_manifest(guide, manifest):
    loads = re.findall(r"^\| `(\w+)` \| `(\w+)\.parquet` \| ([\d,]+) \|", guide, re.M)
    assert {t for t, _, _ in loads} == set(manifest)
    for query, table, rows in loads:
        assert query == table
        assert int(rows.replace(",", "")) == manifest[table]["rows"], table
    facts = sum(t.startswith("fct_") for t in manifest)
    dims = sum(t.startswith("dim_") for t in manifest)
    assert facts + dims == len(manifest) and f"{facts} fact tables and {dims} dimensions" in guide


def test_guide_column_references_exist(guide, columns):
    refs = re.findall(r"`(\w+)\[(\w+)\]`", guide)
    assert len(refs) > 20
    for table, column in refs:
        assert column in columns[table], f"{table}[{column}]"


def test_guide_relationships_are_every_key_from_fact_to_dimension(guide, columns):
    rels = re.findall(r"^\| `(\w+)\[(\w+)\]` \| `(\w+)\[(\w+)\]` \| Many to one \| Single \|", guide, re.M)
    # every *_key column of a fact table that is also in a dimension, and nothing else
    facts = [t for t in columns if t.startswith("fct_")]
    dims = [t for t in columns if t.startswith("dim_")]
    expected = {(f, k, d, k) for f in facts for k in columns[f] if k.endswith("_key")
                for d in dims if k in columns[d]}
    assert set(rels) == expected and len(rels) == len(expected) == 6
    words = ["no", "one", "two", "three", "four", "five", "six", "seven"]
    assert f"Create exactly these {words[len(rels)]}:" in guide
    assert f"Model view should show exactly the {words[len(rels)]} in step 3" in guide
    diagram = re.findall(r"^    (\w+) +\|\|--o\{ (\w+) +: (\w+)$", guide, re.M)
    assert {(f, k, d, k) for d, f, k in diagram} == set(rels)


def test_guide_relationship_keys_are_unique_and_complete(con, guide):
    rels = re.findall(r"^\| `(\w+)\[(\w+)\]` \| `(\w+)\[(\w+)\]` \| Many to one", guide, re.M)
    for fact, key, dim, _ in rels:
        n, distinct = con.execute(f"select count(*), count(distinct {key}) from {dim}").fetchone()
        assert n == distinct, f"{dim}[{key}] is not unique"
        orphans = con.execute(f"select count(*) from {fact} where {key} is null or {key} not in "
                              f"(select {key} from {dim})").fetchone()[0]
        assert orphans == 0, f"{fact}[{key}]"


def test_guide_sort_columns_map_one_to_one(con, guide):
    sorts = re.findall(r"^\| `(\w+)\[(\w+)\]` \| `(\w+)` \|$", guide, re.M)
    assert {(t, c) for t, c, _ in sorts} == {("dim_year", "year_label"), ("dim_corporation", "latest_size_band")}
    for table, label, key in sorts:
        # Power BI's "Sort by column" needs one sort value per label, and the order must be the intended one
        pairs = con.execute(f"select distinct {label}, {key} from {table} where {label} is not null "
                            f"order by {key}").fetchall()
        assert len({p[0] for p in pairs}) == len({p[1] for p in pairs}) == len(pairs), table
    years = [y for (y,) in con.execute("select year_label from dim_year order by year_key").fetchall()]
    assert years == sorted(years)


def test_guide_names_only_defined_measures(guide, defined, columns):
    names = {m for _, m in defined}
    pages = section(guide, "## 6. Report pages", "## 7. Save and share")
    quoted = set(re.findall(r"`([A-Z][^`\[\]]*)`", pages))
    assert len(quoted) >= 25
    assert quoted <= names, quoted - names
    # bare lower-case names on the pages are columns of some table
    all_columns = set().union(*columns.values())
    bare = set(re.findall(r"`([a-z][a-z0-9_]*)`", pages))
    assert bare and bare <= all_columns, bare - all_columns
    rules = section(guide, "## 4. Measures", "## 5. Check the numbers")
    named = set(re.findall(r"`([A-Z][^`\[\]()]*(?:\(t\)|%))`", rules))
    assert len(named) >= 5 and named <= names, named - names


def test_guide_counts_the_measures_and_check_queries(guide, dax, defined):
    n = len(re.findall(r"^EVALUATE", dax, re.M))
    assert f"{len(defined)} measures, plus {n} check queries" in guide
    assert f"Run the {n} `EVALUATE` queries" in guide


def test_guide_hides_columns_that_exist(guide, columns):
    hide = section(guide, "Then hide what report users", "## 4. Measures")
    assert "every `*_key` and `*_id` column" in hide
    assert "scope12_published_t" in columns["fct_corporate_year"]
    assert {c for c in columns["dim_year"] if c.startswith("cer_national_")}


def test_guide_figures_match_the_analysis(guide, check, con, manifest):
    text = " ".join(guide.split())
    # the double count in the latest year, from check 1 (tied to Parts 1 and 2 above)
    latest = check("Corporate totals by year").iloc[-1]
    assert latest.iloc[0] == source.LATEST_YEAR == "2024-25"
    published, double, once = (float(latest[c]) for c in ("scope 1 (Mt)", "double counted (Mt)",
                                                          "scope 1 counted once (Mt)"))
    assert (f"In {source.LATEST_YEAR} that is {double:.3f} Mt: the corporate table adds up to "
            f"{published:.3f} Mt of scope 1, or {once:.3f} Mt with each station counted once") in text
    stations = {s.split(" Power Station")[0] for (s,) in con.execute(
        "select distinct station_name from fct_double_count where double_counted_t > 0").fetchall()}
    assert stations == {"Callide C", "Daandine"} and "Callide C and Daandine are reported in full" in text
    zero = con.execute("""select count(*) from fct_double_count
                          where double_counted_t = 0 and reporters_in_table < 2""").fetchone()[0]
    assert con.execute("select count(*) from fct_double_count where double_counted_t = 0").fetchone()[0] == zero
    assert f"(zero in the {zero} rows where fewer than two of its reporters are in it)" in text
    # rows against facilities in the latest Safeguard year
    rows, facilities = con.execute("""select count(*), count(distinct facility_key) from fct_safeguard_facility
                                      where in_scheme and year_key = 2025""").fetchone()
    assert f"{rows} rows for {facilities} facilities in {source.LATEST_YEAR}" in text and rows > facilities
    # responsible emitters not linked to a corporation (Part 3, section 7)
    unl = csv("safeguard_owner_match").query("year == @source.LATEST_YEAR and how == 'not linked'").iloc[0]
    assert f"{unl['emitters']} responsible emitters ({unl['covered_share_pct']:.1f}% of covered emissions)" in text
    assert text.count(f"{unl['covered_share_pct']:.1f}% of covered emissions") == 2
    # corporation-years whose linked covered emissions are above their published scope 1
    corps = csv("safeguard_corporations")
    over = corps.loc[corps["covered_above_scope1"], ["year", "corporation"]].values.tolist()
    assert over == [["2023-24", "QGC MIDSTREAM INVESTMENTS PTY LTD"], ["2024-25", "ONESTEEL MANUFACTURING PTY LIMITED"]]
    assert "(two corporation-years: QGC Midstream in 2023-24 and OneSteel in 2024-25)" in text
    # coverage and energy: the first years with a national total and with comparable energy
    first_total = con.execute("select min(year_label) from dim_year where cer_national_scope1_mt is not null").fetchone()[0]
    first_energy = con.execute("select min(year_label) from dim_year where net_energy_comparable").fetchone()[0]
    assert f"coverage starts in {first_total}" in text and f"Energy is only comparable from {first_energy} on" in text
    # size of the export
    size = sum(p.stat().st_size for p in (POWERBI / "data").glob("*.parquet"))
    assert "(under 0.5 MB)" in text and size < 0.5 * 1024 * 1024
    # the not-linked member
    assert "`corporation_key` -1" in text
    assert con.execute("select corporation_label from dim_corporation where corporation_key = -1").fetchone()[0] \
        == "(Safeguard emitter not linked to a corporation)" and '"(Safeguard emitter not linked to a corporation)"' in text
