"""Part 3: link each Safeguard facility's responsible emitter to a controlling corporation of Parts 1 and 2.

The two tables name different companies. The Safeguard table names the *responsible emitter*, the company
with operational control of the facility (often an operating subsidiary: "Hamersley Iron Pty. Limited",
"QCLNG Operating Company Pty Ltd"). The corporate table names the *controlling corporation*, the top Australian
company of the group ("RIO TINTO LIMITED"). Neither table has an ABN for the other, so a responsible emitter is
linked to a corporation in the same year by one of two rules:

* **same name**: the emitter's cleaned name (``nger.load.name_key``) is a corporation's in that year's table;
* **hand-checked link**: a row of ``data/reference/safeguard_emitter_links.csv``, one per emitter per year
  (ownership can change between years), with its evidence: the group's name in the emitter's or facility's
  name ("group name"), or a public ownership source ("published ownership"), and the reason.

Checks (``LinkError``): a link names an emitter that is not in that year's Safeguard table or a corporation that
is not in that year's corporate table; a link is not needed (the names already match); an emitter is linked
twice in a year; a "published ownership" link has no source; or the hand links put more covered emissions on a
corporation than the scope 1 it published (allowing ``SCOPE1_TOLERANCE`` for the tables' different publication
dates). Covered emissions are part of a facility's scope 1, so a corporation's linked covered emissions should
not exceed its scope 1; when a *same-name* match does (a facility that changed hands during the year), it is
reported, not raised.

An emitter with no link stays unlinked. Linking is by name and evidence, never by matching figures alone:
plenty of unrelated corporations have a scope 1 within a few per cent of a given facility's.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from nger.load import name_key

LINK_COLUMNS = ["year", "emitter", "corporation", "evidence", "reason", "source"]
EVIDENCE = {"group name", "published ownership"}
OWNER_COLUMNS = ["year", "emitter_key", "emitter", "entity_id", "corporation", "corporation_key", "link_rule",
                 "evidence"]
RULE_SAME = "same name"
RULE_HAND = "hand-checked link"
SCOPE1_TOLERANCE = 0.01


class LinkError(ValueError):
    """A hand-checked emitter link that cannot be right."""


def load_links(path: Path) -> pd.DataFrame:
    links = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(links.columns) != LINK_COLUMNS:
        raise LinkError(f"{Path(path).name}: columns {list(links.columns)}, expected {LINK_COLUMNS}")
    if bad := set(links["evidence"]) - EVIDENCE:
        raise LinkError(f"{Path(path).name}: unknown evidence {sorted(bad)}")
    no_src = links[(links["evidence"] == "published ownership") & (links["source"].str.strip() == "")]
    if len(no_src):
        raise LinkError(f"{Path(path).name}: no source for {no_src['emitter'].tolist()}")
    if (links["reason"].str.strip() == "").any():
        raise LinkError(f"{Path(path).name}: a link has no reason")
    return links


def assign_owners(sg: pd.DataFrame, corp: pd.DataFrame, links: pd.DataFrame) -> pd.DataFrame:
    """One row per Safeguard year and responsible emitter, with its corporation (or none).

    ``sg``: Safeguard rows with year, emitter, emitter_key, covered_t.
    ``corp``: corporate-table rows with year, name, name_key, entity_id, scope1_t.
    """
    em = (sg.groupby(["year", "emitter_key"], as_index=False)
            .agg(emitter=("emitter", "first"), covered_t=("covered_t", "sum")))
    corp = corp.drop_duplicates(["year", "name_key"])
    by_key = {(r.year, r.name_key): r for r in corp.itertuples()}
    emitters = set(zip(em["year"], em["emitter_key"]))
    hand: dict[tuple[str, str], tuple[str, str]] = {}
    for r in links.itertuples():
        ek, ck = name_key(r.emitter), name_key(r.corporation)
        if (r.year, ek) not in emitters:
            raise LinkError(f"link names {r.emitter!r}, which is not in the {r.year} Safeguard table")
        if (r.year, ck) not in by_key:
            raise LinkError(f"link names {r.corporation!r}, which is not in the {r.year} corporate table")
        if (r.year, ek) in by_key:
            raise LinkError(f"link for {r.emitter!r} ({r.year}) is not needed: the name matches a corporation")
        if (r.year, ek) in hand:
            raise LinkError(f"{r.emitter!r} is linked twice in {r.year}")
        hand[(r.year, ek)] = (ck, r.evidence)
    rows = []
    for r in em.itertuples():
        k = (r.year, r.emitter_key)
        if k in by_key:
            c, rule, ev = by_key[k], RULE_SAME, None
        elif k in hand:
            c, rule, ev = by_key[(r.year, hand[k][0])], RULE_HAND, hand[k][1]
        else:
            c, rule, ev = None, None, None
        rows.append({"year": r.year, "emitter_key": r.emitter_key, "emitter": r.emitter,
                     "entity_id": c.entity_id if c else None, "corporation": c.name if c else None,
                     "corporation_key": c.name_key if c else None, "link_rule": rule, "evidence": ev,
                     "_covered_t": r.covered_t})
    out = pd.DataFrame(rows)
    linked = out[out["corporation_key"].notna()]
    per = linked.groupby(["year", "corporation_key"]).agg(
        covered_t=("_covered_t", "sum"), hand=("link_rule", lambda s: (s == RULE_HAND).any())).reset_index()
    per["scope1_t"] = [by_key[(y, k)].scope1_t for y, k in zip(per["year"], per["corporation_key"])]
    over = per[per["hand"] & (per["covered_t"] > per["scope1_t"].fillna(0) * (1 + SCOPE1_TOLERANCE))]
    if len(over):
        raise LinkError("hand links put more covered emissions on a corporation than its scope 1: "
                        f"{over[['year', 'corporation_key', 'covered_t', 'scope1_t']].values.tolist()}")
    return out[OWNER_COLUMNS].sort_values(["year", "emitter_key"], ignore_index=True)
