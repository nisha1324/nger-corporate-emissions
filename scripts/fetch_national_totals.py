"""Record the national totals the CER states on each year's "published data highlights" page.

    python scripts/fetch_national_totals.py     # writes data/reference/cer_national_totals.csv

Each highlights page opens with "corporations reported a total of: X million tonnes ... scope 1 ...
Y million tonnes ... scope 2 ... and Z petajoules net energy consumed". The published tables list
only corporations above the publication threshold (50 kt of scope 1 + scope 2, per the CER), so
these headline totals are the yardstick for how much of what was reported the tables cover.
Pages exist from 2014-15.
The committed CSV is the record; the script is here so it can be checked or refreshed.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nger import source  # noqa: E402

PAGE = "https://cer.gov.au/markets/reports-and-data/nger-reporting-data-and-registers/{year}-published-data-highlights"
FIRST_YEAR = "2014-15"
OUT = source.REFERENCE_DIR / "cer_national_totals.csv"
USER_AGENT = "Mozilla/5.0 (compatible; portfolio data analysis; one-off download)"

_NUM = r"([\d,]+(?:\.\d+)?)"
PATTERN = re.compile(
    r"total of:\s*" + _NUM + r"\s*(?:million tonnes|Mt).*?scope 1.*?"
    + _NUM + r"\s*(?:million tonnes|Mt).*?scope 2.*?"
    + _NUM + r"\s*(?:petajoules|PJ)", re.S | re.I)


def page_text(raw_html: str) -> str:
    m = re.search(r"<main.*?</main>", raw_html, re.S)
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", m.group(0) if m else raw_html, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body)).replace("​", "")
    return re.sub(r"\s+", " ", text)


def parse_totals(text: str) -> tuple[float, float, float]:
    m = PATTERN.search(text)
    if not m:
        raise ValueError("no 'total of:' sentence found")
    return tuple(float(g.replace(",", "")) for g in m.groups())


def main() -> int:
    rows = []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for year in [y for y in source.YEARS if y >= FIRST_YEAR]:
        url = PAGE.format(year=year)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp:
            s1, s2, pj = parse_totals(page_text(resp.read().decode("utf-8", "replace")))
        rows.append({"year": year, "scope1_mt": s1, "scope2_mt": s2, "net_energy_pj": pj,
                     "source_url": url, "retrieved": today})
        print(year, s1, s2, pj)
    source.REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT.relative_to(source.ROOT)} ({len(rows)} years)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
