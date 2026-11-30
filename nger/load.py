"""Read the 34 published CSVs into one tidy table.

Over 17 years the CER has used four column layouts and several header wordings, so nothing
here relies on column positions. For each file the loader:

* decodes it (UTF-8, with or without a byte-order mark; two files are Windows-1252),
* finds the header row (one file has eight lines of notes above it) and maps columns by
  their wording ("scope 1", "scope 2", "energy", "ABN" / "identifying details", "notes"),
* sets aside table footnotes ("Please note ..."),
* keeps every data row, including the two corporations listed with no figures (one whose
  data was withheld, one that did not report), and stops at blank padding rows,
* parses numbers written as "1,234,567" (blank stays missing; it is never read as 0),
* cleans names (stray spaces, non-breaking spaces, footnote markers such as "Boral Limited2"
  in 2009-10) and builds a matching key, and
* reads the identifier where one is given (from 2013-14): an 11-digit ABN, or a 9-digit ACN
  (company number; some lost their leading zeros in the file and are padded back), and
  checks its check digits. Addresses, "Not reported" and blanks are kept as "none".

Any row the loader cannot classify raises an error instead of being skipped quietly.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import pandas as pd

from nger import source

COLUMNS = ["table", "year", "row_no", "name_raw", "name", "name_key", "id_raw", "id_type", "id_number", "id_valid",
           "scope1_t", "scope2_t", "scope12_published_t", "energy_gj", "energy_measure", "note",
           "status", "footnote_marker", "encoding"]

# One-field rows: a corporation listed with a sentence instead of figures.
_STATUS_PHRASES = {
    "All or part of the greenhouse and energy information": "withheld",
    "The Clean Energy Regulator did not receive a section 19 report": "no report",
}
_EMPTY_NOTES = {"", "-", "N/A", "n/a"}
_ABN_WEIGHTS = (10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19)
_FOOTNOTE = re.compile(r"(?<=[A-Za-z])[12]$")


class LayoutError(ValueError):
    """A file or row the loader does not recognise."""


def decode(data: bytes) -> tuple[str, str]:
    """Return (text, encoding name). UTF-8 first (BOM stripped), then Windows-1252."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8"), "utf-8-bom"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252"), "cp1252"


def map_columns(header: list[str]) -> dict[str, int]:
    """Map the meaning of each column from its header wording."""
    cols: dict[str, int] = {}
    for i, h in enumerate(header):
        t = re.sub(r"\s+", " ", h.replace("﻿", "")).strip().lower()
        if i == 0:
            cols["name"] = i
        elif t == "abn" or t.startswith("identifying"):
            cols["id"] = i
        elif "1+2" in t:
            cols["scope12"] = i
        elif "scope 1" in t:
            cols["scope1"] = i
        elif "scope 2" in t:
            cols["scope2"] = i
        elif "energy" in t:
            cols["energy"] = i
        elif "note" in t:
            cols["note"] = i
        else:
            raise LayoutError(f"unrecognised column header {h!r}")
    for need in ("name", "scope1", "scope2", "energy"):
        if need not in cols:
            raise LayoutError(f"no {need} column in header {header!r}")
    return cols


def energy_measure(header_cell: str) -> str:
    t = header_cell.lower()
    if "net" in t:
        return "net energy consumed"
    if "total energy consumption" in t:
        return "total energy consumption"
    return "energy consumed"


def parse_number(text: str) -> float | None:
    t = text.replace("\xa0", " ").strip().replace(",", "").replace(" ", "")
    if t == "":
        return None
    if not re.fullmatch(r"-?\d+(\.\d+)?", t):
        raise LayoutError(f"not a number: {text!r}")
    return float(t)


def clean_name(raw: str) -> tuple[str, bool]:
    """Tidy a published name for display; return (name, had_footnote_marker)."""
    name = re.sub(r"\s+", " ", raw.replace("\xa0", " ")).strip()
    marked = bool(_FOOTNOTE.search(name))
    if marked:
        name = _FOOTNOTE.sub("", name)
    return name, marked


def name_key(name: str) -> str:
    """A matching key: upper case, no punctuation, LIMITED -> LTD, PROPRIETARY -> PTY."""
    t = name.upper().replace("’", "'").replace("&", " AND ")
    t = re.sub(r"[.,'()\-/]", " ", t)
    words = {"LIMITED": "LTD", "PROPRIETARY": "PTY"}
    return " ".join(words.get(w, w) for w in t.split())


def classify_id(text: str | None) -> tuple[str, str | None]:
    """Return (id_type, digits): ("ABN", 11 digits), ("ACN", 9 digits) or ("none", None).

    Only a cell made of digits and spaces counts. 7- or 8-digit numbers are ACNs that lost
    their leading zeros (e.g. 5620860 in 2016-17 is 005 620 860 in later years).
    """
    if text is None or not re.fullmatch(r"[\d\s]+", text.strip()):
        return "none", None
    digits = re.sub(r"\D", "", text)
    if len(digits) == 11:
        return "ABN", digits
    if 7 <= len(digits) <= 9:
        return "ACN", digits.zfill(9)
    return "none", None


def abn_is_valid(abn: str) -> bool:
    """The ABN check-digit rule: subtract 1 from the first digit, weight, sum, divisible by 89."""
    d = [int(c) for c in abn]
    d[0] -= 1
    return sum(x * w for x, w in zip(d, _ABN_WEIGHTS)) % 89 == 0


def acn_is_valid(acn: str) -> bool:
    """The ACN check-digit rule: weights 8..1 on the first 8 digits; check = (10 - sum % 10) % 10."""
    d = [int(c) for c in acn]
    return (10 - sum(x * w for x, w in zip(d[:8], range(8, 0, -1))) % 10) % 10 == d[8]


def id_is_valid(id_type: str, number: str | None) -> bool | None:
    if id_type == "ABN":
        return abn_is_valid(number)
    if id_type == "ACN":
        return acn_is_valid(number)
    return None


def _find_header(rows: list[list[str]]) -> int:
    for i, r in enumerate(rows):
        if len(r) >= 4 and any("scope 1" in c.lower() or c.strip().lower() == "scope 1" for c in r):
            return i
    raise LayoutError("no header row with a scope 1 column")


def parse_file(path: Path, table: str, year: str, footnotes: list[str] | None = None) -> list[dict]:
    """Data rows of one file. Table footnotes ("Please note ...") go to `footnotes` if given."""
    text, enc = decode(Path(path).read_bytes())
    rows = list(csv.reader(io.StringIO(text)))
    h = _find_header(rows)
    header = rows[h]
    cols = map_columns(header)
    measure = energy_measure(header[cols["energy"]])
    out: list[dict] = []
    for r in rows[h + 1:]:
        if not any(c.strip() for c in r):
            continue                                   # blank padding (2015-16 RTC table)
        base = {"table": table, "year": year, "row_no": len(out) + 1, "encoding": enc,
                "energy_measure": measure, "id_raw": None, "id_type": None, "id_number": None, "id_valid": None,
                "scope1_t": None, "scope2_t": None, "scope12_published_t": None, "energy_gj": None,
                "note": None}
        if len(r) == 1:                                # a corporation listed with a sentence, no figures
            cell = r[0]
            if cell.strip().startswith("Please note"):
                if footnotes is not None:
                    footnotes.append(re.sub(r"\s+", " ", cell).strip())
                continue
            for phrase, status in _STATUS_PHRASES.items():
                if phrase in cell:
                    raw_name, sentence = cell.split(phrase, 1)
                    name, marked = clean_name(raw_name)
                    out.append({**base, "name_raw": raw_name, "name": name, "name_key": name_key(name),
                                "note": (phrase + sentence).strip(), "status": status,
                                "footnote_marker": marked})
                    break
            else:
                raise LayoutError(f"{path.name}: one-field row not understood: {cell[:80]!r}")
            continue
        if len(r) != len(header):
            raise LayoutError(f"{path.name}: row has {len(r)} fields, header has {len(header)}")
        name, marked = clean_name(r[cols["name"]])
        if not name:
            raise LayoutError(f"{path.name}: data row with no name: {r!r}")
        rec = {**base, "name_raw": r[cols["name"]], "name": name, "name_key": name_key(name),
               "footnote_marker": marked, "status": "reported",
               "scope1_t": parse_number(r[cols["scope1"]]), "scope2_t": parse_number(r[cols["scope2"]]),
               "energy_gj": parse_number(r[cols["energy"]])}
        if "scope12" in cols:
            rec["scope12_published_t"] = parse_number(r[cols["scope12"]])
        if "id" in cols:
            rec["id_raw"] = r[cols["id"]]
            rec["id_type"], rec["id_number"] = classify_id(r[cols["id"]])
            rec["id_valid"] = id_is_valid(rec["id_type"], rec["id_number"])
        if "note" in cols and r[cols["note"]].strip() not in _EMPTY_NOTES:
            rec["note"] = re.sub(r"\s+", " ", r[cols["note"]]).strip()
        out.append(rec)
    return out


def load_footnotes(raw_dir: Path = source.RAW_DIR, files: dict | None = None) -> pd.DataFrame:
    """Table footnotes found below the data, one row per footnote."""
    files = source.FILES if files is None else files
    out = []
    for name, spec in files.items():
        notes: list[str] = []
        parse_file(source.raw_path(name, raw_dir), spec["table"], spec["year"], notes)
        out += [{"table": spec["table"], "year": spec["year"], "footnote": t} for t in notes]
    return pd.DataFrame(out, columns=["table", "year", "footnote"])


def load_all(raw_dir: Path = source.RAW_DIR, files: dict | None = None) -> pd.DataFrame:
    """Every data row of every file, in file order, as one DataFrame with COLUMNS."""
    files = source.FILES if files is None else files
    rows: list[dict] = []
    for name, spec in files.items():
        rows += parse_file(source.raw_path(name, raw_dir), spec["table"], spec["year"])
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in ("scope1_t", "scope2_t", "scope12_published_t", "energy_gj"):
        df[c] = df[c].astype("float64")
    df["id_valid"] = df["id_valid"].astype("boolean")
    return df
