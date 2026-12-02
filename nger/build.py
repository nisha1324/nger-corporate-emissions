"""Load the parsed NGER tables into a local DuckDB database (data/nger.duckdb, gitignored).

Tables:
    filings          one row per corporation per year per table (see nger.load.COLUMNS)
    footnotes        table footnotes found below the data
    national_totals  the CER's stated national totals, from data/reference/cer_national_totals.csv
    entities         each corporation row's entity (the same corporation across years; nger.entities)
    suspect_ids      identifiers not used to link years (failed check digit, or borrowed)
    entity_years     view: one row per entity per year (sql/entity_years.sql)
    generation       the CER's designated generation facility tables (power stations; nger.generation)
    station_reports  view: power-station rows linked to that year's corporate entity (sql/station_reports.sql)
    station_double_counts  view: stations reported in full by more than one corporation (sql/station_double_counts.sql)
    safeguard        the CER's Safeguard Mechanism baselines and emissions tables (nger.safeguard)
    safeguard_facilities  view: Safeguard rows with the shortfall against the baseline (sql/safeguard_facilities.sql)
    safeguard_headlines   the CER's stated Safeguard scheme totals, from data/reference/cer_safeguard_headlines.csv
    safeguard_sites       each Safeguard facility-year's site (the same facility across years; nger.safeguard.assign_sites)
    safeguard_links       the hand-checked facility links and decisions (data/reference/safeguard_facility_links.csv)
    safeguard_site_years  view: one row per site per year (sql/safeguard_site_years.sql)
    safeguard_site_change view: each site from the first to the latest year (sql/safeguard_site_change.sql)
    safeguard_owners      each Safeguard year's responsible emitter with its controlling corporation, if linked
                          (nger.owners: same name, or data/reference/safeguard_emitter_links.csv)
    safeguard_corp_years  view: one row per linked corporation per year (sql/safeguard_corp_years.sql)
"""
from __future__ import annotations

from pathlib import Path

import duckdb

from nger import entities, generation, load, owners, safeguard, source


def build(db_path: Path = source.DB_PATH, raw_dir: Path = source.RAW_DIR,
          files: dict | None = None, totals_csv: Path | None = None,
          gen_dir: Path | None = None, gen_files: dict | None = None,
          sg_dir: Path | None = None, sg_files: dict | None = None, sg_headlines_csv: Path | None = None,
          sg_links_csv: Path | None = None, sg_emitter_links_csv: Path | None = None) -> Path:
    filings = load.load_all(raw_dir, files)
    gen = generation.load_all(gen_dir or source.GEN_DIR, gen_files)
    sg = safeguard.load_all(sg_dir or source.SAFEGUARD_DIR, sg_files)
    sg_headlines_csv = sg_headlines_csv or source.REFERENCE_DIR / "cer_safeguard_headlines.csv"
    sg_links = safeguard.load_links(sg_links_csv or source.SG_LINKS_CSV)
    sites = safeguard.assign_sites(sg, sg_links)
    footnotes = load.load_footnotes(raw_dir, files)
    ents, suspects = entities.resolve(filings)
    corp = filings[filings["table"] == "corp"].merge(ents, on=["table", "year", "row_no"])
    sg_owners = owners.assign_owners(sg, corp, owners.load_links(sg_emitter_links_csv or source.SG_EMITTER_LINKS_CSV))
    totals_csv = totals_csv or source.REFERENCE_DIR / "cer_national_totals.csv"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    try:
        con.execute("SET enable_progress_bar = false")
        con.register("filings_df", filings)
        con.register("footnotes_df", footnotes)
        con.execute("CREATE TABLE filings AS SELECT * FROM filings_df")
        con.execute("CREATE TABLE footnotes AS SELECT * FROM footnotes_df")
        con.register("entities_df", ents)
        con.register("suspects_df", suspects)
        con.execute("CREATE TABLE entities AS SELECT * FROM entities_df")
        con.execute("CREATE TABLE suspect_ids AS SELECT * FROM suspects_df")
        con.execute((source.ROOT / "sql" / "entity_years.sql").read_text())
        con.register("generation_df", gen)
        con.execute("CREATE TABLE generation AS SELECT * FROM generation_df")
        con.execute((source.ROOT / "sql" / "station_reports.sql").read_text())
        con.execute((source.ROOT / "sql" / "station_double_counts.sql").read_text())
        con.register("safeguard_df", sg)
        con.execute("CREATE TABLE safeguard AS SELECT * FROM safeguard_df")
        con.execute((source.ROOT / "sql" / "safeguard_facilities.sql").read_text())
        con.register("sites_df", sites)
        con.execute("CREATE TABLE safeguard_sites AS SELECT * FROM sites_df")
        con.register("sg_links_df", sg_links)
        con.execute("CREATE TABLE safeguard_links AS SELECT * FROM sg_links_df")
        con.execute((source.ROOT / "sql" / "safeguard_site_years.sql").read_text())
        con.execute((source.ROOT / "sql" / "safeguard_site_change.sql").read_text())
        con.register("sg_owners_df", sg_owners)
        con.execute("CREATE TABLE safeguard_owners AS SELECT * FROM sg_owners_df")
        con.execute((source.ROOT / "sql" / "safeguard_corp_years.sql").read_text())
        con.execute("CREATE TABLE safeguard_headlines AS SELECT * FROM read_csv(?, header = true, "
                    "columns = {'year': 'VARCHAR', 'metric': 'VARCHAR', 'value': 'DOUBLE', 'unit': 'VARCHAR', "
                    "'stated_as': 'VARCHAR', 'source_url': 'VARCHAR', 'retrieved': 'DATE'})",
                    [str(sg_headlines_csv)])
        con.execute("CREATE TABLE national_totals AS SELECT * FROM read_csv(?, header = true, "
                    "columns = {'year': 'VARCHAR', 'scope1_mt': 'DOUBLE', 'scope2_mt': 'DOUBLE', "
                    "'net_energy_pj': 'DOUBLE', 'source_url': 'VARCHAR', 'retrieved': 'DATE'})",
                    [str(totals_csv)])
    finally:
        con.close()
    return db_path
