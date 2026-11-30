"""A hand-made three-file snapshot whose expected query results are worked out by hand in the tests.

corp_2023-24  UTF-8 with BOM, current layout: ALPHA (ABN), BETA (ACN), GAMMA (address as ID,
              blank scope 2, footnote marker "GAMMA LIMITED2").
corp_2024-25  Windows-1252 with two lines above the header: ALPHA renamed LIMITED (same key),
              BETA renamed (same ACN), DELTA (invalid ABN, accented name, shared-facility note),
              EPSILON listed with no figures, blank padding and a table footnote.
rtc_2024-25   the old layout with no identifier column.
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
    totals = root / "totals.csv"
    totals.write_text("year,scope1_mt,scope2_mt,net_energy_pj,source_url,retrieved\n"
                      "2024-25,1.1,0.42,6.0,https://example.org,2026-11-30\n")
    db = build.build(root / "fixture.duckdb", raw, FILES, totals)
    return {"raw": raw, "db": db, "totals": totals}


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
