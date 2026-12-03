"""Part 4: export the star schema for Power BI. Writes powerbi/data/*.parquet and MANIFEST.json.

    python scripts/export_powerbi.py

Rebuilds data/nger.duckdb from the committed raw and reference files, builds
the star (sql/star_schema.sql) and checks it against that database. Power BI
Desktop reads Parquet natively, and the files are small and committed, so the
report can be built from a clone with no Python.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nger import build, source, star  # noqa: E402

OUT = ROOT / "powerbi" / "data"


def export(out: Path = OUT, db_path: Path = source.DB_PATH) -> dict:
    con = star.build(db_path)
    try:
        start, latest = con.execute("""
            select max(year_label) filter (where part2_role = 'start'),
                   max(year_label) filter (where part2_role = 'latest') from dim_year""").fetchone()
        manifest = {
            "source": "data/raw/ and data/reference/ (Clean Energy Regulator, CC BY 4.0), via data/nger.duckdb",
            "built_by": "sql/star_schema.sql (DuckDB)",
            "units": "t CO2-e for emissions and carbon units, GJ for energy; dim_year's CER national totals in Mt and PJ",
            "part2_years": {"start": start, "latest": latest},
            "tables": star.export(con, out),
        }
    finally:
        con.close()
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    build.build()
    manifest = export(args.out)
    for table, info in manifest["tables"].items():
        size = (args.out / f"{table}.parquet").stat().st_size / 1024
        print(f"wrote {table}.parquet: {info['rows']:,} rows, {len(info['columns'])} columns, {size:,.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
