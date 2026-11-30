"""Download the 34 NGER corporate CSVs from cer.gov.au and check them against the pinned hashes.

    python scripts/download_data.py                 # download any file missing from data/raw/, then check all 34
    python scripts/download_data.py --check         # check data/raw/ only; never touches the network
    python scripts/download_data.py --refetch DIR   # download all 34 again into DIR and compare with the pins

The files are small (~600 KB) and CC BY 4.0, so they are committed in data/raw/ and the analysis
never needs the network. The CER sometimes republishes a year's table after compliance work
("We may periodically republish NGER data"); `--refetch` shows whether that has happened since
the snapshot. A changed file fails the check rather than being analysed silently.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nger import source  # noqa: E402

USER_AGENT = "Mozilla/5.0 (compatible; portfolio data analysis; one-off download)"


def fetch(url: str, timeout: int = 60) -> tuple[bytes, str | None]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.headers.get("Content-Type")


def check(raw_dir: Path) -> bool:
    ok = True
    for name, spec in source.FILES.items():
        path = source.raw_path(name, raw_dir)
        if not path.exists():
            print(f"MISSING   {name}", file=sys.stderr)
            ok = False
        elif (digest := source.sha256_file(path)) != spec["sha256"]:
            print(f"CHANGED   {name}: pinned {spec['sha256'][:12]}…, file {digest[:12]}…", file=sys.stderr)
            ok = False
    n_ok = sum(source.raw_path(k, raw_dir).exists() and source.sha256_file(source.raw_path(k, raw_dir)) == s["sha256"]
               for k, s in source.FILES.items())
    print(f"{n_ok} of {len(source.FILES)} files match the pinned SHA-256")
    return ok


def download_into(raw_dir: Path, only_missing: bool) -> dict:
    raw_dir.mkdir(parents=True, exist_ok=True)
    got = {}
    for name, spec in source.FILES.items():
        path = source.raw_path(name, raw_dir)
        if only_missing and path.exists() and source.sha256_file(path) == spec["sha256"]:
            continue
        data, ctype = fetch(spec["url"])
        if not (ctype or "").startswith("text/csv"):
            raise OSError(f"{name}: expected text/csv, got {ctype!r}")
        path.write_bytes(data)
        got[name] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(f"downloaded {name} ({len(data):,} bytes)")
    return got


def write_manifest(downloaded: dict) -> None:
    old = json.loads(source.MANIFEST_PATH.read_text()) if source.MANIFEST_PATH.exists() else {}
    files = old.get("files", {})
    for name, spec in source.FILES.items():
        entry = files.get(name, {})
        entry.update({"table": spec["table"], "year": spec["year"], "url": spec["url"], "page": spec["page"],
                      "bytes": spec["bytes"], "sha256": spec["sha256"]})
        if name in downloaded:
            entry["downloaded_utc"] = downloaded[name]
        files[name] = entry
    out = {"source": "Clean Energy Regulator, National Greenhouse and Energy Reporting (NGER) corporate data",
           "licence": source.LICENCE, "attribution": source.ATTRIBUTION,
           "files": {k: files[k] for k in source.FILES}}
    source.MANIFEST_PATH.write_text(json.dumps(out, indent=2) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="check data/raw/ only (no network)")
    g.add_argument("--refetch", type=Path, metavar="DIR", help="download all files into DIR and compare")
    args = ap.parse_args()
    if args.refetch:
        download_into(args.refetch, only_missing=False)
        return 0 if check(args.refetch) else 1
    if not args.check:
        got = download_into(source.RAW_DIR, only_missing=True)
        if got:
            write_manifest(got)
    return 0 if check(source.RAW_DIR) else 1


if __name__ == "__main__":
    sys.exit(main())
