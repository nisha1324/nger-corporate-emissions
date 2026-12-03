"""Star schema for Power BI (Part 4).

The tables are built in DuckDB by sql/star_schema.sql from the project database
(data/nger.duckdb, which nger.build rebuilds from the committed raw files). This
module attaches that database read-only, runs the SQL in memory, checks that the
star still adds up to the tables it came from, and writes one Parquet file per
table.

Why a star: the corporate tables, the power-station double counts and the
Safeguard facilities have different grains, and a report needs to slice all
three by year and corporation. Each fact keeps the grain the CER publishes and
carries tonnes, never percentages or rankings, so every number in a report is a
sum or a ratio of sums and stays right under any filter.
"""
from __future__ import annotations

from pathlib import Path

import duckdb

from nger import changes, source

SQL = source.ROOT / "sql" / "star_schema.sql"

# (table, sort key). Rows are written in key order so a rebuild of the same
# inputs writes the same file.
TABLES = [
    ("fct_corporate_year", "corporate_row_id"),
    ("fct_safeguard_facility", "safeguard_row_id"),
    ("fct_double_count", "double_count_id"),
    ("dim_year", "year_key"),
    ("dim_corporation", "corporation_key"),
    ("dim_safeguard_site", "site_key"),
]

# fact -> the dimension keys it must find
FOREIGN_KEYS = {
    "fct_corporate_year": [("dim_year", "year_key"), ("dim_corporation", "corporation_key")],
    "fct_safeguard_facility": [("dim_year", "year_key"), ("dim_corporation", "corporation_key"),
                               ("dim_safeguard_site", "site_key")],
    "fct_double_count": [("dim_year", "year_key")],
}

NUMERIC = ("DOUBLE", "INTEGER", "BIGINT")
TOL = 1e-6   # tonnes; sums are compared after the same rows are added in a different order


class StarError(ValueError):
    """The star schema does not add up to its inputs."""


def build(db_path: Path = source.DB_PATH, latest_year: str = source.LATEST_YEAR,
          start_year: str | None = None) -> duckdb.DuckDBPyConnection:
    """An in-memory DuckDB database holding the star schema, built from `db_path`."""
    if start_year is None:
        with duckdb.connect(str(db_path), read_only=True) as src:
            start_year = changes.peak_year(src)
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    con.execute("SET threads = 1")
    con.execute("ATTACH ? AS src (READ_ONLY)", [str(db_path)])
    con.execute("SET VARIABLE start_year = ?", [start_year])
    con.execute("SET VARIABLE latest_year = ?", [latest_year])
    con.execute(SQL.read_text(encoding="utf-8"))
    check(con)
    return con


def _one(con, sql: str):
    return con.execute(sql).fetchone()[0]


def check(con) -> None:
    """Stop if the star lost, duplicated or changed anything from its inputs."""
    problems: list[str] = []

    def expect(what: str, got, want) -> None:
        if got != want:
            problems.append(f"{what}: {got!r}, expected {want!r}")

    def close(what: str, sql: str) -> None:
        """`sql` returns the largest absolute difference; NULL means nothing to compare."""
        gap = _one(con, sql)
        if gap is not None and gap > TOL:
            problems.append(f"{what}: off by up to {gap!r}")

    # one row per input row
    expect("fct_corporate_year rows", _one(con, "select count(*) from fct_corporate_year"),
           _one(con, "select count(*) from src.filings"))
    expect("fct_safeguard_facility rows", _one(con, "select count(*) from fct_safeguard_facility"),
           _one(con, "select count(*) from src.safeguard"))
    expect("fct_double_count rows", _one(con, "select count(*) from fct_double_count"),
           _one(con, "select count(*) from src.station_double_counts"))
    expect("dim_year rows", _one(con, "select count(*) from dim_year"),
           _one(con, "select count(distinct year) from src.filings"))
    expect("dim_safeguard_site rows", _one(con, "select count(*) from dim_safeguard_site"),
           _one(con, "select count(distinct site_id) from src.safeguard_sites"))
    expect("controlling corporations", _one(con, """select count(*) from dim_corporation
                                                    where reporter_type = 'Controlling corporation'"""),
           _one(con, "select count(distinct entity_id) from src.entities"))

    for table, key in TABLES:
        expect(f"{table}: duplicate or missing {key}",
               _one(con, f"select count(*) - count(distinct {key}) from {table}"), 0)
    expect("dim_corporation: duplicate corporation_label",
           _one(con, "select count(*) - count(distinct corporation_label) from dim_corporation"), 0)
    for fact, dims in FOREIGN_KEYS.items():
        for dim, key in dims:
            expect(f"{fact} rows with no {dim}",
                   _one(con, f"select count(*) from {fact} f anti join {dim} d using ({key})"), 0)

    # a corporation never has two rows in one year
    expect("corporations with two rows in a year", _one(con, """
        select count(*) from (select year_key, corporation_key from fct_corporate_year
                              group by all having count(*) > 1)"""), 0)

    # yearly totals as published, per table
    for col in ("scope1_t", "scope2_t", "energy_gj"):
        close(f"{col} by year and table", f"""
            with a as (select year_key, reporter_type, sum({col}) v from fct_corporate_year group by all),
                 b as (select cast(substr(year, 1, 4) as integer) + 1 as year_key,
                              case "table" when 'corp' then 'Controlling corporation' else 'RTC holder' end
                                  as reporter_type,
                              sum({col}) v
                       from src.filings group by all)
            select max(abs(coalesce(a.v, 0) - coalesce(b.v, 0)))
            from a full join b using (year_key, reporter_type)""")
    close("double counted by year", """
        with a as (select year_key, sum(double_counted_t) v from fct_double_count group by all),
             b as (select cast(substr(year, 1, 4) as integer) + 1 as year_key, sum(double_counted_t) v
                   from src.station_double_counts group by all)
        select max(abs(a.v - b.v)) from a full join b using (year_key)""")
    for col in ("covered_t", "baseline_t", "accus_issued_t", "before_units_t", "gap_t", "shortfall_t",
                "headroom_t", "units_surrendered_t", "smcs_issued_t", "net_t", "ch4_t"):
        close(f"Safeguard {col} by year and scheme", f"""
            with a as (select year_key, in_scheme, sum({col}) v from fct_safeguard_facility group by all),
                 b as (select cast(substr(year, 1, 4) as integer) + 1 as year_key, in_scheme, sum({col}) v
                       from src.safeguard_facilities group by all)
            select max(abs(coalesce(a.v, 0) - coalesce(b.v, 0)))
            from a full join b using (year_key, in_scheme)""")

    # every responsible emitter linked in Part 3 keeps its corporation
    expect("linked Safeguard rows that lost their corporation", _one(con, """
        select count(*) from fct_safeguard_facility
        where owner_link_rule <> 'not linked' and corporation_key = -1"""), 0)
    expect("unlinked Safeguard rows given a corporation", _one(con, """
        select count(*) from fct_safeguard_facility
        where owner_link_rule = 'not linked' and corporation_key <> -1"""), 0)
    # a linked corporation published a row in the corporate table that year
    expect("Safeguard rows linked to a corporation not in that year's table", _one(con, """
        select count(*) from fct_safeguard_facility s
        where corporation_key <> -1
          and not exists (select 1 from fct_corporate_year c
                          where c.year_key = s.year_key and c.corporation_key = s.corporation_key)"""), 0)

    # the gap identities hold on every row with a baseline
    close("gap = before units - baseline", """
        select max(abs(gap_t - (before_units_t - baseline_t))) from fct_safeguard_facility
        where baseline_t is not null""")
    close("shortfall - headroom = gap", """
        select max(abs(shortfall_t - headroom_t - gap_t)) from fct_safeguard_facility
        where baseline_t is not null""")

    expect("Part 2 years marked in dim_year",
           _one(con, "select string_agg(part2_role, ',' order by part2_role) from dim_year"), "latest,start")
    if problems:
        raise StarError("star schema check failed:\n  " + "\n  ".join(problems))


def profile(con, relation: str) -> dict:
    """Row count, schema, null counts and numeric totals of a table or file."""
    columns = con.execute(f"describe select * from {relation}").fetchall()
    exprs = ["count(*)"]
    for name, dtype, *_ in columns:
        exprs.append(f'count(*) - count("{name}")')
        if dtype in NUMERIC:
            exprs.append(f'sum("{name}")')
    values = list(con.execute(f"select {', '.join(exprs)} from {relation}").fetchone())
    out = {"rows": values.pop(0), "columns": []}
    for name, dtype, *_ in columns:
        col = {"name": name, "type": dtype, "nulls": values.pop(0)}
        if dtype in NUMERIC:
            total = values.pop(0)
            if total is None:
                col["sum"] = None
            else:
                # rounded so float summation order can't change the manifest
                col["sum"] = round(float(total), 3) if dtype == "DOUBLE" else int(total)
        out["columns"].append(col)
    return out


def export(con, out: Path) -> dict:
    """Write one Parquet file per table, read each back and compare it with
    the table it came from. Returns the manifest's table entries."""
    out.mkdir(parents=True, exist_ok=True)
    tables = {}
    for table, key in TABLES:
        path = out / f"{table}.parquet"
        target = str(path).replace("'", "''")
        con.execute(f"COPY (SELECT * FROM {table} ORDER BY {key}) TO '{target}' "
                    "(FORMAT parquet, COMPRESSION zstd)")
        expected = profile(con, table)
        reader = duckdb.connect()
        try:
            got = profile(reader, f"read_parquet('{target}')")
        finally:
            reader.close()
        if got != expected:
            raise StarError(f"{path.name} doesn't match {table}:\n{expected}\n{got}")
        tables[table] = expected
    return tables
