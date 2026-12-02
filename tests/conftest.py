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
Safeguard tables (data/raw/safeguard/ layout; expected results worked by hand in tests/test_safeguard.py):
safeguard_2023-24  Windows-1252 (an en dash in a name): Alpha Mine (coal, 70,000 t short, ACCUs issued added
                   back), Beta Mine split between two responsible emitters (one 20,000 t short, one 10,000 t of
                   headroom), Gamma Gas Plant (100,000 t of headroom), a 58B eligible facility (left out of the
                   scheme totals) and Epsilon Plant on a multi-year monitoring period (still 50,000 t above).
safeguard_2024-25  UTF-8: Alpha Mine (90,000 t short, ACCUs deemed surrendered, a note over two lines), Gamma
                   renamed "Gamma Gas Plant - Train 1" (linked by hand), a facility with no baseline ("N/A"), a
                   national transport facility, and Epsilon Plant fallen below the threshold (a 58B eligible
                   facility, 40,000 t).
sg_links.csv       the hand link Gamma Gas Plant -> Gamma Gas Plant - Train 1, and a "not linked" decision
                   (ignored). Sites: Alpha and Gamma continue; Beta leaves the table; Epsilon falls below the
                   threshold; Zeta and Eta are new; Delta Smelter is outside the scheme (58B in its only year).
sg_emitter_links.csv  responsible emitter -> corporation (expected results in tests/test_owners.py): ALPHA COAL
                   -> ALPHA LTD / ALPHA LIMITED (group name, both years); in 2023-24 Beta Mine's two emitters go to
                   different corporations (OLD OWNER -> BETA PTY LTD, NEW OWNER -> ALPHA LTD, published
                   ownership). GAMMA ENERGY, EPSILON, ZETA and ETA stay unlinked (GAMMA LIMITED's 50,000 t of scope 1
                   could not hold Gamma's 900,000 t; tested in tests/test_owners.py).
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


SG_FILES = {
    "safeguard_2023-24": {"table": "safeguard", "year": "2023-24", "format": "csv"},
    "safeguard_2024-25": {"table": "safeguard", "year": "2024-25", "format": "csv"},
}
SG_HEADER = ("Facility name,Responsible emitter,State/Territory of operation,ANZSIC,ERC,Baseline emissions number,"
             "Covered emissions,Borrowing adjustment amount,ACCUs issued,ACCUs deemed surrendered,ACCUs surrendered,"
             "SMCs surrendered,Net emissions number,Net position number,SMCs issued,Units relinquished,"
             "Cumulative MYMP net emissions number,Cumulative MYMP net position number,GHG Carbon dioxide,"
             "GHG Methane,GHG Nitrous oxide,GHG Other,Notes\r\n")
SG_MYMP = "Please refer to the Multi-year monitoring period reported emissions data table for more information."


def write_sg_fixture(sg: Path) -> None:
    sg.mkdir(parents=True, exist_ok=True)
    rows_2324 = [
        'Alpha Mine,ALPHA COAL PTY LTD,QLD,Coal mining (060),0.951,"200,000","260,000",0,"10,000",0,"50,000",'
        '"20,000","200,000",0,0,0,-,-,"60,000","200,000",0,0,-',
        'Beta Mine,OLD OWNER PTY LTD,WA,Metal ore mining (080),0.951,"100,000","120,000",0,0,0,"20,000",0,'
        '"100,000",0,0,0,-,-,"120,000",0,0,0,-',
        'Beta Mine,NEW OWNER PTY LTD,WA,Metal ore mining (080),0.951,"100,000","90,000",0,0,0,0,0,"90,000",'
        '"-10,000","10,000",0,-,-,"90,000",0,0,0,-',
        'Gamma Gas Plant,GAMMA ENERGY LTD,WA,Oil and gas extraction (070),0.951,"1,000,000","900,000",0,0,0,0,0,'
        '"900,000","-100,000","100,000",0,-,-,"850,000","50,000",0,0,-',
        'Delta Smelter – Small,DELTA METALS LIMITED,NSW,Basic non-ferrous metal manufacturing (213),0.951,'
        '"100,000","60,000",0,0,0,0,0,"60,000","-40,000","40,000",0,-,-,"60,000",0,0,0,'
        'The facility is an eligible facility under 58B.',
        'Epsilon Plant,EPSILON CHEMICALS PTY LTD,QLD,Other basic chemical product manufacturing (189),0.990,'
        f'"300,000","350,000",0,0,0,0,0,"350,000","50,000",0,0,"500,000","20,000","340,000",0,"10,000",0,{SG_MYMP}',
    ]
    (sg / "safeguard_2023-24.csv").write_bytes((SG_HEADER + "\r\n".join(rows_2324) + "\r\n").encode("cp1252"))
    rows_2425 = [
        'Alpha Mine,ALPHA COAL PTY LTD,QLD,Coal mining (060),0.902,"180,000","270,000",0,0,"20,000","50,000",'
        '"20,000","180,000",0,0,0,-,-,"70,000","200,000",0,0,"As the facility surrendered 30% or more of its '
        'baseline in ACCUs, see the letter.\n\nSecond paragraph."',
        'Gamma Gas Plant - Train 1,GAMMA ENERGY LTD,WA,Oil and gas extraction (070),0.902,"900,000","880,000",0,0,0,'
        '0,0,"880,000","-20,000","20,000",0,-,-,"830,000","50,000",0,0,-',
        'Zeta Works,ZETA FOODS PTY LTD,QLD,Meat and meat product manufacturing (111),0.902,N/A,"110,000",0,0,0,0,'
        '0,"110,000",N/A,0,0,-,-,"110,000",0,0,0,The facility has no production variable applicable to its '
        'activities and therefore no baseline has been set by the CER.',
        'Eta Air National Transport Facility,ETA AIR LTD,National,Air and space transport (490),0.902,"500,000",'
        '"480,000",0,0,0,0,0,"480,000","-20,000",0,0,-,-,"475,000",0,"5,000",0,-',
        'Epsilon Plant,EPSILON CHEMICALS PTY LTD,QLD,Other basic chemical product manufacturing (189),0.902,'
        '"100,000","40,000",0,0,0,0,0,"40,000","-60,000",0,0,-,-,"40,000",0,0,0,'
        'The facility is an eligible facility under 58B.',
    ]
    (sg / "safeguard_2024-25.csv").write_bytes((SG_HEADER + "\r\n".join(rows_2425) + "\r\n").encode("utf-8"))


def write_sg_links(path: Path) -> None:
    path.write_text(
        "year_from,facility_from,year_to,facility_to,decision,reason,source\n"
        "2023-24,Gamma Gas Plant,2024-25,Gamma Gas Plant - Train 1,linked,Same plant renamed.,fixture\n"
        '2023-24,Beta Mine,2024-25,Eta Air National Transport Facility,not linked,"Different industry, so not '
        'linked.",fixture\n')


def write_sg_emitter_links(path: Path) -> None:
    path.write_text(
        "year,emitter,corporation,evidence,reason,source\n"
        "2023-24,ALPHA COAL PTY LTD,ALPHA LTD,group name,Same group name.,\n"
        "2024-25,ALPHA COAL PTY LTD,ALPHA LIMITED,group name,Same group name.,\n"
        "2023-24,OLD OWNER PTY LTD,BETA PTY LTD,published ownership,Owned by Beta.,fixture\n"
        "2023-24,NEW OWNER PTY LTD,ALPHA LTD,published ownership,Bought by Alpha during the year.,fixture\n")


def write_sg_headlines(path: Path) -> None:
    path.write_text(
        "year,metric,value,unit,stated_as,source_url,retrieved\n"
        "2023-24,covered_facilities,4,facilities,4 facilities,https://example.org,2026-12-01\n"
        "2023-24,smcs_issued,0.11,million units,0.11 million,https://example.org,2026-12-01\n"
        "2024-25,covered_emissions,1.7,Mt,1.7 Mt,https://example.org,2026-12-01\n"
        "2024-25,total_excess,0.2,Mt,0.2 Mt,https://example.org,2026-12-01\n")


@pytest.fixture(scope="session")
def fixture_dirs(tmp_path_factory) -> dict:
    root = tmp_path_factory.mktemp("nger_fixture")
    raw = root / "raw"
    write_fixture(raw)
    write_gen_fixture(raw / "generation")
    totals = root / "totals.csv"
    totals.write_text("year,scope1_mt,scope2_mt,net_energy_pj,source_url,retrieved\n"
                      "2024-25,1.1,0.42,6.0,https://example.org,2026-11-30\n")
    write_sg_fixture(raw / "safeguard")
    sg_headlines = root / "sg_headlines.csv"
    write_sg_headlines(sg_headlines)
    sg_links = root / "sg_links.csv"
    write_sg_links(sg_links)
    sg_emitter_links = root / "sg_emitter_links.csv"
    write_sg_emitter_links(sg_emitter_links)
    db = build.build(root / "fixture.duckdb", raw, FILES, totals, raw / "generation", GEN_FILES,
                     raw / "safeguard", SG_FILES, sg_headlines, sg_links, sg_emitter_links)
    return {"raw": raw, "gen": raw / "generation", "sg": raw / "safeguard", "db": db, "totals": totals,
            "sg_links": sg_links}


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
