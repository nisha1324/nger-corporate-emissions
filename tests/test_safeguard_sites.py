"""Part 3, following Safeguard facilities across years: the linking rules on small tables."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import safeguard as SG
from nger.load import LayoutError

LINK_COLS = ["year_from", "facility_from", "year_to", "facility_to", "decision", "reason", "source"]


def _sg(rows: list[tuple]) -> pd.DataFrame:
    """rows: (year, facility, eligible_58b)."""
    df = pd.DataFrame(rows, columns=["year", "facility", "eligible_58b"])
    df["facility_key"] = df["facility"].map(SG.facility_key)
    return df


def _links(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=LINK_COLS)


NO_LINKS = _links([])


def _site(sites: pd.DataFrame, year: str, facility: str) -> pd.Series:
    return sites[(sites["year"] == year) & (sites["facility"] == facility)].iloc[0]


def test_same_name_punctuation_and_new():
    sg = _sg([("2023-24", "Sino Iron Project – Cape Preston", False), ("2023-24", "Old Mine", False),
              ("2023-24", "Old Mine", False),                                   # two emitters, one facility
              ("2024-25", "SINO IRON PROJECT - CAPE PRESTON", False), ("2024-25", "Old  Mine", False),
              ("2024-25", "New Mine", False)])
    s = SG.assign_sites(sg, NO_LINKS)
    assert len(s) == 5                                                        # one row per facility-year
    sino = _site(s, "2024-25", "SINO IRON PROJECT - CAPE PRESTON")
    assert sino["link_rule"] == SG.RULE_PUNCT and sino["site_name"] == "Sino Iron Project – Cape Preston"
    assert _site(s, "2024-25", "Old  Mine")["link_rule"] == SG.RULE_SAME     # whitespace is already in the key
    new = _site(s, "2024-25", "New Mine")
    assert pd.isna(new["link_rule"]) and new["site_id"] != _site(s, "2023-24", "Old Mine")["site_id"]
    assert s["site_id"].nunique() == 3
    assert pd.isna(_site(s, "2023-24", "Old Mine")["link_rule"])             # first year: nothing to link to


def test_hand_links_and_a_split():
    sg = _sg([("2023-24", "Big Works", False), ("2023-24", "Koodaideri-ish", False),
              ("2024-25", "Big Works - Kiln", False), ("2024-25", "Big Works - Lime", False),
              ("2024-25", "Gudai Mine", False), ("2024-25", "Unrelated", False)])
    links = _links([("2023-24", "Big Works", "2024-25", "Big Works - Kiln", "linked", "split", "x"),
                    ("2023-24", "Big Works", "2024-25", "Big Works - Lime", "linked", "split", "x"),
                    ("2023-24", "Koodaideri-ish", "2024-25", "Gudai Mine", "linked", "rename", "x"),
                    ("2023-24", "Big Works", "2024-25", "Unrelated", "not linked", "no", "x")])
    s = SG.assign_sites(sg, links)
    works = s[s["site_name"] == "Big Works"]
    assert sorted(works["facility"]) == ["Big Works", "Big Works - Kiln", "Big Works - Lime"]
    assert works["site_id"].nunique() == 1
    assert _site(s, "2024-25", "Gudai Mine")["site_name"] == "Koodaideri-ish"
    assert _site(s, "2024-25", "Gudai Mine")["link_rule"] == SG.RULE_HAND
    assert pd.isna(_site(s, "2024-25", "Unrelated")["link_rule"])            # "not linked" rows are ignored
    assert s["site_id"].nunique() == 3


@pytest.mark.parametrize("rows, links, message", [
    ([("2023-24", "A", False), ("2024-25", "B", False)],
     [("2023-24", "A", "2024-25", "C", "linked", "", "")], "not in the 2024-25"),
    ([("2023-24", "A-1", False), ("2024-25", "A 1", False)],
     [("2023-24", "A-1", "2024-25", "A 1", "linked", "", "")], "not needed"),
    ([("2023-24", "A", False), ("2023-24", "B", False), ("2024-25", "C", False)],
     [("2023-24", "A", "2024-25", "C", "linked", "", ""), ("2023-24", "B", "2024-25", "C", "linked", "", "")],
     "linked twice"),
    ([("2023-24", "A", False), ("2024-25", "A", False), ("2024-25", "A2", True)],
     [("2023-24", "A", "2024-25", "A2", "linked", "", "")], "mixing 58B"),
    ([("2023-24", "A-B", False), ("2023-24", "A B", False)], [], "differ only in punctuation"),
    ([("2022-23", "A", False), ("2023-24", "X", False), ("2024-25", "B", False)],
     [("2022-23", "A", "2024-25", "B", "linked", "", "")], "consecutive"),
])
def test_bad_links_raise(rows, links, message):
    with pytest.raises(LayoutError, match=message):
        SG.assign_sites(_sg(rows), _links(links))


def test_hand_link_that_also_matches_by_name_raises():
    sg = _sg([("2023-24", "A", False), ("2023-24", "B", False), ("2024-25", "B", False)])
    with pytest.raises(LayoutError, match="also matches by name"):
        SG.assign_sites(sg, _links([("2023-24", "A", "2024-25", "B", "linked", "", "")]))


def test_load_links_checks_columns_and_decisions(tmp_path):
    p = tmp_path / "links.csv"
    p.write_text(",".join(LINK_COLS) + "\n2023-24,A,2024-25,B,maybe,r,s\n")
    with pytest.raises(LayoutError, match="unknown decision"):
        SG.load_links(p)
    p.write_text("year_from,facility_from\n2023-24,A\n")
    with pytest.raises(LayoutError, match="columns"):
        SG.load_links(p)
