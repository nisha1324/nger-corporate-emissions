"""Read the CER's Safeguard Mechanism baselines and emissions tables, 2023-24 and 2024-25 (Part 3).

One row per Safeguard facility: the facility, its responsible emitter (the company with
operational control), state, industry (ANZSIC group), the emission reduction contribution (ERC,
the baseline decline factor), the baseline, covered emissions, carbon units issued and
surrendered, the net emissions number and the net position against the baseline.

Things the loader deals with:

* 2023-24 is Windows-1252, 2024-25 UTF-8; numbers carry thousands separators;
* "-" means "does not apply" (the multi-year monitoring period columns of facilities without
  one) and "N/A" means no baseline was set (one 2024-25 facility has no production variable);
  both are read as missing, never 0;
* ANZSIC arrives as "Coal mining (060)" and is split into a three-digit code and a name, and
  each code is put in one of nine broad sectors (``SECTORS``); an unknown code raises an error
  so a new industry gets a deliberate decision;
* notes can run over several lines; flags are read from them: facilities that are only in the
  table because they are "eligible facilities under 58B" (below the 100,000 t threshold, able to
  earn credits; the CER leaves them out of its scheme totals), landfill baselines and excess
  emissions situations;
* a facility that changed hands during the year appears once per responsible emitter
  (Blackwater and Daunia mines in 2023-24, Telfer in 2024-25), so a facility row is keyed by
  facility name and responsible emitter.

Every column is mapped from its header wording; an unrecognised header raises an error.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from pathlib import Path

import pandas as pd

from nger import source
from nger.load import LayoutError, decode, name_key, parse_number

# header wording (lower case, single spaces) -> column name
HEADERS = {
    "facility name": "facility",
    "responsible emitter": "emitter",
    "state/territory of operation": "state",
    "anzsic": "anzsic",
    "erc": "erc",
    "baseline emissions number": "baseline_t",
    "covered emissions": "covered_t",
    "borrowing adjustment amount": "borrowing_t",
    "accus issued": "accus_issued_t",
    "accus deemed surrendered": "accus_deemed_t",
    "accus surrendered": "accus_surrendered_t",
    "smcs surrendered": "smcs_surrendered_t",
    "net emissions number": "net_t",
    "net position number": "net_position_t",
    "smcs issued": "smcs_issued_t",
    "units relinquished": "units_relinquished_t",
    "cumulative mymp net emissions number": "mymp_net_t",
    "cumulative mymp net position number": "mymp_position_t",
    "ghg carbon dioxide": "co2_t",
    "ghg methane": "ch4_t",
    "ghg nitrous oxide": "n2o_t",
    "ghg other": "other_ghg_t",
    "notes": "note",
}
NUMERIC = [c for c in HEADERS.values() if c.endswith("_t")] + ["erc"]
REQUIRED = {"facility", "emitter", "anzsic", "baseline_t", "covered_t", "accus_issued_t", "accus_deemed_t",
            "accus_surrendered_t", "smcs_surrendered_t", "net_t", "net_position_t", "smcs_issued_t"}
COLUMNS = (["year", "row_no", "facility", "facility_key", "emitter", "emitter_key", "state", "anzsic_code",
            "anzsic_name", "sector"] + NUMERIC
           + ["note", "eligible_58b", "landfill", "mymp", "excess_situation", "no_baseline", "encoding"])
_MISSING = {"", "-", "N/A", "n/a"}

# Broad sectors from the three-digit ANZSIC 2006 group, as (first code, last code, sector).
SECTORS = [
    ("060", "060", "Coal mining"),
    ("070", "070", "Oil and gas extraction"),
    ("080", "080", "Metal ore mining"),
    ("110", "169", "Food, paper and other manufacturing"),
    ("170", "189", "Fuels, chemicals and fertiliser"),
    ("200", "209", "Cement, lime, glass and minerals"),
    ("210", "214", "Metals manufacturing"),
    ("260", "299", "Electricity, gas, water and waste"),
    ("460", "529", "Transport"),
]


def sector_of(code: str) -> str:
    for lo, hi, name in SECTORS:
        if lo <= code <= hi:
            return name
    raise LayoutError(f"ANZSIC code {code!r} is not in any sector; add it to nger.safeguard.SECTORS")


def split_anzsic(text: str) -> tuple[str, str]:
    """'Coal mining (060)' -> ('060', 'Coal mining')."""
    m = re.fullmatch(r"\s*(.+?)\s*\((\d{3})\)\s*", text)
    if not m:
        raise LayoutError(f"ANZSIC cell not in the form 'Name (123)': {text!r}")
    return m.group(2), m.group(1)


def facility_key(name: str) -> str:
    return re.sub(r"\s+", " ", name.replace("\xa0", " ")).strip().upper()


def number(text: str) -> float | None:
    t = text.replace("\xa0", " ").strip()
    return None if t in _MISSING else parse_number(t)


def map_columns(header: list[str]) -> dict[str, int]:
    cols: dict[str, int] = {}
    for i, h in enumerate(header):
        t = re.sub(r"\s+", " ", h.replace("﻿", "")).strip().lower()
        if t not in HEADERS:
            raise LayoutError(f"unrecognised column header {h!r}")
        cols[HEADERS[t]] = i
    if missing := REQUIRED - cols.keys():
        raise LayoutError(f"no {sorted(missing)} column in header {header!r}")
    return cols


def parse_file(path: Path, year: str) -> list[dict]:
    text, enc = decode(Path(path).read_bytes())
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or not rows[0] or rows[0][0].replace("﻿", "").strip().lower() != "facility name":
        raise LayoutError(f"{Path(path).name}: first line is not the header ('Facility name', ...)")
    header = rows[0]
    cols = map_columns(header)
    out: list[dict] = []
    for cells in rows[1:]:
        if not any(c.strip() for c in cells):
            continue                                   # blank padding
        if len(cells) != len(header):
            raise LayoutError(f"{Path(path).name}: row has {len(cells)} fields, header has {len(header)}: "
                              f"{cells[:2]!r}")
        get = {k: cells[i] for k, i in cols.items()}
        facility = re.sub(r"\s+", " ", get["facility"]).strip()
        emitter = re.sub(r"\s+", " ", get["emitter"]).strip()
        if not facility or not emitter:
            raise LayoutError(f"{Path(path).name}: row with no facility or emitter: {cells[:3]!r}")
        code, anzsic_name = split_anzsic(get["anzsic"])
        note = re.sub(r"\s+", " ", get.get("note", "")).strip()
        note = None if note in _MISSING else note
        rec = {"year": year, "row_no": len(out) + 1, "facility": facility, "facility_key": facility_key(facility),
               "emitter": emitter, "emitter_key": name_key(emitter),
               "state": get.get("state", "").strip() or None, "anzsic_code": code, "anzsic_name": anzsic_name,
               "sector": sector_of(code), "note": note, "encoding": enc}
        for c in NUMERIC:
            rec[c] = number(get[c]) if c in get else None
        low = (note or "").lower()
        rec["eligible_58b"] = "eligible facility under 58b" in low
        rec["landfill"] = "landfill baseline" in low
        rec["excess_situation"] = "excess emissions situation" in low
        rec["mymp"] = rec["mymp_net_t"] is not None
        rec["no_baseline"] = rec["baseline_t"] is None
        if rec["covered_t"] is None or rec["net_t"] is None:
            raise LayoutError(f"{Path(path).name}: {facility!r} has no covered or net emissions")
        if rec["no_baseline"] and "no baseline has been set" not in low:
            raise LayoutError(f"{Path(path).name}: {facility!r} has no baseline and no note saying why")
        out.append(rec)
    return out


def match_key(name: str) -> str:
    """Name for matching across years: letters and digits only, upper case ('Sino Iron Project – Cape
    Preston' and 'Sino Iron Project - Cape Preston' match)."""
    return re.sub(r"[^0-9A-Z]", "", unicodedata.normalize("NFKD", name).upper())


SITE_COLUMNS = ["year", "facility_key", "facility", "site_id", "site_name", "link_rule"]
RULE_SAME = "same name"
RULE_PUNCT = "same name apart from punctuation"
RULE_HAND = "hand-checked link"


def load_links(path: Path) -> pd.DataFrame:
    links = pd.read_csv(path, dtype=str, keep_default_na=False)
    expected = ["year_from", "facility_from", "year_to", "facility_to", "decision", "reason", "source"]
    if list(links.columns) != expected:
        raise LayoutError(f"{Path(path).name}: columns {list(links.columns)}, expected {expected}")
    if bad := set(links["decision"]) - {"linked", "not linked"}:
        raise LayoutError(f"{Path(path).name}: unknown decision {sorted(bad)}")
    return links


def assign_sites(sg: pd.DataFrame, links: pd.DataFrame) -> pd.DataFrame:
    """Follow each Safeguard facility across years as a *site*.

    A facility joins the site of an earlier year's facility with the same name (``facility_key``),
    else the same name apart from punctuation and case (``match_key``), else through a hand-checked
    link in ``links`` (renames and one split; every link is listed with its reason). A site is named
    after its first year's facility. Raises if a link names a facility that is not in that year's
    table, if a link is not needed (the names already match), or if one site-year mixes facilities
    in and out of the scheme (58B).
    """
    fac = (sg[["year", "facility_key", "facility", "eligible_58b"]]
           .drop_duplicates(["year", "facility_key"]).sort_values(["year", "facility_key"]).reset_index(drop=True))
    fac["mk"] = fac["facility"].map(match_key)
    years = sorted(fac["year"].unique())
    clash = fac.groupby(["year", "mk"])["facility_key"].nunique()
    if (clash > 1).any():
        raise LayoutError(f"facilities whose names differ only in punctuation: {clash[clash > 1].index.tolist()}")
    keys ={(r.year, r.facility_key) for r in fac.itertuples()}
    hand: dict[tuple[str, str], tuple[str, str]] = {}
    for r in links[links["decision"] == "linked"].itertuples():
        a, b = (r.year_from, facility_key(r.facility_from)), (r.year_to, facility_key(r.facility_to))
        for k in (a, b):
            if k not in keys:
                raise LayoutError(f"link names {k[1]!r}, which is not in the {k[0]} Safeguard table")
        if match_key(r.facility_from) == match_key(r.facility_to):
            raise LayoutError(f"link {r.facility_from!r} -> {r.facility_to!r} is not needed: the names match")
        if years.index(r.year_to) != years.index(r.year_from) + 1:
            raise LayoutError(f"link {r.facility_from!r} -> {r.facility_to!r} is not between consecutive years")
        if b in hand:
            raise LayoutError(f"{b[1]!r} ({b[0]}) is linked twice")
        hand[b] = a
    site: dict[tuple[str, str], tuple[str, str]] = {}       # (year, facility_key) -> (site_id, site_name)
    rule: dict[tuple[str, str], str | None] = {}
    for i, y in enumerate(years):
        prev = fac[fac["year"] == years[i - 1]] if i else fac.iloc[0:0]
        by_key = {r.facility_key: (r.year, r.facility_key) for r in prev.itertuples()}
        by_mk = {r.mk: (r.year, r.facility_key) for r in prev.itertuples()}
        for r in fac[fac["year"] == y].itertuples():
            k = (y, r.facility_key)
            if k in hand:
                if r.facility_key in by_key or r.mk in by_mk:
                    raise LayoutError(f"{r.facility!r} ({y}) is linked by hand but also matches by name")
                src, how = hand[k], RULE_HAND
            elif r.facility_key in by_key:
                src, how = by_key[r.facility_key], RULE_SAME
            elif r.mk in by_mk:
                src, how = by_mk[r.mk], RULE_PUNCT
            else:
                src, how = None, None
            site[k] = site[src] if src else (f"{y}|{r.facility_key}", r.facility)
            rule[k] = how
    fac["site_id"] = [site[(r.year, r.facility_key)][0] for r in fac.itertuples()]
    fac["site_name"] = [site[(r.year, r.facility_key)][1] for r in fac.itertuples()]
    fac["link_rule"] = [rule[(r.year, r.facility_key)] for r in fac.itertuples()]
    mixed = fac.groupby(["year", "site_id"])["eligible_58b"].nunique()
    if (mixed > 1).any():
        raise LayoutError(f"site-years mixing 58B and scheme facilities: {mixed[mixed > 1].index.tolist()}")
    return fac[SITE_COLUMNS]


def load_all(sg_dir: Path = source.SAFEGUARD_DIR, files: dict | None = None) -> pd.DataFrame:
    """Every facility row of every year, as one DataFrame with COLUMNS."""
    files = source.SG_FILES if files is None else files
    rows: list[dict] = []
    for name, spec in files.items():
        rows += parse_file(sg_dir / f"{name}.csv", spec["year"])
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in NUMERIC:
        df[c] = df[c].astype("float64")
    return df
