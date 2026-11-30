# Part 1: source, snapshot and data profile

Data: the Clean Energy Regulator's published NGER corporate tables, 2008-09 to 2024-25 (17 reporting years, July to June), 6,756 rows in 34 CSV files. Based on Clean Energy Regulator material licensed under a Creative Commons Attribution 4.0 licence. Built by `scripts/profile_report.py`; every number below is read from the query results in `sql/`.

## What the table is, and what it is not

- One row per **controlling corporation** (the top company of a corporate group) that reported above the CER's publication threshold (50 kt CO2-e of scope 1 + scope 2), plus a small separate table for **reporting transfer certificate (RTC) holders**, which report particular facilities on another company's behalf.
- **Scope 1** is a corporation's own direct emissions (burning fuel, processes, fugitive gas). **Scope 2** is emissions from the electricity it buys, which were emitted at a power station that is itself very likely in the table as scope 1. So this project never adds the two across corporations: national totals use scope 1, and scope 2 is read as a buyer-side view.
- There is no industry or state column in these tables. Sector views come from the facility-level Safeguard data in Part 3.

## Year by year

| Year | Corporations | Scope 1 (Mt) | Scope 2 (Mt) | RTC holders | RTC scope 1 (Mt) | Energy (PJ) | Energy measure (header) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2008-09 | 233 | 345.0 | 93.2 | 2 | 0.51 | 6,086 | total energy consumption |
| 2009-10 | 295 | 341.9 | 95.1 | 4 | 0.82 | 7,605 | total energy consumption |
| 2010-11 | 420 | 342.5 | 101.6 | 9 | 0.99 | 8,740 | total energy consumption |
| 2011-12 | 422 | 338.0 | 98.1 | 12 | 2.06 | 8,218 | energy consumed |
| 2012-13 | 410 | 308.8 | 90.9 | 5 | 0.49 | 3,611 | energy consumed |
| 2013-14 | 413 | 305.8 | 88.2 | 6 | 0.41 | 3,592 | net energy consumed |
| 2014-15 | 406 | 321.9 | 86.9 | 6 | 0.48 | 3,652 | net energy consumed |
| 2015-16 | 399 | 329.1 | 86.6 | 6 | 0.53 | 3,624 | net energy consumed |
| 2016-17 | 405 | 336.1 | 82.6 | 6 | 0.56 | 3,744 | net energy consumed |
| 2017-18 | 413 | 336.7 | 83.2 | 5 | 0.59 | 3,781 | net energy consumed |
| 2018-19 | 418 | 338.6 | 84.7 | 5 | 0.53 | 3,831 | net energy consumed |
| 2019-20 | 415 | 328.0 | 82.7 | 5 | 0.55 | 3,742 | net energy consumed |
| 2020-21 | 409 | 314.9 | 81.2 | 4 | 0.61 | 3,625 | net energy consumed |
| 2021-22 | 417 | 307.1 | 80.4 | 4 | 0.56 | 3,590 | net energy consumed |
| 2022-23 | 402 | 302.7 | 71.7 | 3 | 0.47 | 3,523 | net energy consumed |
| 2023-24 | 392 | 298.1 | 70.2 | 3 | 0.47 | 3,464 | net energy consumed |
| 2024-25 | 398 | 294.6 | 68.8 | 4 | 0.43 | 3,454 | net energy consumed |

- **Published scope 1 was 294.6 Mt in 2024-25.** It was highest in 2008-09 (345.0 Mt), lowest in 2013-14 (305.8 Mt), rose to 338.6 Mt in 2018-19, and has fallen every year since: -13.0% from 2018-19 to 2024-25.
- **Scope 2 has fallen faster:** -18.8% over the same years, from 84.7 Mt to 68.8 Mt.
- **The number of corporations is not stable at the start:** 233 in 2008-09, 295 in 2009-10 and 420 in 2010-11, then 392 to 422 a year. Comparisons across years in later parts use the same corporations in both years, not these totals.
- **The energy column changes meaning.** Its header says "total energy consumption" up to 2010-11, "energy consumed" in 2011-12 and 2012-13, and "net energy consumed" from 2013-14. The total drops from 8,218 PJ to 3,611 PJ between 2011-12 and 2012-13 while scope 1 falls 8.6%, so energy is only compared from 2013-14 on.
- **RTC holders are small:** at most 2.06 Mt of scope 1 in any year.

## Does the published table add up to the national total?

From 2014-15, each year's highlights page states the total that all corporations reported (`data/reference/cer_national_totals.csv`, fetched by `scripts/fetch_national_totals.py`). The published tables (corporations + RTC holders) add up to:

| Year | Table scope 1 | CER scope 1 | Covered % | Table scope 2 | CER scope 2 | Covered %  | Table energy (PJ) | CER energy (PJ) | Covered %   |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2014-15 | 322.4 | 322.0 | 100.1 | 87.0 | 91.0 | 95.6 | 3,659 | 4,041 | 90.6 |
| 2015-16 | 329.6 | 334.0 | 98.7 | 86.7 | 90.0 | 96.3 | 3,631 | 3,956 | 91.8 |
| 2016-17 | 336.6 | 336.0 | 100.2 | 82.7 | 86.0 | 96.2 | 3,768 | 3,887 | 96.9 |
| 2017-18 | 337.3 | 336.0 | 100.4 | 83.3 | 86.0 | 96.8 | 3,788 | 3,882 | 97.6 |
| 2018-19 | 339.1 | 338.0 | 100.3 | 84.8 | 88.0 | 96.4 | 3,837 | 3,931 | 97.6 |
| 2019-20 | 328.5 | 327.0 | 100.5 | 82.8 | 86.0 | 96.3 | 3,748 | 3,834 | 97.8 |
| 2020-21 | 315.5 | 315.0 | 100.2 | 81.3 | 84.0 | 96.7 | 3,631 | 3,724 | 97.5 |
| 2021-22 | 307.7 | 310.0 | 99.3 | 80.5 | 84.0 | 95.9 | 3,595 | 3,699 | 97.2 |
| 2022-23 | 303.2 | 307.0 | 98.8 | 71.8 | 75.0 | 95.7 | 3,528 | 3,658 | 96.5 |
| 2023-24 | 298.6 | 303.0 | 98.5 | 70.3 | 74.0 | 95.0 | 3,469 | 3,595 | 96.5 |
| 2024-25 | 295.1 | 296.6 | 99.5 | 68.9 | 73.0 | 94.4 | 3,459 | 3,580 | 96.6 |

- **Scope 1: 98.5% to 100.5% of the stated total every year**, so for direct emissions the published table is, in effect, the national NGER total. Small gaps either way are expected: the stated totals are rounded (to whole Mt before 2024-25) and stated at first publication, and the CER republishes tables after compliance work.
- **Scope 2: 94.4% to 96.8%.** What the table leaves out is a bigger share of scope 2 than of scope 1, so scope 2 totals here are a slight undercount.
- Energy coverage is lowest in 2014-15 (90.6%); that year's highlights page notes its net energy total was revised down (from 5,422 PJ) in September 2016.

## Who emits it (2024-25)

| # | Corporation (as published) | Scope 1 (Mt) | Scope 2 (Mt) | Net energy (PJ) | Share of scope 1 % | Cumulative % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | AGL ENERGY LIMITED | 30.44 | 0.25 | 233.8 | 10.3 | 10.3 |
| 2 | ENERGYAUSTRALIA HOLDINGS LIMITED | 17.58 | 0.25 | 141.7 | 6.0 | 16.3 |
| 3 | STANWELL CORPORATION LIMITED | 16.23 | 0.05 | 117.4 | 5.5 | 21.8 |
| 4 | ORIGIN ENERGY LIMITED | 15.80 | 2.25 | 139.6 | 5.4 | 27.2 |
| 5 | CHEVRON AUSTRALIA HOLDINGS PTY LTD | 13.07 | 0.00 | 149.0 | 4.4 | 31.6 |
| 6 | PIONEER SAIL HOLDINGS PTY LIMITED | 10.46 | 0.01 | 84.5 | 3.5 | 35.2 |
| 7 | C S ENERGY LIMITED | 10.41 | 0.08 | 73.8 | 3.5 | 38.7 |
| 8 | WOODSIDE ENERGY GROUP LTD | 8.18 | 0.01 | 128.5 | 2.8 | 41.5 |
| 9 | RIO TINTO LIMITED | 7.41 | 6.94 | 145.1 | 2.5 | 44.0 |
| 10 | NRG VICTORIA I PTY LTD | 6.37 | 0.05 | 48.6 | 2.2 | 46.1 |
| 11 | INPEX HOLDINGS AUSTRALIA PTY LTD | 6.26 | 0.00 | 69.1 | 2.1 | 48.3 |
| 12 | BLUESCOPE STEEL LIMITED | 6.22 | 0.79 | 73.7 | 2.1 | 50.4 |
| 13 | SEV.EN GLOBAL INVESTMENTS PTY LTD | 6.11 | 0.07 | 42.0 | 2.1 | 52.5 |
| 14 | GLENCORE HOLDINGS PTY LIMITED | 5.68 | 1.30 | 58.0 | 1.9 | 54.4 |
| 15 | ALCOA AUSTRALIAN HOLDINGS PTY LTD | 5.31 | 3.26 | 108.1 | 1.8 | 56.2 |

- **The top 10 emit 46.1% of published scope 1, the top 20 63.1%.** Half of it comes from 12 corporations and 80% from 42, out of 398. The top-10 share has stayed between 43.9% and 51.0% in every year since 2008-09.

| Size (scope 1 + 2) | Corporations | % of corporations | Scope 1 (Mt) | % of scope 1 | Scope 2 (Mt) | % of scope 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 50-100 kt | 139 | 34.9 | 5.6 | 1.9 | 4.3 | 6.2 |
| 100-250 kt | 118 | 29.6 | 10.7 | 3.6 | 7.6 | 11.0 |
| 250 kt-1 Mt | 78 | 19.6 | 25.3 | 8.6 | 17.4 | 25.2 |
| 1-5 Mt | 47 | 11.8 | 86.4 | 29.3 | 18.9 | 27.5 |
| 5 Mt or more | 16 | 4.0 | 166.6 | 56.5 | 20.7 | 30.0 |

| Emissions mix | Corporations | Scope 1 (Mt) | % of scope 1 | Scope 2 (Mt) | % of scope 2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scope 1 only (no scope 2) | 6 | 2.3 | 0.8 | 0.0 | 0.0 |
| Mostly scope 1 | 240 | 284.1 | 96.4 | 30.0 | 43.6 |
| Mostly scope 2 | 152 | 8.3 | 2.8 | 38.8 | 56.4 |

- **152 of 398 corporations emit more through the electricity they buy than directly.** They account for 2.8% of scope 1 but 56.4% of scope 2. For them the main lever is how their electricity is made and bought, not their own plant.

![Emissions by year](charts/01_emissions_by_year.png)

![Largest emitters](charts/02_top_emitters.png)

![Concentration](charts/03_concentration.png)

## Identifiers

From 2013-14 the table has an identifier column ("ABN", later "Identifying details"). It mostly holds 11-digit ABNs, but also 9-digit ACNs (company numbers), some with their leading zeros lost ("5620860" in 2016-17 is "005 620 860" in later years), foreign addresses for one UK-registered company, "Not reported", "-" and blanks. Each ABN and ACN is checked against its check digit.

| Year | Corporations | ABN | ACN | No usable identifier | Failing check digit |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2013-14 | 413 | 408 | 2 | 3 | 1 |
| 2014-15 | 406 | 405 | 0 | 1 | 0 |
| 2015-16 | 399 | 398 | 0 | 1 | 0 |
| 2016-17 | 405 | 402 | 3 | 0 | 0 |
| 2017-18 | 413 | 409 | 4 | 0 | 0 |
| 2018-19 | 418 | 415 | 3 | 0 | 0 |
| 2019-20 | 415 | 410 | 5 | 0 | 0 |
| 2020-21 | 409 | 406 | 3 | 0 | 0 |
| 2021-22 | 417 | 412 | 4 | 1 | 0 |
| 2022-23 | 402 | 395 | 6 | 1 | 0 |
| 2023-24 | 392 | 385 | 6 | 1 | 0 |
| 2024-25 | 398 | 390 | 7 | 1 | 0 |

- 1 identifier fails its check digit: THE UNIVERSITY OF QUEENSLAND in 2013-14 (63842912684); its other years give 63942912684, which passes and differs by 1 digit, so it looks like a typo.
- 104 identifiers appear under more than one name across years. Most are renames or changes of company type (Caltex Australia to Ampol, Adelaide Brighton to Adbri, "Limited" to "Pty Ltd"), which is why later parts follow corporations by identifier and not by name. A few look like errors in the file and are handled in Part 2.

## Data-quality checks

8 of 9 tested checks pass; the rest are counts for information.

| # | Check | Found | Expected | Status |
| ---: | --- | ---: | ---: | --- |
| 1 | Files read (17 years x 2 tables) | 34 | 34 | pass |
| 2 | Corporation rows (all years) | 6,667 |  | info |
| 3 | RTC holder rows (all years) | 89 |  | info |
| 4 | Same name twice in one year and table | 0 | 0 | pass |
| 5 | Same identifier twice in one year and table | 0 | 0 | pass |
| 6 | Negative emissions or energy values | 0 | 0 | pass |
| 7 | 2011-12: published "Scope 1+2" differs from scope 1 + scope 2 by more than 1 t | 0 | 0 | pass |
| 8 | 2011-12: published "Scope 1+2" differs by exactly 1 t (rounding) | 113 |  | info |
| 9 | Corporations listed with no figures (withheld or no report) | 2 |  | info |
| 10 | Reported rows with a blank figure (left missing, never read as 0) | 6 |  | info |
| 11 | Corporations with scope 1 + scope 2 under the 50 kt publication threshold | 0 | 0 | pass |
| 12 | Identifiers (ABN or ACN) failing their check digit | 1 | 0 | note |
| 13 | Corporation rows from 2013-14 with no usable identifier | 9 |  | info |
| 14 | Identifiers that appear under more than one name across years | 104 |  | info |
| 15 | Rows whose note says a facility is also reported by another corporation | 33 |  | info |
| 16 | Footnote markers removed from names (e.g. "Boral Limited2") | 11 |  | info |
| 17 | Names containing an undecodable character | 0 | 0 | pass |
| 18 | Years whose corporation table mixes energy measures | 0 | 0 | pass |
| 19 | Files that are not UTF-8 (decoded as Windows-1252) | 5 |  | info |
| 20 | Table footnotes set aside (not data rows) | 1 |  | info |

What the notes and counts are:

- **Listed with no figures (check 9):** Knauf Australia Pty Ltd, 2012-13 (data withheld under section 25 of the NGER Act); REDBANK ENERGY LIMITED, 2013-14 (the CER received no report). They are kept as rows with missing values.
- **Blank figures (check 10):** Boral Limited 2008-09 (energy); Boral Limited 2009-10 (energy); Boral Limited 2010-11 (energy); Lafarge Australia Pty Ltd 2010-11 (scope 1, scope 2, energy); Rio Tinto Shipping (Asia) Pte Limited 2014-15 (scope 2); Rio Tinto Shipping (Asia) Pte Limited 2015-16 (scope 2). Blanks stay missing; they are never read as zero.
- **The same power station in two corporations (check 15):** Callide C Power Station, noted in 11 of the 12 years 2013-14 to 2024-25 (not 2015-16); Daandine Power Station, noted in every year from 2017-18 to 2021-22. A 2012-13 note on the same two corporations as Callide C does not name the station. The notes say each corporation includes the station's full data (no single operator was nominated), so the table counts it twice. Part 2 measures how much that adds. In 2021-22 only APA INFRASTRUCTURE LIMITED's row carries the note; CLARKE ENERGY (AUSTRALIA) PTY. LTD., also named in it, is not in that year's table.
- **Check 12** is the 1 identifier above. **Check 8:** in 2011-12 the file has its own "Scope 1+2" column; it matches scope 1 + scope 2 to within 1 tonne on every row (113 differ by exactly 1 t, which is rounding).

1 check marked "note": #12.
