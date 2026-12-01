"""The power-station table parser (nger.generation) on the hand-made fixture, plus an xlsx and bad layouts."""
from __future__ import annotations

import math

import openpyxl
import pandas as pd
import pytest

from nger import generation as G
from nger.load import LayoutError

from .conftest import GEN_FILES, GEN_OLD_HEADER


@pytest.fixture(scope="module")
def gen(fixture_dirs) -> pd.DataFrame:
    return G.load_all(fixture_dirs["gen"], GEN_FILES)


def test_rows_kept_and_totals_skipped(gen):
    assert gen.groupby("year").size().to_dict() == {"2023-24": 5, "2024-25": 12}
    assert not gen["reporter"].str.lower().str.startswith("grand total").any()
    assert gen.groupby(["year", "type"]).size().to_dict() == {
        ("2023-24", "C"): 2, ("2023-24", "F"): 2, ("2023-24", "FA"): 1,
        ("2024-25", "C"): 5, ("2024-25", "F"): 7}


def test_encodings_and_names(gen):
    assert gen.groupby("year")["encoding"].first().to_dict() == {"2023-24": "utf-8", "2024-25": "cp1252"}
    assert "DELTA CAFÉ PTY LTD" in set(gen["reporter"])
    assert gen.loc[gen["reporter"] == "ALPHA LIMITED", "reporter_key"].iloc[0] == "ALPHA LTD"


def test_facility_key_drops_the_facility_marker(gen):
    beta = gen[(gen["reporter"] == "BETA PTY LTD") & (gen["type"] == "F")].iloc[0]
    assert beta["facility"] == "Test Power Station (facility)" and beta["facility_key"] == "TEST POWER STATION"
    assert G.facility_key("Callide C Power Station (Facility) ") == "CALLIDE C POWER STATION"
    assert G.facility_key("Facility") == "FACILITY"                  # a name that is only the word stays


def test_numbers_and_missing(gen):
    fa = gen[gen["type"] == "FA"].iloc[0]
    assert fa["scope1_t"] == 20 and math.isnan(fa["scope2_t"])      # "-" is missing, never 0
    alpha = gen[(gen["year"] == "2023-24") & (gen["facility_key"] == "TEST POWER STATION")
                & (gen["reporter"] == "ALPHA LTD")].iloc[0]
    assert (alpha["electricity_gj"], alpha["scope1_t"], alpha["scope2_t"]) == (600_000, 150_000, 100)
    assert alpha["note"].startswith("Please note") and alpha["state"] is None
    new = gen[(gen["year"] == "2024-25") & (gen["reporter"] == "ALPHA LIMITED") & (gen["type"] == "F")]
    assert set(new["state"]) == {"QLD", "NSW"} and set(new["primary_fuel"]) == {"Black Coal", "Gas"}


def test_short_total_row_is_padded(gen):
    beta = gen[(gen["reporter"] == "BETA HOLDINGS PTY LTD") & (gen["type"] == "C")].iloc[0]
    assert beta["scope1_t"] == 5_000 and beta["state"] is None


def test_station_with_no_report(gen):
    z = gen[gen["reporter"] == "ZED POWER PTY LTD"]
    assert list(z["type"]) == ["F", "C"] and set(z["status"]) == {"no report"}
    assert z["scope1_t"].isna().all()
    assert z.iloc[0]["note"].startswith("The Clean Energy Regulator did not receive")


def test_xlsx(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Greenhouse and energy information by designated generation facility 2019-20"])
    ws.append(["Data as at 25/02/2021"])
    ws.append(["Reporting entity", "Facility name", "Type", "State", "Electricity production (GJ)",
               "Electricity production (MWh)", "Total scope 1 emissions \n(t CO2-e)",
               "Total scope 2 emissions \n(t CO2-e)", "Total emissions \n(t CO2-e)",
               "Emission intensity \n(t CO2-e/ MWh)", "Grid connected", "Grid", "Primary fuel", "Important notes"])
    ws.append(["X ENERGY LIMITED", "X Power Station", "F", "VIC", 1000, 278, 900, 5, 905, 0.9, "On", "NEM",
               "Brown Coal", "-"])
    ws.append(["X ENERGY LIMITED", "Corporate Total", "C", "-", 1000, 278, 900, 5, 905, "-", "-", "-", "-", "-"])
    ws.append([None] * 14)
    ws.append(["Grand Total", "-", "-", "-", 1000, 278, 900, 5, 905, "-", "-", "-", "-", "-"])
    path = tmp_path / "gen_2019-20.xlsx"
    wb.save(path)
    rows = G.parse_file(path, "2019-20", "xlsx")
    assert [(r["type"], r["scope1_t"], r["scope2_t"], r["state"]) for r in rows] == [
        ("F", 900.0, 5.0, "VIC"), ("C", 900.0, 5.0, None)]
    assert rows[0]["encoding"] == "xlsx"


@pytest.mark.parametrize("line, message", [
    ('ALPHA LTD,Test,Q,"1",1,1,1,N/A', "unknown type"),                  # a type the loader does not know
    ('ALPHA LTD,Test,F,"1",1,1', "row has 6 fields"),                    # a station row cut short
    (',Test,F,"1",1,1,1,N/A', "no reporter"),
    ('ALPHA LTD,Test,F,"1",abc,1,1,N/A', "not a number"),
])
def test_bad_rows_raise(tmp_path, line, message):
    path = tmp_path / "gen.csv"
    path.write_text(GEN_OLD_HEADER + line + "\n")
    with pytest.raises(LayoutError, match=message):
        G.parse_file(path, "2023-24")


def test_unknown_header_raises(tmp_path):
    path = tmp_path / "gen.csv"
    path.write_text("Reporting entity,Facility name,Type,Mystery,Electricity production (GJ),Scope 1,Scope 2\n")
    with pytest.raises(LayoutError, match="unrecognised column header 'Mystery'"):
        G.parse_file(path, "2023-24")
