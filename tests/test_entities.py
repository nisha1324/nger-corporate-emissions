"""Part 2: linking corporations across years (nger/entities.py), on small hand-made tables."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import entities as E


def rows(*specs) -> pd.DataFrame:
    """(year, name, id) tuples -> a minimal corporation table for resolve()."""
    out = []
    for i, (year, name, num) in enumerate(specs):
        id_type = None if num is None else ("ABN" if len(num) == 11 else "ACN")
        valid = None if num is None else not num.endswith("X")
        out.append({"table": "corp", "year": year, "row_no": i + 1, "name": name, "name_key": name.upper(),
                    "id_type": id_type, "id_number": None if num is None else num.rstrip("X"), "id_valid": valid})
    df = pd.DataFrame(out)
    df["id_valid"] = df["id_valid"].astype("boolean")
    return df


def entity_of(ent: pd.DataFrame, year: str, row_no: int) -> str:
    return ent.loc[(ent["year"] == year) & (ent["row_no"] == row_no), "entity_id"].iloc[0]


# ---------------------------------------------------------------- linking rules

def test_rename_followed_by_identifier():
    ent, sus = E.resolve(rows(("2020-21", "CALTEX", "40004201307"), ("2021-22", "AMPOL", "40004201307")))
    assert ent["entity_id"].nunique() == 1 and set(ent["entity_name"]) == {"AMPOL"} and sus.empty


def test_change_of_identifier_followed_by_name():
    ent, _ = E.resolve(rows(("2016-17", "FIGELA", "64303782037"), ("2017-18", "FIGELA", "003179986")))
    assert ent["entity_id"].nunique() == 1
    assert ent["entity_id"].iloc[0] == "003179986"                  # the most recent identifier labels it


def test_acn_inside_abn_links():
    ent, _ = E.resolve(rows(("2013-14", "METALS X", "110150055"), ("2014-15", "METALS X HOLDINGS", "25110150055")))
    assert ent["entity_id"].nunique() == 1


def test_failed_check_digit_not_used_but_name_links():
    ent, sus = E.resolve(rows(("2013-14", "UQ", "63842912684X"), ("2014-15", "UQ", "63942912684"),
                              ("2015-16", "OTHER", "63842912684")))
    assert entity_of(ent, "2013-14", 1) == entity_of(ent, "2014-15", 2) != entity_of(ent, "2015-16", 3)
    assert list(sus["reason"]) == ["fails its check digit"] and sus["usual_id_for_name"].iloc[0] == "63942912684"


def test_borrowed_number_not_followed():
    # NSW ENO shows FIGELA's ACN once (2020-21) and its own number in other years.
    ent, sus = E.resolve(rows(("2019-20", "NSW ENO", "609169959"), ("2020-21", "NSW ENO", "003179986"),
                              ("2021-22", "NSW ENO", "609169959"), ("2017-18", "FIGELA", "003179986"),
                              ("2023-24", "FIGELA", "003179986")))
    assert entity_of(ent, "2020-21", 2) == entity_of(ent, "2019-20", 1) != entity_of(ent, "2017-18", 4)
    assert list(sus["name"]) == ["NSW ENO"] and sus["reason"].iloc[0].startswith("number used by another")
    assert sus["other_names"].iloc[0] == "FIGELA (2017-18); FIGELA (2023-24)"


def test_number_used_in_several_years_is_not_borrowed():
    # The group's trust appears once under the ABN that the company itself uses in two years: same group.
    ent, sus = E.resolve(rows(("2013-14", "FMR", "24757019296"), ("2014-15", "FMR TRUST", "24757019296"),
                              ("2015-16", "FMR", "24757019296"), ("2017-18", "FMR", "009411349"),
                              ("2018-19", "FMR", "009411349"), ("2019-20", "FMR", "009411349")))
    assert ent["entity_id"].nunique() == 1 and sus.empty


def test_two_rows_in_one_year_raise():
    with pytest.raises(E.LinkError):
        E.resolve(rows(("2020-21", "A", "40004201307"), ("2020-21", "B", "40004201307")))


def test_name_history_and_link_summary():
    f = rows(("2020-21", "CALTEX", "40004201307"), ("2021-22", "AMPOL", "40004201307"),
             ("2022-23", "AMPOL", "40004201307"), ("2021-22", "SOLO", None))
    ent, _ = E.resolve(f)
    h = E.entity_name_history(f, ent, "2013-14")
    assert h["history"].tolist() == ["CALTEX (2020-21); AMPOL (2021-22 to 2022-23)"]
    s = E.link_summary(f, ent, "2013-14")
    assert s == {"rows": 4, "entities": 2, "entities_several_years": 1, "entities_several_names": 1,
                 "entities_several_ids": 0, "rows_without_usable_id": 1}
