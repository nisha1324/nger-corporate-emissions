"""Where the data comes from: the Clean Energy Regulator's published NGER corporate tables.

Each reporting year (July to June) the Clean Energy Regulator (CER) publishes, by 28 February,
the scope 1 and scope 2 emissions and the energy use of every controlling corporation above the
publication threshold, plus a small table for reporting transfer certificate (RTC) holders.
This module pins the 34 CSV files used (17 years x 2 tables) by URL and SHA-256, for Part 2
the 13 yearly tables of designated generation facilities (power stations, 2012-13 to 2024-25),
and for Part 3 the Safeguard Mechanism baselines and emissions tables (2023-24 and 2024-25).

Licence: CC BY 4.0 (https://cer.gov.au/about-us/our-policies/copyright). The files are small
(~600 KB, ~0.9 MB and ~95 KB in total) and are committed in data/raw/ with that attribution.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REFERENCE_DIR = ROOT / "data" / "reference"
SG_LINKS_CSV = REFERENCE_DIR / "safeguard_facility_links.csv"   # hand-checked Safeguard facility renames
SG_EMITTER_LINKS_CSV = REFERENCE_DIR / "safeguard_emitter_links.csv"  # responsible emitter -> corporation
MANIFEST_PATH = ROOT / "data" / "SNAPSHOT.json"
DB_PATH = ROOT / "data" / "nger.duckdb"

BASE_URL = "https://cer.gov.au"
YEAR_PAGE = BASE_URL + "/markets/reports-and-data/nger-reporting-data-and-registers/corporate-emissions-and-energy-data-{year}"
LICENCE = "CC BY 4.0"
ATTRIBUTION = "Based on Clean Energy Regulator material licensed under a Creative Commons Attribution 4.0 licence."

# (table, reporting year, document path on cer.gov.au, SHA-256, bytes)
# table: "corp" = controlling corporations, "rtc" = reporting transfer certificate holders
_SPECS = [
    ("corp", "2008-09", "/document/greenhouse-and-energy-information-2008-09", "f04aeefb9c6eb4efe23bcd798b32b3752bb300c66bea6b1fedfd4a2708f709c3", 14195),
    ("rtc", "2008-09", "/document/reporting-transfer-certificate-holders-2008-09", "5d3ba36af7b820c77f82839e74db7f033c018877131bea7b1a235fec3c3ccb01", 268),
    ("corp", "2009-10", "/document/greenhouse-and-energy-information-2009-10", "c31e000575042d222f65b65d2d09b1af5944258e668ca9f9235d23ba6601deef", 17811),
    ("rtc", "2009-10", "/document/reporting-transfer-certificate-holders-2009-10", "b2aa0ec0c62339cabae758986a09ca89a40318dfb5108134b668395c4b25768d", 390),
    ("corp", "2010-11", "/document/greenhouse-and-energy-information-2010-11", "5f005de06d063bad4f2349241e531ba046cd25847298bb0fa5efe506280040ff", 25130),
    ("rtc", "2010-11", "/document/reporting-transfer-certificate-holders-2010-11", "d864629f4e7baa065c440a89af2016d83f35459e15f46258c874751faf180a86", 930),
    ("corp", "2011-12", "/document/greenhouse-and-energy-information-2011-12", "7c45c879f3d08624ac15058d5ee5ded164193f368e5509937de62f3ae4e4abb6", 29485),
    ("rtc", "2011-12", "/document/reporting-transfer-certificate-holders-2011-12-csv", "478adec51da4d6f962dc44eefcbcac02045e312d7e939a81833805c0450c8afe", 1066),
    ("corp", "2012-13", "/document/greenhouse-and-energy-information-registered-corporation-2012-13", "7ffca9b7ab792f996edfcd7a3d48b0dc7e8d09ccdbc6c52f1f73ffb190875698", 28323),
    ("rtc", "2012-13", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2012-13", "5c0be045a65faa2891cedf495c9c2845dcd012ee294264e94488363659af1c13", 328),
    ("corp", "2013-14", "/document/greenhouse-and-energy-information-registered-corporation-2013-14", "791ef3897e96e4ce1c82e030f18b35125f07fce43b5893e1eda75b6615724e76", 33456),
    ("rtc", "2013-14", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2013-14", "496bda6a83fa1c5c81bb405d1f331fa0e60cbd83eac3176a7fb0d91a3a598059", 757),
    ("corp", "2014-15", "/document/greenhouse-and-energy-information-registered-corporation-2014-15", "e6a03032e35765885111d24bfffadf1f97afd3ab73cf4b4044522012e3e94eaa", 33405),
    ("rtc", "2014-15", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2014-15", "27ee12eefb70a8b7854e3b9cf961fe2a03ff970d18314709751b842901cc6425", 460),
    ("corp", "2015-16", "/document/greenhouse-and-energy-information-registered-corporation-2015-160-csv", "2a707eec90f9859f1ce0c45d1f3e6b1b65b4ef68497d48319bc07da4af09bfe5", 29711),
    ("rtc", "2015-16", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2015-16", "5342808b73f76c178dc5a31090d302d1ea7e40258f48ae3a65b564d5c99622ba", 2116),
    ("corp", "2016-17", "/document/greenhouse-and-energy-information-registered-corporation-2016-17", "55a33c22ce170e1e49dba5ca024267e2974e9f5cd5b8a9d454bb14b2aaf590f9", 31161),
    ("rtc", "2016-17", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2016-17", "cd0f65c7021bef8bcdeac97af377313c12f6d4b0a8e062b5f450a2c2f1b728e6", 542),
    ("corp", "2017-18", "/document/greenhouse-and-energy-information-registered-corporation-2017-18", "47ca46135c5690a4d2f181fc871949d7924a81d19f0aaac523822d45dccdc8ea", 34378),
    ("rtc", "2017-18", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2017-18", "9069311f11c7262a4219785bbea45cccc0d4d4b12010f8e0f23236af084bbafb", 569),
    ("corp", "2018-19", "/document/greenhouse-and-energy-information-registered-corporation-2018-19-0", "1eb8f18941fa9b1b4ec046c3b2640414ab4970b7f4fc7f0acdec4832fde62aa0", 34518),
    ("rtc", "2018-19", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holders-2018-19-0", "9bcb59ab2661c0df463ac190d4dff7423a6d992b71e3a335af2163c3bf0ef0ff", 466),
    ("corp", "2019-20", "/document/greenhouse-and-energy-information-registered-corporation-2019-20", "fcf5099713e3e9cfb907e83dcecfbbcc4963251a3c65a6956934636f2bb4636e", 34505),
    ("rtc", "2019-20", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2019-20-0", "1cfd4293296561c5a93194bcf8c1cd4b5926e7d086e956687a52d69817dfb5e1", 466),
    ("corp", "2020-21", "/document/greenhouse-and-energy-information-registered-corporation-2020-21", "d75c23391809bf9727f60dd924cd5e98f74692476be85575d3131f62edc0392b", 34015),
    ("rtc", "2020-21", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2020-21-0", "0ee0c50522b01b903de9f3f101a34b280f66b0e781f69c63bf71badaacf50d8e", 405),
    ("corp", "2021-22", "/document/greenhouse-and-energy-information-registered-corporation-2021-22-0", "9d9c152ff16e1d63545931efc4fafcba88fc815423f958c88c3c2e1e84634e05", 34020),
    ("rtc", "2021-22", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2021-22", "bcb2c9ec363ee7692fc09e3bf745ed697fba47859209a08c67f9196326199998", 406),
    ("corp", "2022-23", "/document/greenhouse-and-energy-information-registered-corporation-2022-23-0", "ad475ad911901b9c14d414b796c03ac62468a4db814e43b17ac3ede0ac9d694f", 31894),
    ("rtc", "2022-23", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2022-23-0", "95a37fff871bc43e985e10b4acdf9694ec2501e4612a1b141c5b129da4ab3243", 334),
    ("corp", "2023-24", "/document/greenhouse-and-energy-information-registered-corporation-2023-24-0", "f59f0f7c4240d0aa581cfce61619c24972b04b88238b28615f7a45dad1b2c7bf", 31177),
    ("rtc", "2023-24", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2023-24-0", "e3b209503fb0035c132ff777f93d20a9c453ded16f5ca60e78a1ac3b42763950", 335),
    ("corp", "2024-25", "/document/greenhouse-and-energy-information-registered-corporation-2024-25-0", "9f55b15d52985271207b5378434f6bf424fee166e62d82e79ed9564f3b06da11", 31535),
    ("rtc", "2024-25", "/document/greenhouse-and-energy-information-reporting-transfer-certificate-holder-2024-25-0", "2e091ef8ac62d1b2d3b9f838113722179ac32452a8df127413633515d3d920db", 391),
]

FILES: dict[str, dict] = {
    f"{table}_{year}": {"table": table, "year": year, "url": BASE_URL + path,
                        "page": YEAR_PAGE.format(year=year), "sha256": sha, "bytes": size}
    for table, year, path, sha, size in _SPECS
}
YEARS: list[str] = sorted({spec["year"] for spec in FILES.values()})
LATEST_YEAR = YEARS[-1]


# Designated generation facilities (power stations), one file per year from 2012-13 (Part 2).
# Each row is one power station as reported by one controlling corporation, so a station that two
# corporations both report in full appears twice. CSV every year except 2019-20 (published as xlsx only).
GEN_DIR = RAW_DIR / "generation"
GEN_PAGE = BASE_URL + "/markets/reports-and-data/nger-reporting-data-and-registers/electricity-sector-emissions-and-generation-data-{year}"
# (reporting year, format, document path on cer.gov.au, SHA-256, bytes)
_GEN_SPECS = [
    ("2012-13", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2012-13", "9b23f75bc348e2079eb9544e22a0b2e69a231110a0bff919325ba3267a73c9e4", 33836),
    ("2013-14", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2013-14", "921e46305a2a5bc4e6e99429c11525277d1c4c6ee22f25b6b70f80f604135aa6", 37100),
    ("2014-15", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2014-15", "8c72cf790bbd2a1a508b45681ec14f8198f1fb69e25fc3106cced5bf7cac22e4", 48908),
    ("2015-16", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2015-16", "034cae414e99e4c41ff07b06c29a940a2d19b94a32daff9cb93b9ac11c9e36fa", 54360),
    ("2016-17", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2016-17", "94a027bcc9bca12589764c1c29cd3f7dacbebdae24aee08fb08676fd0161a065", 58868),
    ("2017-18", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2017-18", "e6897f77bcce8087677d3b936d2ec5eb428d018626e82906e9f8818197dcea6e", 61745),
    ("2018-19", "csv", "/document/greenhouse-and-energy-information-designated-generation-facilities-2018-19", "714664ebb7d2164ed63faea2a658ddef952302ea78cfd57b86b4ebf97d76726f", 69532),
    ("2019-20", "xlsx", "/document/greenhouse-and-energy-information-designated-generation-facility-2019-20-0", "d4304b1b9020325c0b2bf53ba7ebb8a2c68812c266abfaea85bcb24588b9a35e", 86463),
    ("2020-21", "csv", "/document/greenhouse-and-energy-information-designated-generation-facility-2020-21-0", "56af8bab8fbcc5765f6a6c11661c5ea0b3fc1b9241f71d4745200a4fd878bdc3", 77549),
    ("2021-22", "csv", "/document/greenhouse-and-energy-information-designated-generation-facility-2021-22", "19ae5d7f01993d4c4b68b5455b8d737adcec53693ebdbb392041e1199f1c951b", 81841),
    ("2022-23", "csv", "/document/greenhouse-and-energy-information-designated-generation-facility-2022-23-0", "ca227741d06bbc9af1ecab43849cff042a65e5cc41d987e8f5e61accd76e0f32", 81653),
    ("2023-24", "csv", "/document/greenhouse-and-energy-information-designated-generation-facility-2023-24-0", "42b9f21e2274d187d01bfe9edf95113a0df47aab5e6dfefcb6c08b6800df0acb", 90014),
    ("2024-25", "csv", "/document/greenhouse-and-energy-information-designated-generation-facility-2024-25-0", "cf29fbdbc46a802fe1c925b31aa0c4ad5b747af429c54f259f96745b9a73a648", 94807),
]
GEN_FILES: dict[str, dict] = {
    f"gen_{year}": {"table": "gen", "year": year, "format": fmt, "url": BASE_URL + path,
                    "page": GEN_PAGE.format(year=year), "sha256": sha, "bytes": size}
    for year, fmt, path, sha, size in _GEN_SPECS
}


# Safeguard Mechanism baselines and emissions tables, one per year since the 2023 reform (Part 3).
# One row per Safeguard facility: its responsible emitter, state, industry (ANZSIC), baseline,
# covered emissions, units issued and surrendered, and net position against the baseline.
SAFEGUARD_DIR = RAW_DIR / "safeguard"
SG_PAGE = BASE_URL + "/markets/reports-and-data/safeguard-data/{year}-baselines-and-emissions-data"
# (reporting year, document path on cer.gov.au, SHA-256, bytes)
_SG_SPECS = [
    ("2023-24", "/document/2023-24-baselines-and-emissions-table", "a28706ce02c98c216d2182d70287f641a125e171c4276f156581575868d09a2b", 48724),
    ("2024-25", "/document/baselines-and-emissions-table-2024-25", "f5614b28ab73ecb7cc0983d780b3fb997170a26c3ab80f781ed37783d1b6df21", 48243),
]
SG_FILES: dict[str, dict] = {
    f"safeguard_{year}": {"table": "safeguard", "year": year, "format": "csv", "url": BASE_URL + path,
                          "page": SG_PAGE.format(year=year), "sha256": sha, "bytes": size}
    for year, path, sha, size in _SG_SPECS
}


def raw_path(name: str, raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / f"{name}.csv"


def gen_path(name: str, gen_dir: Path = GEN_DIR) -> Path:
    return gen_dir / f"{name}.{GEN_FILES[name]['format']}"


def sg_path(name: str, sg_dir: Path = SAFEGUARD_DIR) -> Path:
    return sg_dir / f"{name}.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def year_start(year: str) -> int:
    """'2024-25' -> 2024 (the calendar year the reporting year starts in, 1 July)."""
    return int(year[:4])
