"""Read the CER's designated generation facility tables (power stations), 2012-13 to 2024-25 (Part 2).

Each year's table lists, for every controlling corporation that reports a designated generation
facility, one row per power station (type ``F``; ``FA`` for a group of small units reported as one)
and a ``Corporate Total`` row (type ``C``). A station that two corporations both report in full,
because each has operational control, appears twice, once under each corporation, with the same
figures. That is what makes the double counting in the corporate tables measurable.

Like the corporate tables, the layout changes over the years (8 or 14 columns, three header
wordings, UTF-8 with and without a byte-order mark, Windows-1252, one xlsx), so columns are
mapped by their wording. The loader also

* skips the "Grand Total" and "Grid Connected Total" lines at the foot (in 2012-13, 2013-14 and
  2015-16 their numbers are not quoted, so they split into extra fields), and blank padding;
* pads the corporate-total rows of 2015-16, which stop after the scope columns;
* keeps a station listed with a sentence instead of figures (Redbank, 2013-14: no report received)
  with its figures missing;
* reads "-" and blanks as missing (never 0);
* builds a station key from the name without the " (facility)" suffix that one corporation's
  copy of a shared station carries ("Callide C Power Station (facility)").

Any other row it cannot classify raises an error instead of being skipped quietly.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import pandas as pd

from nger import source
from nger.load import LayoutError, clean_name, decode, name_key, parse_number

COLUMNS = ["year", "row_no", "reporter", "reporter_key", "facility", "facility_key", "type", "state",
           "electricity_gj", "scope1_t", "scope2_t", "primary_fuel", "note", "status", "encoding"]
TYPES = {"F", "FA", "C"}
_TOTAL_LINES = ("grand total", "grid connected total")
_NO_REPORT = "The Clean Energy Regulator did not receive a section 19 report"
_MISSING = {"", "-", "N/A", "n/a"}


def facility_key(name: str) -> str:
    """Upper case, single spaces, no trailing ' (facility)' marker."""
    t = re.sub(r"\s+", " ", name.replace("\xa0", " ")).strip()
    t = re.sub(r"\s*\(facility\)$", "", t, flags=re.IGNORECASE)
    return t.upper()


def number(text) -> float | None:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return None
    if isinstance(text, (int, float)):
        return float(text)
    t = str(text).strip()
    return None if t in _MISSING else parse_number(t)


def map_columns(header: list[str]) -> dict[str, int]:
    cols: dict[str, int] = {}
    for i, h in enumerate(header):
        t = re.sub(r"\s+", " ", str(h).replace("﻿", "")).strip().lower()
        if i == 0:
            cols["reporter"] = i
        elif t == "facility name":
            cols["facility"] = i
        elif t == "type":
            cols["type"] = i
        elif t == "state":
            cols["state"] = i
        elif "production (gj)" in t:
            cols["electricity_gj"] = i
        elif "scope 1" in t:
            cols["scope1"] = i
        elif "scope 2" in t:
            cols["scope2"] = i
        elif t == "primary fuel":
            cols["primary_fuel"] = i
        elif "note" in t:
            cols["note"] = i
        elif "production (mwh)" in t or t.startswith(("total emissions", "greenhouse gas emissions total",
                                                       "emission intensity", "emission  intensity",
                                                       "grid connected", "grid")):
            continue                                   # derived or not needed here
        else:
            raise LayoutError(f"unrecognised column header {h!r}")
    for need in ("reporter", "facility", "type", "electricity_gj", "scope1", "scope2"):
        if need not in cols:
            raise LayoutError(f"no {need} column in header {header!r}")
    return cols


def _rows(path: Path, fmt: str) -> tuple[list[list[str]], str]:
    if fmt == "xlsx":
        df = pd.read_excel(path, header=None, dtype=object)
        rows = [["" if (v is None or (isinstance(v, float) and pd.isna(v))) else v for v in r]
                for r in df.itertuples(index=False)]
        return rows, "xlsx"
    text, enc = decode(Path(path).read_bytes())
    return list(csv.reader(io.StringIO(text))), enc


def _find_header(rows: list[list]) -> int:
    for i, r in enumerate(rows):
        first = str(r[0]).replace("﻿", "").strip().lower() if r else ""
        if first in ("reporting entity", "controlling corporation") and len(r) >= 7:
            return i
    raise LayoutError("no header row starting 'Reporting entity' or 'Controlling corporation'")


def parse_file(path: Path, year: str, fmt: str = "csv") -> list[dict]:
    rows, enc = _rows(path, fmt)
    h = _find_header(rows)
    header = [str(c) for c in rows[h]]
    cols = map_columns(header)
    out: list[dict] = []
    for r in rows[h + 1:]:
        cells = [str(c) for c in r]
        if not any(c.strip() for c in cells):
            continue                                   # blank padding
        if cells[0].strip().lower().startswith(_TOTAL_LINES):
            continue                                   # table totals at the foot
        type_cell = cells[cols["type"]].strip() if len(cells) > cols["type"] else ""
        base = {"year": year, "row_no": len(out) + 1, "encoding": enc, "state": None, "primary_fuel": None,
                "note": None, "electricity_gj": None, "scope1_t": None, "scope2_t": None}
        reporter, _ = clean_name(cells[cols["reporter"]])
        facility = re.sub(r"\s+", " ", cells[cols["facility"]]).strip()
        if not reporter or not facility:
            raise LayoutError(f"{Path(path).name}: row with no reporter or facility: {cells[:4]!r}")
        named = {**base, "reporter": reporter, "reporter_key": name_key(reporter), "facility": facility,
                 "facility_key": facility_key(facility)}
        if type_cell[:1] in ("F", "C") and _NO_REPORT in type_cell:
            out.append({**named, "type": type_cell[:1], "note": type_cell[1:].strip(), "status": "no report"})
            continue
        if type_cell in ("CN/A",) and len(cells) == 3:
            out.append({**named, "type": "C", "status": "no report"})  # the same corporation's empty total
            continue
        if type_cell not in TYPES:
            raise LayoutError(f"{Path(path).name}: unknown type {type_cell!r} in {cells[:4]!r}")
        if (len(cells) < len(header) and type_cell == "C"
                and len(cells) > max(cols["electricity_gj"], cols["scope1"], cols["scope2"])):
            r = cells = cells + [""] * (len(header) - len(cells))   # 2015-16 drops a total row's empty tail
        if len(cells) != len(header):
            raise LayoutError(f"{Path(path).name}: row has {len(cells)} fields, header has {len(header)}")
        rec = {**named, "type": type_cell, "status": "reported",
               "electricity_gj": number(r[cols["electricity_gj"]]),
               "scope1_t": number(r[cols["scope1"]]), "scope2_t": number(r[cols["scope2"]])}
        if "state" in cols and cells[cols["state"]].strip() not in _MISSING:
            rec["state"] = cells[cols["state"]].strip()
        if "primary_fuel" in cols and cells[cols["primary_fuel"]].strip() not in _MISSING:
            rec["primary_fuel"] = cells[cols["primary_fuel"]].strip()
        if "note" in cols and cells[cols["note"]].strip() not in _MISSING:
            rec["note"] = re.sub(r"\s+", " ", cells[cols["note"]]).strip()
        out.append(rec)
    return out


def load_all(gen_dir: Path = source.GEN_DIR, files: dict | None = None) -> pd.DataFrame:
    """Every station and corporate-total row of every year, as one DataFrame with COLUMNS."""
    files = source.GEN_FILES if files is None else files
    rows: list[dict] = []
    for name, spec in files.items():
        path = gen_dir / f"{name}.{spec['format']}"
        rows += parse_file(path, spec["year"], spec["format"])
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in ("electricity_gj", "scope1_t", "scope2_t"):
        df[c] = df[c].astype("float64")
    return df
