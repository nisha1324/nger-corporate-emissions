"""Part 3, responsible emitters linked to controlling corporations, on the real tables: every hand link is used and
holds, known links per year, the deliberate non-links, and the corporation figures add up to the facilities."""
from __future__ import annotations

import duckdb
import pandas as pd
import pytest

from nger import build, owners as O, sectors as S, source
from nger.load import name_key


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    return build.build(tmp_path_factory.mktemp("real_owners") / "nger.duckdb")


@pytest.fixture(scope="module")
def tables(db):
    con = duckdb.connect(str(db), read_only=True)
    try:
        own = con.execute("SELECT * FROM safeguard_owners").df()
        cy = con.execute("SELECT * FROM safeguard_corp_years").df()
        fac = con.execute("SELECT * FROM safeguard_facilities").df()
        corp = con.execute("""SELECT year, name, scope1_t FROM filings WHERE "table" = 'corp'""").df()
    finally:
        con.close()
    con = S.connect(db)
    try:
        out = S.run_all(con)
    finally:
        con.close()
    return own, cy, fac, corp, out


def _corp_of(own: pd.DataFrame, year: str, emitter: str) -> str | None:
    r = own[(own["year"] == year) & (own["emitter_key"] == name_key(emitter))]
    assert len(r) == 1, emitter
    return r.iloc[0]["corporation"]


def test_every_hand_link_is_used_once(tables):
    own = tables[0]
    links = O.load_links(source.SG_EMITTER_LINKS_CSV)
    hand = own[own["link_rule"] == O.RULE_HAND]
    assert len(hand) == len(links) == 167
    assert not links.duplicated(["year", "emitter"]).any()
    got = set(zip(hand["year"], hand["emitter_key"], hand["corporation"]))
    assert got == {(y, name_key(e), c) for y, e, c in zip(links["year"], links["emitter"], links["corporation"])}
    # every emitter, including two in 2024-25 with only 58B facilities (the match table counts the scheme only)
    assert (own["link_rule"] == O.RULE_SAME).groupby(own["year"]).sum().to_dict() == {"2023-24": 38, "2024-25": 39}
    m = tables[4]["safeguard_owner_match"]
    assert m[m["how"] == "same name"]["emitters"].tolist() == [38, 37]


@pytest.mark.parametrize("year, emitter, corporation", [
    ("2023-24", "ENDEAVOUR COAL PTY LIMITED", "SOUTH32 LIMITED"),         # sold to GM3 on 29 August 2024
    ("2024-25", "ENDEAVOUR COAL PTY LIMITED", "GOLDEN M NSW PTY LTD"),
    ("2024-25", "Queensland Alumina Limited", "RTA HOLDCO AUSTRALIA 5 PTY LTD"),
    ("2024-25", "Hamersley Iron Pty. Limited", "RIO TINTO LIMITED"),
    ("2024-25", "Esso Australia Resources Pty Ltd", "EXXONMOBIL AUSTRALIA PTY LTD"),
    ("2023-24", "ONESTEEL MANUFACTURING PTY LIMITED", "LIBERTY PRIMARY METALS AUSTRALIA PTY LTD"),
    ("2024-25", "ONESTEEL MANUFACTURING PTY LIMITED", "ONESTEEL MANUFACTURING PTY LIMITED"),   # same name
    ("2024-25", "BM Alliance Coal Operations Pty Limited", "BM ALLIANCE COAL OPERATIONS PTY LIMITED"),
])
def test_known_links(tables, year, emitter, corporation):
    assert _corp_of(tables[0], year, emitter) == corporation


@pytest.mark.parametrize("emitter", ["HV OPERATIONS PTY LTD", "Delta Power & Energy Pty Ltd"])
def test_deliberate_non_links(tables, emitter):
    own = tables[0]
    assert _corp_of(own, "2024-25", emitter) is None


def test_delta_colliery_cannot_be_in_sevens_scope1(tables, db):
    """The reason Delta is not linked: Sev.en's scope 1 leaves no room for the colliery beside Vales Point."""
    _, _, fac, corp, _ = tables
    con = duckdb.connect(str(db), read_only=True)
    try:
        st = dict(con.execute("""SELECT year, sum(scope1_t) FROM generation WHERE reporter_key LIKE 'SEV EN%'
                                 AND facility = 'Vales Point Power Station' GROUP BY year""").fetchall())
    finally:
        con.close()
    for y in ("2023-24", "2024-25"):
        s1 = corp[(corp["year"] == y) & (corp["name"] == "SEV.EN GLOBAL INVESTMENTS PTY LTD")]["scope1_t"].iloc[0]
        col = fac[(fac["year"] == y) & fac["emitter"].str.startswith("Delta")]["covered_t"].sum()
        assert 0 <= s1 - st[y] < 20_000 < col


def test_no_hand_link_beyond_scope1_and_flags(tables):
    _, cy, _, _, out = tables
    cp = out["safeguard_corporations"]
    over = cp[cp["covered_above_scope1"]]
    assert sorted(map(tuple, over[["year", "corporation"]].values)) == [
        ("2023-24", "QGC MIDSTREAM INVESTMENTS PTY LTD"), ("2024-25", "ONESTEEL MANUFACTURING PTY LIMITED")]
    hand = cy[cy["link_rules"].str.contains(O.RULE_HAND)]
    assert (hand["covered_t"] <= hand["scope1_t"] * (1 + O.SCOPE1_TOLERANCE)).all()


def test_corporations_add_up_to_linked_facilities(tables):
    own, cy, fac, _, out = tables
    f = fac[fac["in_scheme"]].merge(own, on=["year", "emitter_key"])
    linked = f[f["entity_id"].notna()]
    for y in ("2023-24", "2024-25"):
        a = cy[cy["year"] == y]
        b = linked[linked["year"] == y]
        assert a["covered_t"].sum() == b["covered_t"].sum()
        assert a["shortfall_t"].sum() == b["shortfall_t"].sum()
        tot = fac[fac["in_scheme"] & (fac["year"] == y)]["covered_t"].sum()
        m = out["safeguard_owner_match"]
        assert m[m["year"] == y]["covered_mt"].sum() == pytest.approx(tot / 1e6, abs=0.02)
        assert (100 * b["covered_t"].sum() / tot) == pytest.approx(92, abs=0.5)


def test_corporation_shares_are_of_the_whole_scheme(tables):
    """covered_share_pct and shortfall_share_pct are shares of every facility in the scheme, linked or not, the
    same base as the facility and sector shares: across linked corporations they add up to the linked share, not
    to 100%. (Until 2026-12-03 they were shares of linked facilities only, which overstated the top 10.)"""
    own, cy, fac, _, out = tables
    cp = out["safeguard_corporations"]
    for y in ("2023-24", "2024-25"):
        sch = fac[fac["in_scheme"] & (fac["year"] == y)]
        a = cy[cy["year"] == y]
        c = cp[cp["year"] == y].set_index("entity_id")
        for col, share in (("covered_t", "covered_share_pct"), ("shortfall_t", "shortfall_share_pct")):
            want = (100 * a.set_index("entity_id")[col] / sch[col].sum()).round(1)
            pd.testing.assert_series_equal(c[share].sort_index(), want.sort_index(), check_names=False)
            assert c[share].sum() == pytest.approx(100 * a[col].sum() / sch[col].sum(), abs=0.05 * len(c))
            assert c[share].sum() < 95


def test_exposure_generators(tables):
    ex = tables[4]["safeguard_corp_exposure"]
    low = ex[ex["share_in_safeguard_pct"] < S.LOW_SHARE_PCT]
    assert len(low) == 11 and (low["share_at_power_stations_pct"] >= S.POWER_SHARE_PCT).all()
    assert ex.iloc[0]["corporation"] == "AGL ENERGY LIMITED" and ex.iloc[0]["share_in_safeguard_pct"] == 0
