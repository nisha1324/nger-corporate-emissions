"""Part 3, linking Safeguard responsible emitters to controlling corporations: the rules and checks on small tables,
then the corporation queries on the hand-made fixture (tests/conftest.py) against results worked out by hand."""
from __future__ import annotations

import pandas as pd
import pytest

from nger import owners as O, sectors as S
from nger.load import name_key

LINK_COLS = O.LINK_COLUMNS


def _sg(rows: list[tuple]) -> pd.DataFrame:
    """rows: (year, emitter, covered_t)."""
    df = pd.DataFrame(rows, columns=["year", "emitter", "covered_t"])
    df["emitter_key"] = df["emitter"].map(name_key)
    return df


def _corp(rows: list[tuple]) -> pd.DataFrame:
    """rows: (year, name, entity_id, scope1_t)."""
    df = pd.DataFrame(rows, columns=["year", "name", "entity_id", "scope1_t"])
    df["name_key"] = df["name"].map(name_key)
    return df


def _links(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=LINK_COLS)


SG = _sg([("2023-24", "Big Group Limited", 500_000), ("2023-24", "Mine Co Pty. Ltd.", 300_000),
          ("2023-24", "Mine Co Pty. Ltd.", 100_000), ("2023-24", "Orphan Pty Ltd", 150_000),
          ("2024-25", "Mine Co Pty Ltd", 380_000)])
CORP = _corp([("2023-24", "BIG GROUP LTD", "A1", 1_000_000), ("2023-24", "SMALL PARENT PTY LTD", "B1", 200_000),
              ("2024-25", "BIG GROUP LIMITED", "A1", 900_000), ("2024-25", "NEW PARENT PTY LTD", "C1", 400_000)])
LINKS = _links([("2023-24", "Mine Co Pty Ltd", "BIG GROUP LTD", "published ownership", "Owned by Big.", "x"),
                ("2024-25", "MINE CO PTY LTD", "NEW PARENT PTY LTD", "published ownership", "Sold.", "y")])


def _row(o: pd.DataFrame, year: str, emitter: str) -> pd.Series:
    return o[(o["year"] == year) & (o["emitter_key"] == name_key(emitter))].iloc[0]


def test_same_name_hand_link_per_year_and_unlinked():
    o = O.assign_owners(SG, CORP, LINKS)
    assert len(o) == 4                                                      # one row per emitter per year
    big = _row(o, "2023-24", "Big Group Limited")
    assert big["link_rule"] == O.RULE_SAME and big["entity_id"] == "A1" and pd.isna(big["evidence"])
    mine = _row(o, "2023-24", "Mine Co Pty Ltd")
    assert mine["link_rule"] == O.RULE_HAND and mine["corporation"] == "BIG GROUP LTD"
    assert mine["evidence"] == "published ownership"
    assert _row(o, "2024-25", "Mine Co Pty Ltd")["entity_id"] == "C1"     # ownership changed between years
    orphan = _row(o, "2023-24", "Orphan Pty Ltd")
    assert pd.isna(orphan["link_rule"]) and pd.isna(orphan["entity_id"])


@pytest.mark.parametrize("bad, message", [
    (("2023-24", "Nobody Pty Ltd", "BIG GROUP LTD", "group name", "r", ""), "not in the 2023-24 Safeguard"),
    (("2023-24", "Orphan Pty Ltd", "NEW PARENT PTY LTD", "group name", "r", ""), "not in the 2023-24 corporate"),
    (("2023-24", "Big Group Limited", "SMALL PARENT PTY LTD", "group name", "r", ""), "is not needed"),
    (("2023-24", "MINE CO PTY LTD", "SMALL PARENT PTY LTD", "group name", "r", ""), "linked twice"),
])
def test_bad_links_raise(bad, message):
    with pytest.raises(O.LinkError, match=message):
        O.assign_owners(SG, CORP, _links(list(LINKS.itertuples(index=False)) + [bad]))


def test_hand_link_beyond_scope1_raises_but_tolerance_and_same_name_do_not():
    # Orphan's 150,000 t on Small Parent's 200,000 t: fine. Mine Co's 400,000 t would not be.
    ok = _links([("2023-24", "Orphan Pty Ltd", "SMALL PARENT PTY LTD", "group name", "r", "")])
    assert _row(O.assign_owners(SG, CORP, ok), "2023-24", "Orphan Pty Ltd")["entity_id"] == "B1"
    over = _links([("2023-24", "Mine Co Pty Ltd", "SMALL PARENT PTY LTD", "group name", "r", "")])
    with pytest.raises(O.LinkError, match="more covered emissions"):
        O.assign_owners(SG, CORP, over)
    edge = _corp([("2023-24", "SMALL PARENT PTY LTD", "B1", 396_100)])     # 400,000 <= 396,100 * 1.01
    assert O.assign_owners(SG, edge, over)["entity_id"].notna().sum() == 1
    edge2 = _corp([("2023-24", "SMALL PARENT PTY LTD", "B1", 396_000)])    # 400,000 > 396,000 * 1.01
    with pytest.raises(O.LinkError):
        O.assign_owners(SG, edge2, over)
    # a same-name match over its scope 1 (a facility that changed hands) is kept, for the report to flag
    same = _corp([("2023-24", "BIG GROUP LTD", "A1", 100_000)])
    assert _row(O.assign_owners(SG, same, LINKS.iloc[0:0]), "2023-24", "Big Group Limited")["entity_id"] == "A1"


def test_load_links_checks(tmp_path):
    p = tmp_path / "l.csv"
    p.write_text("year,emitter,corporation,evidence,reason,source\n2023-24,A,B,a hunch,r,\n")
    with pytest.raises(O.LinkError, match="unknown evidence"):
        O.load_links(p)
    p.write_text("year,emitter,corporation,evidence,reason,source\n2023-24,A,B,published ownership,r,\n")
    with pytest.raises(O.LinkError, match="no source"):
        O.load_links(p)
    p.write_text("year,emitter,corporation,evidence,reason,source\n2023-24,A,B,group name,,\n")
    with pytest.raises(O.LinkError, match="no reason"):
        O.load_links(p)
    p.write_text("year,emitter,corp,evidence,reason,source\n")
    with pytest.raises(O.LinkError, match="columns"):
        O.load_links(p)


# ---------------------------------------------------------------- the fixture database

@pytest.fixture(scope="module")
def fx(fixture_dirs):
    con = S.connect(fixture_dirs["db"])
    try:
        out = S.run_all(con)
        h = S.owner_headline(out, S.corporate_scope1_mt(con, "2024-25"))
    finally:
        con.close()
    return out, h


def test_fixture_match(fx):
    out, h = fx
    m = out["safeguard_owner_match"].set_index(["year", "how"])
    # 2023-24 in scheme: Alpha 260,000 (group name); Beta's two rows 120,000 + 90,000 (published); Gamma 900,000 and
    # Epsilon 350,000 not linked; Delta Smelter is 58B. Total 1,720,000.
    assert m.loc[("2023-24", "hand-checked: group name")].tolist() == [1, 1, 0.26, 15.1]
    assert m.loc[("2023-24", "hand-checked: published ownership")].tolist() == [2, 2, 0.21, 12.2]
    assert m.loc[("2023-24", "not linked")].tolist() == [2, 2, 1.25, 72.7]
    # 2024-25: Alpha 270,000 linked; Gamma 880,000, Zeta 110,000, Eta 480,000 not; Epsilon is 58B. Total 1,740,000.
    assert m.loc[("2024-25", "hand-checked: group name")].tolist() == [1, 1, 0.27, 15.5]
    assert m.loc[("2024-25", "not linked")].tolist() == [3, 3, 1.47, 84.5]
    assert "same name" not in m.index.get_level_values("how")
    assert h["owner_linked_pct"] == pytest.approx({"2023-24": 100 * 0.47 / 1.72, "2024-25": 100 * 0.27 / 1.74})


def test_fixture_corporations(fx):
    out, h = fx
    c = out["safeguard_corporations"].set_index(["year", "corporation"])
    alpha = c.loc[("2023-24", "ALPHA LTD")]
    # Alpha Mine (260,000; 70,000 short) + Beta Mine's NEW OWNER row (90,000; 10,000 headroom), on 1,000,000 t
    assert alpha["facilities"] == 2 and alpha["covered_mt"] == 0.35 and alpha["share_of_scope1_pct"] == 35.0
    assert (alpha["shortfall_mt"], alpha["headroom_mt"], alpha["net_gap_mt"]) == (0.07, 0.01, 0.06)
    assert alpha["above"] == 1 and not alpha["covered_above_scope1"]
    beta = c.loc[("2023-24", "BETA PTY LTD")]                               # the OLD OWNER row: 120,000, 20,000 short
    assert (beta["facilities"], beta["covered_mt"], beta["shortfall_mt"]) == (1, 0.12, 0.02)
    assert beta["share_of_scope1_pct"] == 60.0
    # share of the whole scheme: 70,000 of 140,000 (Alpha 70,000, Beta OLD OWNER 20,000, Epsilon 50,000 not linked)
    assert c.loc[("2023-24", "ALPHA LTD"), "shortfall_share_pct"] == pytest.approx(50.0)
    a25 = c.loc[("2024-25", "ALPHA LIMITED")]
    assert (a25["covered_mt"], a25["share_of_scope1_pct"], a25["shortfall_mt"]) == (0.27, 30.0, 0.09)
    assert len(c.loc["2024-25"]) == 1 and h["owner_corps_latest"] == 1


def test_fixture_exposure_and_unlinked(fx):
    out, h = fx
    ex = out["safeguard_corp_exposure"]
    # 2024-25 corporations with scope 1 (EPSILON LTD has no figures): Alpha 900,000, Beta 100,000, Delta 60,000
    assert ex["corporation"].tolist() == ["ALPHA LIMITED", "BETA HOLDINGS PTY LTD", "DELTA CAFÉ PTY LTD"]
    assert ex["share_in_safeguard_pct"].tolist() == [30.0, 0.0, 0.0]
    assert ex["entity_id"].iloc[0] == "74115061375"                         # same entity as ALPHA LTD
    assert (h["exposure_low"], h["exposure_high"]) == (2, 0)
    assert h["exposure_share_pct"] == pytest.approx(100 * 0.27 / 1.06)
    un = out["safeguard_unlinked"]
    assert un[un["year"] == "2024-25"]["emitter"].tolist() == ["GAMMA ENERGY LTD", "ETA AIR LTD", "ZETA FOODS PTY LTD"]
    assert h["unlinked_latest"] == 3 and h["unlinked_latest_mt"] == pytest.approx(1.47)
