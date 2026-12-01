"""A hand-made three-file snapshot whose expected query results are worked out by hand in the tests.

corp_2023-24  UTF-8 with BOM, current layout: ALPHA (ABN), BETA (ACN), GAMMA (address as ID,
              blank scope 2, footnote marker "GAMMA LIMITED2").
corp_2024-25  Windows-1252 with two lines above the header: ALPHA renamed LIMITED (same key),
              BETA renamed (same ACN), DELTA (invalid ABN, accented name, shared-facility note),
              EPSILON listed with no figures, blank padding and a table footnote.
rtc_2024-25   the old layout with no identifier column.

Power-station tables (data/raw/generation/ layout):
gen_2023-24   the old 8-column layout (UTF-8): Test Power Station reported in full by ALPHA LTD and, as
              "Test Power Station (facility)", by BETA PTY LTD (150,000 t each: counted twice); an FA row;
              a "-" for scope 2; corporate totals; an unquoted "Grand Total" line that splits into extra fields.
gen_2024-25   the current 14-column layout (Windows-1252, two lines above the header): Test Power Station
              by ALPHA LIMITED and DELTA CAFÉ PTY LTD (50,000 t each: counted twice); Other Station by
              DELTA and OMEGA PTY LTD, which is not in the corporate table (5,000 t: counted once); Split
              Station under ALPHA (10,000 t) and BETA HOLDINGS (5,000 t), different figures (not a double
              count); a station with no report; a corporate-total row cut short after the scope columns.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from nger import build

HEADER = ("Organisation name,Identifying details,Total scope 1 emissions (t CO2-e),"
          "Total scope 2 emissions (t CO2-e),Net energy consumed (GJ),Important notes\r\n")
SHARED_NOTE = ("Please note that where more than one person has operational control over a facility at the same "
               "time and no nomination of operational control has been made, data for the facility for the entire "
               "period must be reported by the controlling corporation of each entity with operational control. "
               "This results in the same facility being reported multiple times.DELTA CAFÉ PTY LTD and OMEGA PTY "
               "LTD, have each included the same data for the Test Power Station in their NGER reports.")

FILES = {
    "corp_2023-24": {"table": "corp", "year": "2023-24"},
    "corp_2024-25": {"table": "corp", "year": "2024-25"},
    "rtc_2024-25": {"table": "rtc", "year": "2024-25"},
}


GEN_FILES = {
    "gen_2023-24": {"table": "gen", "year": "2023-24", "format": "csv"},
    "gen_2024-25": {"table": "gen", "year": "2024-25", "format": "csv"},
}
_JV = "Please note that in some circumstances Joint Venture partners are required to report a full amount."
GEN_OLD_HEADER = ("Reporting Entity ,Facility Name,Type,Electricity Production (GJ),"
                  "Greenhouse Gas Emissions Scope 1 (t-CO2-e),Greenhouse Gas Emissions Scope 2 (t-CO2-e),"
                  "Greenhouse Gas Emissions Total Emissions (t-CO2-e),Important notes\n")
GEN_NEW_HEADER = ('Reporting entity,Facility name,Type,State,Electricity production (GJ),'
                  'Electricity production (MWh),"Total scope 1 emissions \n(t CO2-e)","Total scope 2 emissions \n'
                  '(t CO2-e)","Total emissions \n(t CO2-e)","Emission intensity \n(t CO2-e/ MWh)",Grid connected,'
                  'Grid,Primary fuel,Important notes\r\n')


def write_gen_fixture(gen: Path) -> None:
    gen.mkdir(parents=True, exist_ok=True)
    (gen / "gen_2023-24.csv").write_text(
        GEN_OLD_HEADER
        + f'ALPHA LTD,Test Power Station,F,"600,000","150,000",100,"150,100","{_JV}"\n'
        + 'ALPHA LTD,Small Units,FA,"1,000",20,-,20,N/A\n'
        + 'ALPHA LTD,Corporate Total,C,"601,000","150,020",100,"150,120",N/A\n'
        + f'BETA PTY LTD,Test Power Station (facility),F,"600,000","150,000",100,"150,100","{_JV}"\n'
        + 'BETA PTY LTD,Corporate Total,C,"600,000","150,000",100,"150,100",N/A\n'
        + 'Grand Total "1,201',
        encoding="utf-8")
    rows = [
        'ALPHA LIMITED,Test Power Station,F,QLD,"200,000","55,556","50,000",10,"50,010",0.90,On,NEM,Black Coal,-',
        'ALPHA LIMITED,Split Station,F,NSW,"40,000","11,111","10,000",0,"10,000",0.90,On,NEM,Gas,-',
        'ALPHA LIMITED,Corporate Total,C,-,"240,000","66,667","60,000",10,"60,010",-,-,-,-,-',
        'BETA HOLDINGS PTY LTD,Split Station,F,NSW,"20,000","5,556","5,000",0,"5,000",0.90,On,NEM,Gas,-',
        'BETA HOLDINGS PTY LTD,Corporate Total,C,,"20,000","5,556","5,000",0,"5,000"',
        'DELTA CAFÉ PTY LTD,Test Power Station (facility),F,QLD,"200,000","55,556","50,000",10,"50,010",0.90,On,NEM,Black Coal,-',
        'DELTA CAFÉ PTY LTD,Other Station,F,QLD,"30,000","8,333","5,000",0,"5,000",0.60,On,NEM,Gas,-',
        'DELTA CAFÉ PTY LTD,Corporate Total,C,-,"230,000","63,889","55,000",10,"55,010",-,-,-,-,-',
        'OMEGA PTY LTD,Other Station,F,QLD,"30,000","8,333","5,000",0,"5,000",0.60,On,NEM,Gas,-',
        'OMEGA PTY LTD,Corporate Total,C,-,"30,000","8,333","5,000",0,"5,000",-,-,-,-,-',
        'ZED POWER PTY LTD,Zed Power Station,FThe Clean Energy Regulator did not receive a section 19 report for '
        '2024-25 from this corporation.',
        'ZED POWER PTY LTD,Corporate Total,CN/A',
        'Grand Total,-,-,-,"520,000","144,445","120,000",20,"120,020",-,-,-,-,-',
        ',,,,,,,,,,,,,',
    ]
    (gen / "gen_2024-25.csv").write_bytes((
        "Greenhouse and energy information by designated generation facility 2024-25,,,,,,,,,,,,,\r\n"
        "Data as at 27/02/2026,,,,,,,,,,,,,\r\n" + GEN_NEW_HEADER + "\r\n".join(rows) + "\r\n").encode("cp1252"))


def write_fixture(raw: Path) -> None:
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "corp_2023-24.csv").write_bytes(b"\xef\xbb\xbf" + (
        HEADER
        + 'ALPHA LTD,74 115 061 375,"1,000,000","10,000","5,000,000",-\r\n'
        + 'BETA PTY LTD,005 620 860,"200,000","300,000","1,000,000",-\r\n'
        + 'GAMMA LIMITED2,"6TH FLOOR, LONDON","50,000",,"200,000",-\r\n').encode("utf-8"))
    (raw / "corp_2024-25.csv").write_bytes((
        "Greenhouse and energy information 2024-25,,,,,\r\n"
        "Data as at 27/02/2026,,,,,\r\n"
        + HEADER
        + 'ALPHA LIMITED,74 115 061 375,"900,000","8,000","4,500,000",-\r\n'
        + 'BETA HOLDINGS PTY LTD,005 620 860,"100,000","400,000","900,000",-\r\n'
        + f'DELTA CAFÉ PTY LTD,12 345 678 901,"60,000",0,"300,000","{SHARED_NOTE}"\r\n'
        + "EPSILON LTDThe Clean Energy Regulator did not receive a section 19 report for 2024-25 from this "
          "corporation.\r\n"
        + ",,,,,\r\n"
        + '"Please note that this is a table footnote."\r\n').encode("cp1252"))
    (raw / "rtc_2024-25.csv").write_text(
        "RTC holder,Total Scope 1 Emission (t CO2-e),Total Scope 2 Emission (t CO2-e),Total Energy Consumed (GJ)\n"
        'ZETA PTY LTD,"30,000","1,000","100,000"\n')


@pytest.fixture(scope="session")
def fixture_dirs(tmp_path_factory) -> dict:
    root = tmp_path_factory.mktemp("nger_fixture")
    raw = root / "raw"
    write_fixture(raw)
    write_gen_fixture(raw / "generation")
    totals = root / "totals.csv"
    totals.write_text("year,scope1_mt,scope2_mt,net_energy_pj,source_url,retrieved\n"
                      "2024-25,1.1,0.42,6.0,https://example.org,2026-11-30\n")
    db = build.build(root / "fixture.duckdb", raw, FILES, totals, raw / "generation", GEN_FILES)
    return {"raw": raw, "gen": raw / "generation", "db": db, "totals": totals}


@pytest.fixture(scope="session")
def fixture_out(fixture_dirs) -> dict:
    from nger import profile
    con = profile.connect(fixture_dirs["db"], latest_year="2024-25", top_n=3)
    try:
        out = profile.run_all(con)
        out["_named"] = profile.named_rows(con)
    finally:
        con.close()
    return out
