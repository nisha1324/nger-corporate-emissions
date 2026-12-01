"""Download the NGER files from cer.gov.au and check them against the pinned hashes.

    python scripts/download_data.py                 # download any file missing from data/raw/, then check all 49
    python scripts/download_data.py --check         # check data/raw/ only; never touches the network
    python scripts/download_data.py --refetch DIR   # download all 49 again into DIR and compare with the pins

Three sets of files, all pinned in nger/source.py:

* the 34 corporate tables (controlling corporations and RTC holders, 2008-09 to 2024-25), in data/raw/;
* the 13 tables of designated generation facilities (power stations, 2012-13 to 2024-25), in
  data/raw/generation/ (CSV, except 2019-20, which the CER publishes as xlsx only);
* the 2 Safeguard Mechanism baselines and emissions tables (2023-24 and 2024-25), in data/raw/safeguard/.

The files are small (~1.6 MB) and CC BY 4.0, so they are committed and the analysis never needs
the network. The CER sometimes republishes a year's table after compliance work ("We may
periodically republish NGER data"); `--refetch` shows whether that has happened since the
snapshot. A changed file fails the check rather than being analysed silently.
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
CONTENT_TYPES = {"csv": "text/csv", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def fetch(url: str, timeout: int = 60) -> tuple[bytes, str | None]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.headers.get("Content-Type")


def all_files(raw_dir: Path) -> dict[str, tuple[dict, Path]]:
    """Every pinned file with where it lives under raw_dir (generation files in raw_dir/generation)."""
    out = {name: (spec, source.raw_path(name, raw_dir)) for name, spec in source.FILES.items()}
    out |= {name: (spec, source.gen_path(name, raw_dir / "generation")) for name, spec in source.GEN_FILES.items()}
    out |= {name: (spec, source.sg_path(name, raw_dir / "safeguard")) for name, spec in source.SG_FILES.items()}
    return out


def check(raw_dir: Path) -> bool:
    ok, n_ok = True, 0
    files = all_files(raw_dir)
    for name, (spec, path) in files.items():
        if not path.exists():
            print(f"MISSING   {name}", file=sys.stderr)
            ok = False
        elif (digest := source.sha256_file(path)) != spec["sha256"]:
            print(f"CHANGED   {name}: pinned {spec['sha256'][:12]}…, file {digest[:12]}…", file=sys.stderr)
            ok = False
        else:
            n_ok += 1
    print(f"{n_ok} of {len(files)} files match the pinned SHA-256")
    return ok


def download_into(raw_dir: Path, only_missing: bool) -> dict:
    got = {}
    for name, (spec, path) in all_files(raw_dir).items():
        if only_missing and path.exists() and source.sha256_file(path) == spec["sha256"]:
            continue
        data, ctype = fetch(spec["url"])
        want = CONTENT_TYPES[spec.get("format", "csv")]
        if not (ctype or "").startswith(want):
            raise OSError(f"{name}: expected {want}, got {ctype!r}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        got[name] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(f"downloaded {name} ({len(data):,} bytes)")
    return got


def write_manifest(downloaded: dict) -> None:
    old = json.loads(source.MANIFEST_PATH.read_text()) if source.MANIFEST_PATH.exists() else {}
    files = old.get("files", {})
    for name, (spec, path) in all_files(source.RAW_DIR).items():
        entry = files.get(name, {})
        entry.update({"table": spec["table"], "year": spec["year"], "url": spec["url"], "page": spec["page"],
                      "path": path.relative_to(source.ROOT).as_posix(), "bytes": spec["bytes"],
                      "sha256": spec["sha256"]})
        if name in downloaded:
            entry["downloaded_utc"] = downloaded[name]
        files[name] = entry
    out = {"source": "Clean Energy Regulator, National Greenhouse and Energy Reporting (NGER) corporate and "
                     "designated generation facility data, and Safeguard Mechanism baselines and emissions data",
           "licence": source.LICENCE, "attribution": source.ATTRIBUTION,
           "files": {k: files[k] for k in all_files(source.RAW_DIR)}}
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
