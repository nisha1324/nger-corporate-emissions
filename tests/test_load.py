"""The parser: layouts, encodings, odd rows, numbers, names and identifiers."""
from __future__ import annotations

import pytest

from nger import load

from .conftest import FILES


@pytest.fixture(scope="module")
def rows(fixture_dirs):
    return load.load_all(fixture_dirs["raw"], FILES)


def test_every_data_row_is_kept_and_nothing_else(rows):
    assert rows.groupby(["table", "year"]).size().to_dict() == {
        ("corp", "2023-24"): 3, ("corp", "2024-25"): 4, ("rtc", "2024-25"): 1}
    assert list(rows["row_no"][rows["year"] == "2024-25"][rows["table"] == "corp"]) == [1, 2, 3, 4]


def test_encodings_detected(rows):
    enc = rows.groupby(["table", "year"])["encoding"].first().to_dict()
    assert enc == {("corp", "2023-24"): "utf-8-bom", ("corp", "2024-25"): "cp1252", ("rtc", "2024-25"): "utf-8"}
    assert "DELTA CAFÉ PTY LTD" in set(rows["name"])


def test_numbers_and_blanks(rows):
    a = rows.set_index(["year", "name"])
    assert a.loc[("2023-24", "ALPHA LTD"), "scope1_t"] == 1_000_000
    assert a.loc[("2024-25", "DELTA CAFÉ PTY LTD"), "scope2_t"] == 0          # a real zero stays zero
    assert pd_isna(a.loc[("2023-24", "GAMMA LIMITED"), "scope2_t"])           # a blank stays missing


def pd_isna(v) -> bool:
    import pandas as pd
    return bool(pd.isna(v))


def test_row_with_no_figures(rows):
    e = rows[rows["name"] == "EPSILON LTD"].iloc[0]
    assert e["status"] == "no report"
    assert e["note"].startswith("The Clean Energy Regulator did not receive")
    assert all(pd_isna(e[c]) for c in ("scope1_t", "scope2_t", "energy_gj"))


def test_footnotes_set_aside(fixture_dirs):
    notes = load.load_footnotes(fixture_dirs["raw"], FILES)
    assert list(notes["footnote"]) == ["Please note that this is a table footnote."]


def test_footnote_marker_removed(rows):
    g = rows[rows["name"] == "GAMMA LIMITED"].iloc[0]
    assert g["footnote_marker"] and g["name_raw"] == "GAMMA LIMITED2"
    assert rows["footnote_marker"].sum() == 1


@pytest.mark.parametrize("raw,clean,marked", [
    ("Boral Limited2", "Boral Limited", True),
    ("Bradken Limited\xa0\xa0\xa0", "Bradken Limited", False),
    ("YFG Shopping Centres  Pty Ltd ", "YFG Shopping Centres Pty Ltd", False),
    ("A.C.N. 085 239 998 PTY LTD", "A.C.N. 085 239 998 PTY LTD", False),   # digits after a space are kept
    ("Network 10", "Network 10", False),
])
def test_clean_name(raw, clean, marked):
    assert load.clean_name(raw) == (clean, marked)


@pytest.mark.parametrize("a,b", [
    ("ALPHA LTD", "Alpha Limited"),
    ("R.G. WITHERS NOMINEES PTY. LTD.", "R G Withers Nominees Pty Ltd"),
    ("The Trustee for Costa’s Unit Trust", "THE TRUSTEE FOR COSTA'S UNIT TRUST"),
    ("Smith & Sons Proprietary Limited", "SMITH AND SONS PTY LTD"),
])
def test_name_key_matches_variants(a, b):
    assert load.name_key(a) == load.name_key(b)


@pytest.mark.parametrize("text,expected", [
    ("74 115 061 375", ("ABN", "74115061375")),
    ("74115061375", ("ABN", "74115061375")),
    ("005 620 860", ("ACN", "005620860")),
    ("5620860", ("ACN", "005620860")),                      # leading zeros lost in the file
    ("6TH FLOOR 60 GRACECHURCH STREET, LONDON", ("none", None)),
    ("Not reported", ("none", None)),
    ("-", ("none", None)),
    ("", ("none", None)),
    (None, ("none", None)),
    ("123456", ("none", None)),
])
def test_classify_id(text, expected):
    assert load.classify_id(text) == expected


def test_check_digits():
    assert load.abn_is_valid("74115061375")
    assert load.abn_is_valid("63942912684")
    assert not load.abn_is_valid("63842912684")          # the 2013-14 typo in the real data
    assert load.acn_is_valid("005620860")
    assert not load.acn_is_valid("005620861")


def test_identifiers_in_fixture(rows):
    ids = rows.set_index(["year", "name"])[["id_type", "id_valid"]]
    assert tuple(ids.loc[("2024-25", "ALPHA LIMITED")]) == ("ABN", True)
    assert tuple(ids.loc[("2024-25", "BETA HOLDINGS PTY LTD")]) == ("ACN", True)
    assert tuple(ids.loc[("2024-25", "DELTA CAFÉ PTY LTD")]) == ("ABN", False)
    assert ids.loc[("2023-24", "GAMMA LIMITED"), "id_type"] == "none"
    assert rows.loc[rows["table"] == "rtc", "id_type"].isna().all()   # no identifier column at all


def test_energy_measure_from_header(rows):
    m = rows.groupby(["table", "year"])["energy_measure"].first().to_dict()
    assert m[("corp", "2024-25")] == "net energy consumed"
    assert m[("rtc", "2024-25")] == "energy consumed"
    assert load.energy_measure("Total energy consumption 3(GJ)") == "total energy consumption"


def test_unknown_header_raises():
    with pytest.raises(load.LayoutError):
        load.map_columns(["Name", "Scope 1", "Scope 2", "Energy", "Something new"])
    with pytest.raises(load.LayoutError):
        load.map_columns(["Name", "Scope 1", "Energy"])


def test_unknown_one_field_row_raises(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(load_header() + "SOME CORP LTD a sentence nobody expected\n")
    with pytest.raises(load.LayoutError, match="one-field row"):
        load.parse_file(p, "corp", "2024-25")


def test_short_row_raises(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(load_header() + 'SOME CORP LTD,74 115 061 375,"1"\n')
    with pytest.raises(load.LayoutError, match="fields"):
        load.parse_file(p, "corp", "2024-25")


def test_text_in_a_number_column_raises():
    with pytest.raises(load.LayoutError):
        load.parse_number("n/a")
    assert load.parse_number(' 1,234 ') == 1234
    assert load.parse_number("") is None


def load_header() -> str:
    from .conftest import HEADER
    return HEADER
