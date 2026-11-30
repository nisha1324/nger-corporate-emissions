"""Follow each controlling corporation across years (Part 2).

A row of the corporation table is one corporation in one year. To compare years, rows that
belong to the same corporation are joined into one *entity*, by three kinds of link:

* the same identifier (ABN or ACN) in different years, which follows a corporation through
  renames (Caltex Australia -> Ampol, Adelaide Brighton -> Adbri);
* an ACN and an ABN whose last nine digits are that ACN (a company's ABN is built from its ACN);
* the same cleaned name (``name_key``) in different years, which bridges a change of
  identifier (an ACN one year, the group's ABN the next) and the years before 2013-14,
  when the table has no identifier column.

Two kinds of identifier are not used for linking, and are listed in ``suspect_ids``:

* an identifier that fails its check digit (one: the University of Queensland's 2013-14 ABN);
* an identifier that looks *borrowed*: a company shows the number in one year only, shows a
  different number in more years, and the same number appears under another company's name
  in other years. In 2020-21 two small corporations carry other companies' ACNs this way;
  following the number would merge unrelated companies.

The links are joined transitively (union-find). A corporation can never appear twice in one
year, so an entity with two rows in the same year means a wrong link; ``resolve`` raises
instead of returning it.

What an entity is not: the same *group of facilities*. A controlling corporation's group
changes when it buys or sells businesses, so a change in its emissions can be a purchase or
a sale as well as a real cut. The corporate tables cannot separate these.
"""
from __future__ import annotations

from collections import Counter, defaultdict

import pandas as pd

ENTITY_COLUMNS = ["table", "year", "row_no", "entity_id", "entity_name", "id_used"]
SUSPECT_COLUMNS = ["year", "name", "id_type", "id_number", "reason", "usual_id_for_name", "other_names"]


class LinkError(ValueError):
    """Two rows of the same year were linked into one entity."""


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def suspect_ids(corp: pd.DataFrame) -> pd.DataFrame:
    """Identifiers not used for linking: failed check digits, and borrowed numbers."""
    out = []
    valid = corp[corp["id_valid"].fillna(False).astype(bool)]
    names_by_id = valid.groupby("id_number")["name_key"].agg(set).to_dict()
    ids_by_name = valid.groupby("name_key")["id_number"].agg(Counter).to_dict()
    for r in corp[corp["id_valid"].eq(False).fillna(False).astype(bool)].itertuples():
        usual = ids_by_name.get(r.name_key, Counter())
        out.append({"year": r.year, "name": r.name, "id_type": r.id_type, "id_number": r.id_number,
                    "reason": "fails its check digit",
                    "usual_id_for_name": usual.most_common(1)[0][0] if usual else None, "other_names": None})
    for r in valid.itertuples():
        others = names_by_id[r.id_number] - {r.name_key}
        counts = ids_by_name[r.name_key]
        top_other = max((c for i, c in counts.items() if i != r.id_number), default=0)
        if others and counts[r.id_number] == 1 and top_other > 1:
            other_rows = valid[(valid["id_number"] == r.id_number) & (valid["name_key"] != r.name_key)]
            out.append({"year": r.year, "name": r.name, "id_type": r.id_type, "id_number": r.id_number,
                        "reason": "number used by another company in other years",
                        "usual_id_for_name": counts.most_common(1)[0][0],
                        "other_names": "; ".join(sorted({f"{n} ({y})" for n, y in
                                                         zip(other_rows["name"], other_rows["year"])}))})
    return pd.DataFrame(out, columns=SUSPECT_COLUMNS).sort_values(["year", "name"], ignore_index=True)


def resolve(filings: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (entities, suspect_ids) for the corporation table.

    ``entities`` has one row per corporation row (``table``, ``year``, ``row_no``) with its
    ``entity_id``, the entity's latest published name, and the identifier used for linking
    (None when the row has no usable identifier).
    """
    corp = filings[filings["table"] == "corp"].reset_index(drop=True)
    sus = suspect_ids(corp)
    bad = set(zip(sus["year"], sus["id_number"]))
    id_used = [num if (v is True and (y, num) not in bad) else None
               for y, num, v in zip(corp["year"], corp["id_number"], corp["id_valid"].astype(object))]
    corp = corp.assign(id_used=id_used)

    uf = _UnionFind(len(corp))
    first: dict[tuple[str, str], int] = {}
    for i, (num, key) in enumerate(zip(corp["id_used"], corp["name_key"])):
        for k in ((("id", num),) if num else ()) + (("name", key),):
            if k in first:
                uf.union(first[k], i)
            else:
                first[k] = i
    # An ACN links to the ABN that contains it.
    abn_suffix = {num[2:]: i for i, num in enumerate(corp["id_used"]) if num and len(num) == 11}
    for i, num in enumerate(corp["id_used"]):
        if num and len(num) == 9 and num in abn_suffix:
            uf.union(abn_suffix[num], i)

    root = [uf.find(i) for i in range(len(corp))]
    corp = corp.assign(_root=root)
    clash = corp.groupby(["_root", "year"]).size()
    if (clash > 1).any():
        r, y = clash[clash > 1].index[0]
        names = corp.loc[(corp["_root"] == r) & (corp["year"] == y), "name"].tolist()
        raise LinkError(f"{y}: rows {names} were linked into one entity")

    # A stable label: the most recent usable identifier, else the latest name key.
    labels: dict[int, tuple[str, str]] = {}
    for r, g in corp.sort_values(["year", "row_no"]).groupby("_root"):
        ids = g["id_used"].dropna()
        last = g.iloc[-1]
        labels[r] = (ids.iloc[-1] if len(ids) else "name:" + last["name_key"], last["name"])
    ent = corp.assign(entity_id=[labels[r][0] for r in root], entity_name=[labels[r][1] for r in root])
    if ent.groupby("entity_id")["_root"].nunique().max() > 1:
        raise LinkError("two entities share a label")
    return ent[ENTITY_COLUMNS].reset_index(drop=True), sus


def link_summary(filings: pd.DataFrame, entities: pd.DataFrame, since: str) -> dict[str, int]:
    """How the entities from ``since`` on were formed, for the report."""
    f = filings[(filings["table"] == "corp") & (filings["year"] >= since)]
    e = f.merge(entities, on=["table", "year", "row_no"])
    per = e.groupby("entity_id").agg(rows=("year", "size"), names=("name_key", "nunique"),
                                     ids=("id_used", "nunique"), no_id=("id_used", lambda s: s.isna().sum()))
    return {
        "rows": len(e), "entities": len(per),
        "entities_several_years": int((per["rows"] > 1).sum()),
        "entities_several_names": int((per["names"] > 1).sum()),
        "entities_several_ids": int((per["ids"] > 1).sum()),
        "rows_without_usable_id": int(per["no_id"].sum()),
    }


def entity_name_history(filings: pd.DataFrame, entities: pd.DataFrame, since: str) -> pd.DataFrame:
    """Entities published under more than one name from ``since`` on: each name with the years it
    was used, in order of first use (a name can come back, e.g. a one-year short form)."""
    f = filings[(filings["table"] == "corp") & (filings["year"] >= since)]
    e = f.merge(entities, on=["table", "year", "row_no"]).sort_values(["entity_id", "year"])
    rows = []
    for eid, g in e.groupby("entity_id"):
        if g["name_key"].nunique() < 2:
            continue
        names = defaultdict(list)
        for k, n, y in zip(g["name_key"], g["name"], g["year"]):
            names[k].append((y, n))
        hist = [f"{v[0][1]} ({v[0][0]} to {v[-1][0]})" if len(v) > 1 else f"{v[0][1]} ({v[0][0]})"
                for v in sorted(names.values(), key=lambda v: (v[0][0], v[-1][0]))]
        rows.append({"entity_id": eid, "latest_name": g.iloc[-1]["name"], "names": len(names),
                     "first_year": g["year"].min(), "last_year": g["year"].max(), "history": "; ".join(hist)})
    return pd.DataFrame(rows, columns=["entity_id", "latest_name", "names", "first_year", "last_year", "history"])
