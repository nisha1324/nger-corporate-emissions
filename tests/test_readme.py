"""Every figure in the README's Part 1 findings, rebuilt from the committed results."""
from __future__ import annotations

import re

import pandas as pd
import pytest

from nger import source

R = source.ROOT / "results"
README = (source.ROOT / "README.md").read_text()


def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(R / f"{name}.csv")


def findings() -> str:
    return README.split("## Part 1 findings")[1].split("## How to run")[0]


def expected_statements() -> list[str]:
    ys = csv("year_summary").set_index("year")
    cov, conc = csv("coverage"), csv("concentration").set_index("year")
    bands, mix = csv("size_bands").set_index("size"), csv("scope_mix").set_index("grp")
    qc, shared = csv("quality_checks"), csv("qc_shared_facility")
    s1, s2 = ys["corp_scope1_mt"], ys["corp_scope2_mt"]
    peak = s1.loc["2013-14":].idxmax()
    latest = conc.index[-1]
    s2grp = [g for g in (3, 4) if g in mix.index]
    callide = shared[shared["facility"] == "Callide C Power Station"]
    daandine = shared[shared["facility"] == "Daandine Power Station"]
    tested = qc[qc["expected"].notna()]
    return [
        f"**{s1.loc[latest]:.1f} Mt**",
        f"down **{100 * (1 - s1.loc[latest] / s1.loc[peak]):.1f}%** from the {peak} peak of {s1.loc[peak]:.1f} Mt",
        f"fell faster, {100 * (1 - s2.loc[latest] / s2.loc[peak]):.1f}% over the same years, to {s2.loc[latest]:.1f} Mt",
        f"{cov['scope1_covered_pct'].min():.1f}% to {cov['scope1_covered_pct'].max():.1f}% of the",
        f"{cov['scope2_covered_pct'].min():.1f}% to {cov['scope2_covered_pct'].max():.1f}% of scope 2",
        f"The 10 largest emitted {conc.loc[latest, 'top10_share_pct']:.1f}% of scope 1 in {latest}",
        f"{conc.loc[latest, 'corporations_for_half']}\n  corporations account for half and "
        f"{conc.loc[latest, 'corporations_for_80pct']} for 80%, out of {conc.loc[latest, 'corporations']}",
        f"The {bands.loc['5 Mt or more', 'corporations']} corporations with 5 Mt or more",
        f"have {bands.loc['5 Mt or more', 'scope1_pct']:.1f}% of scope 1",
        f"For {int(mix.loc[s2grp, 'corporations'].sum())} of the {conc.loc[latest, 'corporations']}",
        f"{mix.loc[s2grp, 'scope1_pct'].sum():.1f}% of scope 1 but {mix.loc[s2grp, 'scope2_pct'].sum():.1f}% of scope 2",
        f"{ys.loc['2011-12', 'corp_energy_pj']:,.0f} PJ to {ys.loc['2012-13', 'corp_energy_pj']:,.0f} PJ",
        f"{(tested['status'] == 'pass').sum()} of {len(tested)} tested",
        f"({ys.loc['2010-11':, 'corporations'].min()} to {ys.loc['2010-11':, 'corporations'].max()} since\n2010-11)",
        f"noted in {len(callide)} of the {len([y for y in ys.index if '2013-14' <= y])} years from 2013-14",
        f"Daandine ({daandine['year'].min()}\n  to {daandine['year'].max()})",
        f"{conc.loc[latest, 'corporations_for_half']} corporations cover half",
    ]


@pytest.mark.parametrize("statement", expected_statements())
def test_statement_in_readme(statement):
    assert statement in findings(), statement


def test_falls_every_year_since_peak():
    s1 = csv("year_summary").set_index("year")["corp_scope1_mt"]
    after = s1.loc[s1.loc["2013-14":].idxmax():]
    assert (after.diff().dropna() < 0).all()
    assert "with a fall every year since" in findings()


def test_only_note_is_the_abn_typo():
    qc = csv("quality_checks")
    notes = qc[qc["status"] == "note"]
    assert list(notes["check_no"]) == [12] and "the one \"note\" is the ABN typo" in findings()
    assert len(csv("qc_bad_check_digit")) == 1


def test_status_and_roadmap():
    assert "**Status: work in progress (Part 1 of 5 done).**" in README
    rows = [line for line in README.splitlines() if re.match(r"\| [1-5] \|", line)]
    assert len(rows) == 5 and rows[0].endswith("done: [`results/PROFILE.md`](results/PROFILE.md) |")
    assert rows[1].endswith("| next |")


def test_links_resolve():
    for target in re.findall(r"\]\(((?!https?://)[^)#]+)\)", README):
        assert (source.ROOT / target).exists(), target
