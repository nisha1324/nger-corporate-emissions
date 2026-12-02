"""The Safeguard table parser (nger.safeguard) on the hand-made fixture (tests/conftest.py), bad layouts, and
the table's own identities in the safeguard_facilities view."""
from __future__ import annotations

import math

import duckdb
import pandas as pd
import pytest

from nger import safeguard as SG
from nger.load import LayoutError

from .conftest import SG_FILES, SG_HEADER


@pytest.fixture(scope="module")
def sg(fixture_dirs) -> pd.DataFrame:
    return SG.load_all(fixture_dirs["sg"], SG_FILES)



def test_rows_encodings_and_names(sg):
    assert sg.groupby("year").size().to_dict() == {"2023-24": 6, "2024-25": 5}
    assert sg.groupby("year")["encoding"].first().to_dict() == {"2023-24": "cp1252", "2024-25": "utf-8"}
    assert "Delta Smelter – Small" in set(sg["facility"])
    assert sg.loc[sg["facility"] == "Beta Mine", "facility_key"].unique().tolist() == ["BETA MINE"]
    assert sg.loc[sg["emitter"] == "DELTA METALS LIMITED", "emitter_key"].iloc[0] == "DELTA METALS LTD"


def test_anzsic_split_and_sectors(sg):
    alpha = sg[sg["facility"] == "Alpha Mine"].iloc[0]
    assert (alpha["anzsic_code"], alpha["anzsic_name"], alpha["sector"]) == ("060", "Coal mining", "Coal mining")
    assert SG.split_anzsic("Cement, lime, plaster and concrete product manufacturing (203)") == (
        "203", "Cement, lime, plaster and concrete product manufacturing")
    assert SG.sector_of("213") == "Metals manufacturing"
    assert SG.sector_of("111") == "Food, paper and other manufacturing"
    assert SG.sector_of("502") == "Transport"
    with pytest.raises(LayoutError):
        SG.sector_of("999")                                    # a new industry needs a deliberate decision
    with pytest.raises(LayoutError):
        SG.split_anzsic("Coal mining")


def test_numbers_missing_and_flags(sg):
    beta_new = sg[sg["emitter"] == "NEW OWNER PTY LTD"].iloc[0]
    assert beta_new["net_position_t"] == -10_000 and beta_new["smcs_issued_t"] == 10_000
    assert math.isnan(beta_new["mymp_net_t"]) and not beta_new["mymp"]        # "-" is missing, never 0
    eps = sg[sg["facility"] == "Epsilon Plant"].iloc[0]
    assert eps["mymp"] and eps["mymp_net_t"] == 500_000 and eps["erc"] == 0.99
    zeta = sg[sg["facility"] == "Zeta Works"].iloc[0]
    assert zeta["no_baseline"] and math.isnan(zeta["baseline_t"]) and math.isnan(zeta["net_position_t"])
    assert sg.loc[sg["eligible_58b"], ["year", "facility"]].values.tolist() == [
        ["2023-24", "Delta Smelter – Small"], ["2024-25", "Epsilon Plant"]]
    note = sg[(sg["year"] == "2024-25") & (sg["facility"] == "Alpha Mine")]["note"].iloc[0]
    assert note.endswith("see the letter. Second paragraph.")                 # a note over two lines, one line
    assert sg.loc[sg["facility"] == "Gamma Gas Plant", "note"].isna().all()


def _write(tmp_path, body: str, header: str = SG_HEADER) -> object:
    p = tmp_path / "sg.csv"
    p.write_text(header + body)
    return p


def test_bad_layouts_raise(tmp_path):
    good = ('X,Y PTY LTD,QLD,Coal mining (060),0.9,"100,000","90,000",0,0,0,0,0,"90,000","-10,000",0,0,-,-,'
            '"90,000",0,0,0,-\n')
    assert len(SG.parse_file(_write(tmp_path, good), "2024-25")) == 1
    with pytest.raises(LayoutError, match="unrecognised column"):
        SG.parse_file(_write(tmp_path, good, SG_HEADER.replace("ERC", "Decline factor")), "2024-25")
    with pytest.raises(LayoutError, match="fields"):
        SG.parse_file(_write(tmp_path, good.replace(",-\n", "\n")), "2024-25")
    with pytest.raises(LayoutError, match="no baseline and no note"):
        SG.parse_file(_write(tmp_path, good.replace('"100,000"', "N/A", 1)), "2024-25")
    with pytest.raises(LayoutError, match="first line"):
        SG.parse_file(_write(tmp_path, good, "Baselines and emissions 2024-25\n" + SG_HEADER), "2024-25")


def test_table_identities_hold_on_every_row(fixture_dirs):
    con = duckdb.connect(str(fixture_dirs["db"]), read_only=True)
    try:
        f = con.execute("SELECT * FROM safeguard_facilities").df()
    finally:
        con.close()
    assert (f["before_units_t"] - f["accus_t"] - f["smcs_surrendered_t"] - f["net_t"]).abs().max() == 0
    b = f[f["baseline_t"].notna()]
    assert (b["net_t"] - b["baseline_t"] - b["net_position_t"]).abs().max() == 0
