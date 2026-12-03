"""Part 4: check values for the Power BI model. Writes powerbi/CHECKS.md.

    python scripts/powerbi_checks.py

Power BI Desktop is Windows-only, so the DAX in powerbi/measures.dax is not
run here. Instead each check query in that file has a twin below: DuckDB SQL
over the same Parquet files, written with the same logic as the DAX (sums and
ratios of sums, controlling corporations only for the "Corporate" measures,
facilities in the scheme only for the Safeguard ones). CHECKS.md lists what
the SQL returns. When the report is built, the DAX queries should print the
same numbers.

tests/test_powerbi.py ties these values back to the committed results of
Parts 1 to 3, so a match in Power BI means the report agrees with the README.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nger import star  # noqa: E402

DATA = ROOT / "powerbi" / "data"
OUT = ROOT / "powerbi" / "CHECKS.md"

CORP = "reporter_type = 'Controlling corporation'"
TOP_CORPS = 10       # Top 10 Share Of Corporate Scope 1 %
CUTTERS = 5          # check 4
SHORT_CORPS = 10     # check 8


def connect(data: Path = DATA) -> duckdb.DuckDBPyConnection:
    """A DuckDB connection with one view per exported Parquet file."""
    con = duckdb.connect()
    con.execute("set threads = 1")
    for table, _ in star.TABLES:
        path = str(data / f"{table}.parquet").replace("'", "''")
        con.execute(f"create view {table} as select * from read_parquet('{path}')")
    return con


def _rows(con, sql: str) -> list[tuple]:
    return con.execute(sql).fetchall()


# Safeguard measures as SQL over fct_safeguard_facility (alias f), scheme rows only
SG = {
    "facilities": "count(distinct f.facility_key) filter (where f.in_scheme)",
    "covered": "sum(f.covered_t) filter (where f.in_scheme)",
    "baseline": "sum(f.baseline_t) filter (where f.in_scheme)",
    "gap": "sum(f.gap_t) filter (where f.in_scheme)",
    "above": "count(distinct f.facility_key) filter (where f.in_scheme and f.gap_t > 0)",
    "shortfall": "sum(f.shortfall_t) filter (where f.in_scheme)",
    "headroom": "sum(f.headroom_t) filter (where f.in_scheme)",
    "ch4": "sum(f.ch4_t) filter (where f.in_scheme)",
    "accus": "sum(f.accus_surrendered_t) filter (where f.in_scheme)",
    "units": "sum(f.units_surrendered_t) filter (where f.in_scheme)",
    "smcs_surrendered": "sum(f.smcs_surrendered_t) filter (where f.in_scheme)",
    "smcs_issued": "sum(f.smcs_issued_t) filter (where f.in_scheme)",
    "before_units": "sum(f.before_units_t) filter (where f.in_scheme and not f.no_baseline)",
}


def checks(con) -> list[dict]:
    """One entry per check query: title, how to read it, headers, raw rows and
    a format per column ('text', 'int', 'mt', 'smt', 'pct', 'spct', 'num')."""
    out = []

    out.append({
        "query": "1. Corporate totals by year",
        "note": "Measures: Corporations Reporting, Corporate Scope 1 (t), Corporate Scope 2 (t), "
                "Double Counted Scope 1 (t), Corporate Scope 1 Counted Once (t), Corporate Scope 1 Change On Year %, "
                "Top 10 Share Of Corporate Scope 1 %, Scope 1 Coverage Of National Total %, Scope 1 Coverage Counted "
                "Once %, Scope 2 Coverage Of National Total %. As a visual: a table by "
                "`year_label` (sorted by `year_key`). Tonnes are shown in Mt. Double counted is blank in years with "
                "no power station counted twice; the change on year is blank in the first year; coverage is blank "
                "before 2014-15, when the CER started stating a national total. Coverage counts RTC holders too, as "
                "the CER's national total does.",
        "headers": ["year_label", "corporations", "scope 1 (Mt)", "scope 2 (Mt)", "double counted (Mt)",
                    "scope 1 counted once (Mt)", "scope 1 change on year", "top 10 share", "coverage",
                    "coverage counted once", "scope 2 coverage"],
        "formats": ["text", "int", "mt", "mt", "mt", "mt", "spct", "pct", "pct", "pct", "pct"],
        "rows": _rows(con, f"""
            with c as (
                select year_key,
                       count(distinct corporation_key) filter (where {CORP}) as corporations,
                       sum(scope1_t) filter (where {CORP})                   as s1,
                       sum(scope2_t) filter (where {CORP})                   as s2,
                       sum(scope1_t)                                         as s1_all,
                       sum(scope2_t)                                         as s2_all
                from fct_corporate_year group by year_key
            ),
            dc as (select year_key, sum(double_counted_t) as dc from fct_double_count group by year_key),
            per as (
                select year_key, corporation_key, sum(scope1_t) as s
                from fct_corporate_year where {CORP} group by year_key, corporation_key
            ),
            top as (
                select year_key, sum(s) as top_s
                from (select *, row_number() over (partition by year_key order by s desc) as rn
                      from per where s is not null)
                where rn <= {TOP_CORPS} group by year_key
            )
            select y.year_label, c.corporations, c.s1 / 1e6, c.s2 / 1e6, dc.dc / 1e6,
                   (c.s1 - coalesce(dc.dc, 0)) / 1e6,
                   c.s1 / p.s1 - 1,
                   top.top_s / c.s1,
                   c.s1_all / (y.cer_national_scope1_mt * 1e6),
                   (c.s1_all - coalesce(dc.dc, 0)) / (y.cer_national_scope1_mt * 1e6),
                   c.s2_all / (y.cer_national_scope2_mt * 1e6)
            from dim_year y
            join c using (year_key)
            left join dim_year py on py.year_index = y.year_index - 1
            left join c p on p.year_key = py.year_key
            left join dc using (year_key)
            left join top using (year_key)
            order by y.year_key"""),
    })

    out.append({
        "query": "2. Part 2 groups, start to latest year",
        "note": "Measures: Corporations Reporting, Corporate Scope 1 Start (t), Corporate Scope 1 Latest (t), "
                "Corporate Scope 1 Change Start To Latest (t). As a visual: a table by `part2_group`. Start is "
                "2018-19 (the peak) and latest 2024-25, from `dim_year[part2_role]`. The corporations column counts "
                "every corporation in the group over all years; \"outside the two years\" are corporations in "
                "neither year, so their figures are blank. The changes add up to the fall in Part 2.",
        "headers": ["part2_group", "corporations", "start (Mt)", "latest (Mt)", "change (Mt)"],
        "formats": ["text", "int", "mt", "mt", "smt"],
        "rows": _rows(con, f"""
            with g as (
                select d.part2_group, f.corporation_key, f.scope1_t, y.part2_role
                from fct_corporate_year f
                join dim_corporation d using (corporation_key)
                join dim_year y using (year_key)
                where f.{CORP}
            ),
            s as (
                select part2_group, count(distinct corporation_key) as n,
                       sum(scope1_t) filter (where part2_role = 'start')  as s0,
                       sum(scope1_t) filter (where part2_role = 'latest') as s1
                from g where part2_group is not null group by part2_group
            )
            select part2_group, n, s0 / 1e6, s1 / 1e6,
                   case when s0 is null and s1 is null then null
                        else (coalesce(s1, 0) - coalesce(s0, 0)) / 1e6 end
            from s order by part2_group"""),
    })

    out.append({
        "query": "3. Size bands, latest year",
        "note": "Measures: Corporations Reporting, Corporate Scope 1 (t), Share Of Corporate Scope 1 %. As a visual: "
                "a table by `latest_size_band` (sorted by `latest_size_band_sort`), filtered to `part2_role` = "
                "latest. Bands are Part 1's, on each corporation's scope 1 + scope 2 in the latest year.",
        "headers": ["latest_size_band", "corporations", "scope 1 (Mt)", "share of scope 1"],
        "formats": ["text", "int", "mt", "pct"],
        "rows": _rows(con, f"""
            with g as (
                select d.latest_size_band_sort as band_sort, d.latest_size_band as band,
                       f.corporation_key, f.scope1_t
                from fct_corporate_year f
                join dim_corporation d using (corporation_key)
                join dim_year y using (year_key)
                where f.{CORP} and y.part2_role = 'latest'
            )
            select band, count(distinct corporation_key), sum(scope1_t) / 1e6,
                   sum(scope1_t) / sum(sum(scope1_t)) over ()
            from g group by band_sort, band order by band_sort nulls first"""),
    })

    out.append({
        "query": "4. Biggest cutters, start to latest year",
        "note": "Measures: Corporate Scope 1 Start (t), Corporate Scope 1 Latest (t), Corporate Scope 1 Change "
                "Start To Latest (t), Corporate Scope 1 Change Start To Latest %. As a visual: a table by "
                "`corporation_label` filtered to `part2_group` = in both years, sorted by the change, top "
                f"{CUTTERS}. Names are each corporation's latest. Genuity's cut is mostly Callide C leaving its "
                "report (Part 2); the model shows it as published.",
        "headers": ["corporation_label", "start (Mt)", "latest (Mt)", "change (Mt)", "change"],
        "formats": ["text", "mt", "mt", "smt", "spct"],
        "rows": _rows(con, f"""
            with g as (
                select d.corporation_label,
                       sum(f.scope1_t) filter (where y.part2_role = 'start')  as s0,
                       sum(f.scope1_t) filter (where y.part2_role = 'latest') as s1
                from fct_corporate_year f
                join dim_corporation d using (corporation_key)
                join dim_year y using (year_key)
                where f.{CORP} and d.part2_group = 'in both years'
                group by d.corporation_label
            )
            select corporation_label, s0 / 1e6, s1 / 1e6, (coalesce(s1, 0) - coalesce(s0, 0)) / 1e6,
                   (coalesce(s1, 0) - coalesce(s0, 0)) / nullif(s0, 0)
            from g order by (coalesce(s1, 0) - coalesce(s0, 0)) limit {CUTTERS}"""),
    })

    out.append({
        "query": "5. Safeguard scheme by year",
        "note": "Measures: Safeguard Facilities, Covered Emissions (t), Before Units (t), Baseline (t), Gap To Baseline "
                "(t), Facilities Above Baseline, Facilities Above Baseline %, Shortfall (t), Headroom (t), ACCU Share "
                "Of Units Surrendered %, SMCs Surrendered, SMCs Issued, Share Of Scope 1 At Safeguard Facilities %. As a visual: a table "
                "by `year_label`, filtered to `has_safeguard_table` = true. Facilities in the scheme only (58B "
                "eligible facilities left out). Above baseline share is of all facilities, including the one with "
                "no baseline in 2024-25. Before units is covered emissions plus ACCUs issued to the facility, over facilities with a "
                "baseline, so before units minus baseline is the gap. The last column is covered emissions against all corporations' scope 1.",
        "headers": ["year_label", "facilities", "covered (Mt)", "before units (Mt)", "baseline (Mt)",
                    "gap to baseline (Mt)", "above baseline", "above baseline share", "shortfall (Mt)",
                    "headroom (Mt)", "ACCU share of units", "SMCs surrendered (m)", "SMCs issued (m)",
                    "share of corporate scope 1"],
        "formats": ["text", "int", "mt", "mt", "mt", "smt", "int", "pct", "mt", "mt", "pct", "mt", "mt", "pct"],
        "rows": _rows(con, f"""
            with s as (
                select f.year_key, {SG['facilities']} as n, {SG['covered']} as cov,
                       {SG['before_units']} as before, {SG['baseline']} as base,
                       {SG['gap']} as gap, {SG['above']} as above, {SG['shortfall']} as short,
                       {SG['headroom']} as head, {SG['accus']} as accus, {SG['units']} as units,
                       {SG['smcs_surrendered']} as smcs_s, {SG['smcs_issued']} as smcs
                from fct_safeguard_facility f group by f.year_key
            ),
            c as (select year_key, sum(scope1_t) as s1 from fct_corporate_year where {CORP} group by year_key)
            select y.year_label, n, cov / 1e6, before / 1e6, base / 1e6, gap / 1e6, above, above / n,
                   short / 1e6, head / 1e6, accus / units, smcs_s / 1e6, smcs / 1e6, cov / c.s1
            from s join dim_year y using (year_key) join c using (year_key)
            where y.has_safeguard_table order by y.year_key"""),
    })

    out.append({
        "query": "6. Safeguard sectors, latest year",
        "note": "Measures: Safeguard Facilities, Covered Emissions (t), Methane Share Of Covered %, Gap To Baseline "
                "(t), Facilities Above Baseline, Shortfall (t), Shortfall Share Of Scheme %, Covered Emissions "
                "Change On Year %, Baseline Change On Year %. As a visual: a table by `sector` (from "
                "`dim_safeguard_site`), filtered to `part2_role` = latest, sorted by covered emissions. The "
                "changes compare all of a sector's facilities in each year, so facilities entering and leaving "
                "count (Part 3, section 3).",
        "headers": ["sector", "facilities", "covered (Mt)", "methane share", "gap to baseline (Mt)", "above baseline",
                    "shortfall (Mt)", "shortfall share", "covered change on year", "baseline change on year"],
        "formats": ["text", "int", "mt", "pct", "smt", "int", "mt", "pct", "spct", "spct"],
        "rows": _rows(con, f"""
            with s as (
                select d.sector, y.year_index, y.part2_role,
                       {SG['facilities']} as n, {SG['covered']} as cov, {SG['ch4']} as ch4, {SG['gap']} as gap,
                       {SG['above']} as above, {SG['shortfall']} as short, {SG['baseline']} as base
                from fct_safeguard_facility f
                join dim_safeguard_site d using (site_key)
                join dim_year y using (year_key)
                group by d.sector, y.year_index, y.part2_role
            ),
            latest as (select * from s where part2_role = 'latest'),
            prev as (select s.* from s join latest l on s.sector = l.sector and s.year_index = l.year_index - 1)
            select l.sector, l.n, l.cov / 1e6, l.ch4 / l.cov, l.gap / 1e6, l.above, l.short / 1e6,
                   l.short / sum(l.short) over (), l.cov / p.cov - 1, l.base / p.base - 1
            from latest l left join prev p using (sector)
            order by l.cov desc"""),
    })

    out.append({
        "query": "7. Safeguard states, latest year",
        "note": "Measures: Safeguard Facilities, Covered Emissions (t), Covered Share Of Scheme %, Shortfall (t), "
                "Shortfall Share Of Scheme %. As a visual: a table by `state`, filtered to `part2_role` = latest. "
                "States are as the CER publishes them: \"National\" for 4 transport facilities, and \"QLD; SA\" for "
                "the South West Queensland Pipeline, which crosses the border.",
        "headers": ["state", "facilities", "covered (Mt)", "covered share", "shortfall (Mt)", "shortfall share"],
        "formats": ["text", "int", "mt", "pct", "mt", "pct"],
        "rows": _rows(con, f"""
            with s as (
                select d.state, {SG['facilities']} as n, {SG['covered']} as cov, {SG['shortfall']} as short
                from fct_safeguard_facility f
                join dim_safeguard_site d using (site_key)
                join dim_year y using (year_key)
                where y.part2_role = 'latest'
                group by d.state
            )
            select state, n, cov / 1e6, cov / sum(cov) over (), short / 1e6, short / sum(short) over ()
            from s order by cov desc"""),
    })

    out.append({
        "query": "8. Corporations with the biggest Safeguard shortfall, latest year",
        "note": "Measures: Safeguard Facilities, Covered Emissions (t), Shortfall (t), Headroom (t), Shortfall Share "
                "Of Scheme %, Share Of Scope 1 At Safeguard Facilities %. As a visual: a table by "
                "`corporation_label`, filtered to `reporter_type` = Controlling corporation and `part2_role` = "
                f"latest, top {SHORT_CORPS} by shortfall. The shortfall share is of the whole scheme, including "
                "facilities not linked to a corporation (Part 3, section 7).",
        "headers": ["corporation_label", "facilities", "covered (Mt)", "shortfall (Mt)", "headroom (Mt)",
                    "shortfall share", "share of scope 1 at Safeguard"],
        "formats": ["text", "int", "mt", "mt", "mt", "pct", "pct"],
        "rows": _rows(con, f"""
            with latest as (select year_key from dim_year where part2_role = 'latest'),
            total as (
                select {SG['shortfall']} as short from fct_safeguard_facility f where f.year_key in (from latest)
            ),
            s as (
                select f.corporation_key, {SG['facilities']} as n, {SG['covered']} as cov,
                       {SG['shortfall']} as short, {SG['headroom']} as head
                from fct_safeguard_facility f
                where f.year_key in (from latest) and f.corporation_key <> -1
                group by f.corporation_key
            ),
            c as (
                select corporation_key, sum(scope1_t) as s1 from fct_corporate_year
                where {CORP} and year_key in (from latest) group by corporation_key
            )
            select d.corporation_label, s.n, s.cov / 1e6, s.short / 1e6, s.head / 1e6, s.short / total.short,
                   s.cov / c.s1
            from s join dim_corporation d using (corporation_key) left join c using (corporation_key), total
            where s.n > 0
            order by s.short desc limit {SHORT_CORPS}"""),
    })

    totals = _rows(con, f"""
        select (select count(*) from fct_corporate_year),
               (select count(*) from fct_safeguard_facility),
               (select count(*) from fct_double_count),
               (select sum(scope1_t) / 1e6 from fct_corporate_year),
               (select sum(energy_gj) / 1e6 from fct_corporate_year),
               (select count(distinct corporation_key) from fct_corporate_year where {CORP}),
               (select {SG['covered']} / 1e6 from fct_safeguard_facility f),
               (select {SG['units']} / 1e6 from fct_safeguard_facility f),
               (select count(*) from dim_safeguard_site),
               (select count(*) - 1 from dim_corporation)""")[0]
    labels = ["corporate fact rows", "Safeguard fact rows", "double count rows",
              "scope 1 incl. RTC holders, all years (Mt)", "energy incl. RTC holders, all years (PJ)",
              "corporations, all years",
              "covered emissions, both years (Mt)", "units surrendered, both years (m)", "Safeguard sites",
              "corporations and RTC holders in dim_corporation"]
    out.append({
        "query": "9. Totals",
        "note": "A single row in DAX; shown here as one line per value. Corporations over all years count each "
                "corporation once, however many years it reported.",
        "headers": ["column", "value"],
        "formats": ["text", "num"],
        "rows": list(zip(labels, totals)),
    })
    return out


def fmt(value, how: str) -> str:
    if value is None:
        return "(blank)"
    if how == "text":
        return str(value)
    if how == "int":
        return f"{int(value):,}"
    if how == "mt":
        return f"{value:,.3f}"
    if how == "smt":
        return f"{value:+,.3f}".replace("-", "−")
    if how == "pct":
        return f"{100 * value:.2f}%"
    if how == "spct":
        return f"{100 * value:+.2f}%".replace("-", "−")
    if how == "num":
        return f"{value:,.3f}" if isinstance(value, float) else f"{int(value):,}"
    raise ValueError(how)


def build(data: Path = DATA) -> str:
    con = connect(data)
    L = ["# Power BI check values", "",
         "*Generated by `scripts/powerbi_checks.py` from the Parquet files in `powerbi/data/`. "
         "Do not edit by hand.*", "",
         "Once the measures are in the model, run the `EVALUATE` queries at the end of "
         "[`measures.dax`](measures.dax) in DAX query view and compare. The DAX results also show their sort "
         "columns (`year_key`, `latest_size_band_sort`). Tonnes are shown in Mt (and carbon units in millions) to "
         "three decimal places and shares to two; Power BI's numbers should match to the last digit shown. Each "
         "value here is computed from the Parquet files with the same logic as the DAX, and tests tie the values "
         "to the committed results of Parts 1 to 3 behind the README.", ""]
    for c in checks(con):
        L += [f"### {c['query']}", "", c["note"], "",
              "| " + " | ".join(c["headers"]) + " |",
              "|" + "".join(" --- |" if f == "text" else " ---: |" for f in c["formats"])]
        for row in c["rows"]:
            L.append("| " + " | ".join(fmt(v, how) for v, how in zip(row, c["formats"])) + " |")
        L.append("")
    return "\n".join(L)


def main() -> int:
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
