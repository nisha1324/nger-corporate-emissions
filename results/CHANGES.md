# Part 2: who is cutting

Data: the Clean Energy Regulator's published NGER corporate tables (see [PROFILE.md](PROFILE.md) for the source and data quality). Based on Clean Energy Regulator material licensed under a Creative Commons Attribution 4.0 licence. Built by `scripts/changes_report.py`; every number below is read from the query results in `sql/`. Scope 1 only (a corporation's own direct emissions); controlling corporations only, not RTC holders.

## The question

Part 1 found that published scope 1 fell **13.0%** from the 2018-19 peak (338.6 Mt) to 2024-25 (294.6 Mt). A total like that can fall for two very different reasons: the companies in it cut their emissions, or the list of companies changed (some fell below the publication threshold, closed, or were bought into another group). The CER says as much: totals change between years with "the number of reporters and facilities that meet the publication threshold". This part follows each corporation from year to year to separate the two, and asks who made the cuts.

## Following a corporation across years

A corporation's row is linked to its rows in other years by its identifier (ABN or ACN), by an ACN that is part of an ABN, and by its cleaned name (`nger/entities.py`). From 2013-14, the first year with identifiers, the table has **4,887 corporation rows**, which resolve to **724 corporations**; 626 of them appear in more than one year. **102 were published under more than one name** (renames, and spelling differences that the cleaned name does not absorb, such as "C S Energy" and "CS Energy") and are followed by their identifier; 6 changed identifier and are followed by their name. 12 rows have no usable identifier (an address, "Not reported", a blank, or one of the 3 below) and are linked by name only.

3 identifiers are deliberately **not** used for linking:

| Year | Corporation | Identifier | Why it is not used | Its number in other years | Number's owner in other years |
| --- | --- | --- | --- | --- | --- |
| 2013-14 | THE UNIVERSITY OF QUEENSLAND | ABN 63842912684 | fails its check digit | 63942912684 |  |
| 2020-21 | FMR INVESTMENTS PTY LIMITED | ACN 110934891 | number used by another company in other years | 009411349 | A.C.N. 110 934 891 PTY LTD (2024-25) |
| 2020-21 | NSW ELECTRICITY NETWORKS OPERATIONS PTY LIMITED | ACN 003179986 | number used by another company in other years | 609169959 | FIGELA PTY LTD (2017-18); FIGELA PTY LTD (2023-24); FIGELA PTY LTD (2024-25) |

The two 2020-21 numbers are each used once by a company that shows a different number in every other year, and belong to another company's name in other years. Following them would merge unrelated companies, so those rows are linked by name instead. As a safeguard, the build stops if any two rows of the same year end up linked into one corporation; none do.

The 12 largest corporations published under more than one name since 2013-14 (all 102 are in `renamed_entities.csv`):

| Latest name | Scope 1 2024-25 (Mt) | Names, with the years each was used |
| --- | ---: | --- |
| C S ENERGY LIMITED | 10.41 | C S Energy Limited (2013-14 to 2024-25); CS Energy Limited (2014-15) |
| WOODSIDE ENERGY GROUP LTD | 8.18 | Woodside Petroleum Ltd. (2013-14 to 2020-21); WOODSIDE ENERGY GROUP LTD (2021-22 to 2024-25) |
| GLENCORE HOLDINGS PTY LIMITED | 5.68 | GHP 104 160 689 PTY LTD (2013-14); Glencore Holdings Pty Limited (2014-15 to 2024-25) |
| GENUITY PTY LTD | 4.35 | OzGen Holdings Australia Pty Ltd (2013-14 to 2021-22); GENUITY PTY LTD (2022-23 to 2024-25) |
| BHP GROUP LIMITED | 3.38 | BHP BILLITON LIMITED (2013-14 to 2017-18); BHP GROUP LIMITED (2018-19 to 2024-25) |
| FORTESCUE LTD | 2.26 | FORTESCUE METALS GROUP LTD (2013-14 to 2022-23); FORTESCUE LTD (2023-24 to 2024-25) |
| APA INFRASTRUCTURE LIMITED | 1.86 | APT PIPELINES LIMITED (2013-14 to 2020-21); APA INFRASTRUCTURE LIMITED (2021-22 to 2024-25) |
| QGC MIDSTREAM INVESTMENTS PTY LTD | 1.86 | Queensland Curtis LNG Pty Ltd (2014-15); QGC MIDSTREAM INVESTMENTS PTY LTD (2015-16 to 2024-25) |
| ADBRI PTY LIMITED | 1.58 | Adelaide Brighton Limited (2013-14 to 2018-19); ADBRI LIMITED (2019-20 to 2022-23); ADBRI PTY LIMITED (2023-24 to 2024-25) |
| SGH LIMITED | 1.19 | SEVEN GROUP HOLDINGS LIMITED (2021-22 to 2022-23); SGH LIMITED (2023-24 to 2024-25) |
| CLEANAWAY WASTE MANAGEMENT LIMITED | 1.08 | TRANSPACIFIC INDUSTRIES GROUP LTD (2013-14); Cleanaway Waste Management Limited (2014-15 to 2024-25) |
| STANMORE RESOURCES LIMITED | 1.03 | STANMORE COAL LIMITED (2016-17 to 2020-21); STANMORE RESOURCES LIMITED (2021-22 to 2024-25) |

A corporation here is a legal entity, not a fixed set of power stations, mines or plants. When it buys or sells a business, its emissions change with it, so a corporation's change can be a purchase or a sale as well as a real cut. The table cannot separate these.

## 2018-19 to 2024-25: where the fall came from

![Bridge from 2018-19 to 2024-25](charts/04_change_bridge.png)

- **273 corporations are in the table in both years.** Between them they changed scope 1 by **-48.9 Mt** (-15.9% of their 2018-19 emissions): -60.7 Mt of cuts and +11.8 Mt of rises. That is **111% of the whole fall**, so the fall is not an artefact of companies dropping out of the table.
- **The list of companies changed a lot, but it nets out.** 125 corporations entered (+36.8 Mt) and 145 left (-31.9 Mt), a net +4.9 Mt. Some of this is the same assets under a new controlling corporation (see below), which the table cannot show directly.
- **Cuts are concentrated; rises are spread out.** 135 of the 273 cut and 138 rose. The 5 biggest cutters made **49.9%** of all cuts and the 10 biggest 69.6%; 6 corporations make half. The biggest single rise was 0.96 Mt (YANCOAL AUSTRALIA LTD).

## Year by year

The same split for each pair of years from 2013-14. In 8 of the 11 pairs, corporations in the table both years cut more than they added, including every pair from 2016-17 to 2017-18 on.

| Years | Change (Mt) | In both years | Their cuts (Mt) | Their rises (Mt) | Their net (Mt) | Entered | Entered (Mt) | Left | Left (Mt) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2013-14 to 14-15 | +16.1 | 378 | -28.6 | +47.4 | +18.8 | 28 | +8.8 | 35 | -11.6 |
| 2014-15 to 15-16 | +7.2 | 367 | -17.9 | +24.6 | +6.8 | 32 | +7.9 | 39 | -7.5 |
| 2015-16 to 16-17 | +7.0 | 373 | -10.4 | +24.9 | +14.5 | 32 | +5.4 | 26 | -12.9 |
| 2016-17 to 17-18 | +0.6 | 379 | -29.5 | +27.4 | -2.1 | 34 | +8.5 | 26 | -5.8 |
| 2017-18 to 18-19 | +1.9 | 382 | -12.9 | +9.3 | -3.6 | 36 | +19.7 | 31 | -14.1 |
| 2018-19 to 19-20 | -10.6 | 382 | -18.7 | +10.3 | -8.3 | 33 | +5.3 | 36 | -7.6 |
| 2019-20 to 20-21 | -13.1 | 385 | -20.0 | +7.4 | -12.6 | 24 | +2.9 | 30 | -3.5 |
| 2020-21 to 21-22 | -7.8 | 377 | -19.0 | +10.7 | -8.3 | 40 | +6.9 | 32 | -6.4 |
| 2021-22 to 22-23 | -4.4 | 361 | -17.6 | +13.3 | -4.3 | 41 | +10.7 | 56 | -10.8 |
| 2022-23 to 23-24 | -4.6 | 365 | -16.9 | +10.8 | -6.1 | 27 | +5.3 | 37 | -3.8 |
| 2023-24 to 24-25 | -3.5 | 365 | -20.2 | +9.1 | -11.1 | 33 | +9.1 | 27 | -1.5 |

## Who cut and who rose

![Biggest cuts and rises](charts/05_movers.png)

The 15 biggest cuts, 2018-19 to 2024-25 (all 273 corporations are in `movers.csv`). "Share of all cuts" is the share of the 60.7 Mt cut by all corporations that cut (for rises, of the 11.8 Mt added by all that rose). Net energy is the table's net energy consumed (energy used minus the energy content of fuels and energy commodities produced, as the CER defines it).

| Corporation (latest name) | 2018-19 (Mt) | 2024-25 (Mt) | Change (Mt) | Change | Share of all cuts / rises | Net energy | Scope 1 per unit of energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AGL ENERGY LIMITED | 42.7 | 30.4 | -12.29 | -28.8% | 20.2% | -30.4% | +2.4% |
| GENUITY PTY LTD (was OZGEN HOLDINGS AUSTRALIA PTY LTD) * | 10.8 | 4.3 | -6.48 | -59.9% | 10.7% | -55.9% | -9.0% |
| C S ENERGY LIMITED * | 15.4 | 10.4 | -5.03 | -32.6% | 8.3% | -31.4% | -1.7% |
| ANGLO AMERICAN AUSTRALIA LIMITED | 6.4 | 3.0 | -3.40 | -52.9% | 5.6% | -30.2% | -32.6% |
| SOUTH32 LIMITED | 6.6 | 3.5 | -3.09 | -47.1% | 5.1% | -15.0% | -37.7% |
| SANTOS LIMITED | 5.8 | 2.8 | -3.05 | -52.4% | 5.0% | -45.5% | -12.6% |
| ENERGYAUSTRALIA HOLDINGS LIMITED | 20.1 | 17.6 | -2.51 | -12.5% | 4.1% | -13.1% | +0.7% |
| LIBERTY PRIMARY METALS AUSTRALIA PTY LTD | 3.8 | 1.4 | -2.40 | -62.7% | 4.0% | -72.2% | +34.0% |
| ORIGIN ENERGY LIMITED | 18.0 | 15.8 | -2.16 | -12.0% | 3.6% | -7.4% | -5.0% |
| STANWELL CORPORATION LIMITED | 18.1 | 16.2 | -1.86 | -10.3% | 3.1% | -12.3% | +2.3% |
| ELECTRICITY GENERATION AND RETAIL CORPORATION | 5.9 | 4.3 | -1.62 | -27.5% | 2.7% | -21.3% | -7.9% |
| NRG VICTORIA I PTY LTD | 7.9 | 6.4 | -1.50 | -19.1% | 2.5% | -17.2% | -2.3% |
| EXXONMOBIL AUSTRALIA PTY LTD | 2.9 | 1.8 | -1.13 | -39.0% | 1.9% | -43.8% | +8.6% |
| WOODSIDE ENERGY GROUP LTD (was WOODSIDE PETROLEUM LTD.) | 9.2 | 8.2 | -1.04 | -11.3% | 1.7% | -10.3% | -1.1% |
| ORICA LIMITED | 1.8 | 0.7 | -1.01 | -57.6% | 1.7% | -0.2% | -57.5% |

The 10 biggest rises:

| Corporation (latest name) | 2018-19 (Mt) | 2024-25 (Mt) | Change (Mt) | Change | Share of all cuts / rises | Net energy | Scope 1 per unit of energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| YANCOAL AUSTRALIA LTD (was YANCOAL AUSTRALIA LIMITED) | 2.2 | 3.2 | +0.96 | +43.9% | 8.1% | +21.8% | +18.2% |
| STANMORE RESOURCES LIMITED (was STANMORE COAL LIMITED) | 0.1 | 1.0 | +0.92 | +835.0% | 7.8% | +863.3% | -2.9% |
| KESTREL COAL GROUP PTY LTD | 0.4 | 1.3 | +0.89 | +237.9% | 7.5% | +1094.6% | -71.7% |
| APA INFRASTRUCTURE LIMITED (was APT PIPELINES LIMITED) * | 1.2 | 1.9 | +0.63 | +51.6% | 5.4% | +32.1% | +14.8% |
| YARA AUSTRALIA PTY LTD | 1.0 | 1.6 | +0.62 | +61.4% | 5.3% | +61.6% | -0.1% |
| NORTHERN STAR RESOURCES LTD | 0.2 | 0.8 | +0.60 | +301.7% | 5.1% | +289.8% | +3.0% |
| FORTESCUE LTD (was FORTESCUE METALS GROUP LTD) | 1.7 | 2.3 | +0.56 | +32.8% | 4.7% | +46.4% | -9.3% |
| CORONADO AUSTRALIA HOLDINGS PTY LTD | 0.6 | 1.1 | +0.53 | +93.9% | 4.5% | +10.8% | +74.9% |
| MINERAL RESOURCES LIMITED | 0.2 | 0.7 | +0.49 | +225.4% | 4.2% | +227.7% | -0.7% |
| WHITEHAVEN COAL LIMITED | 1.5 | 2.0 | +0.44 | +29.2% | 3.7% | +153.1% | -48.9% |

\* **Callide C is in the figures of both GENUITY PTY LTD and C S ENERGY LIMITED, and moved.** Each corporation with operational control of Callide C reports the whole station (Part 1). In 2024-25, the second report of Callide C came from IG POWER HOLDINGS LIMITED, a corporation new to the table, and no longer from GENUITY PTY LTD. So part of GENUITY PTY LTD's cut is the station moving to another corporation's report, not a cut, and any change in Callide C's own emissions is counted twice. APA Infrastructure (then APT Pipelines) shared Daandine in 2018-19 in the same way. Both are sized below, from the CER's power-station tables.

**Most big cuts moved in step with energy use.** For 6 of the 10 biggest cutters, scope 1 per unit of net energy changed by less than 10%: they used less energy, rather than emitting less for the energy they used. For the other 4 (ANGLO AMERICAN AUSTRALIA LIMITED, SOUTH32 LIMITED, SANTOS LIMITED, LIBERTY PRIMARY METALS AUSTRALIA PTY LTD) the ratio moved by more than 10%; the table does not say why.

## Corporations entering and leaving

125 corporations are in the table in 2024-25 but not 2018-19, and 145 the other way round (all in `entries_exits.csv`). A corporation leaves when it falls below the publication threshold, stops operating, or is bought into another group; the table does not say which. Several names on both lists share a brand (ConocoPhillips, Viva Energy), which points to restructures rather than new or closed operations.

Largest entering (scope 1 in 2024-25):

| Corporation | Scope 1 in 2024-25 (Mt) | First listed |
| --- | ---: | ---: |
| SEV.EN GLOBAL INVESTMENTS PTY LTD | 6.11 | 2022-23 |
| IG POWER HOLDINGS LIMITED * | 3.70 | 2024-25 |
| RTA HOLDCO AUSTRALIA 5 PTY LTD | 3.17 | 2021-22 |
| GOLDEN M NSW PTY LTD | 2.84 | 2024-25 |
| CONOCOPHILLIPS AUSTRALIA OPERATIONS PTY LTD | 2.21 | 2019-20 |
| GLNG OPERATIONS PTY LTD | 1.69 | 2023-24 |
| SGH LIMITED | 1.19 | 2010-11 |
| VIVA ENERGY GROUP LIMITED | 1.08 | 2019-20 |

Largest leaving (scope 1 in 2018-19):

| Corporation | Scope 1 in 2018-19 (Mt) | Last listed |
| --- | ---: | ---: |
| DELTA ELECTRICITY PTY LTD | 6.84 | 2021-22 |
| CONOCOPHILLIPS AUSTRALIA GAS HOLDINGS PTY LTD | 4.24 | 2018-19 |
| QUEENSLAND ALUMINA LIMITED | 3.19 | 2020-21 |
| CENTENNIAL COAL COMPANY LIMITED | 2.02 | 2019-20 |
| BORAL LIMITED | 1.51 | 2020-21 |
| VIVA ENERGY AUSTRALIA GROUP PTY LTD | 1.11 | 2018-19 |
| SUEZ AUSTRALIA HOLDING PTY LTD | 0.70 | 2022-23 |
| WASHINGTON H. SOUL PATTINSON AND COMPANY LIMITED | 0.64 | 2022-23 |

## Energy and emissions intensity

Across all published corporations, scope 1 per petajoule of net energy consumed was 88.4 kt in 2018-19 and 85.3 kt in 2024-25 (-3.5%), while net energy fell 9.8%. Over the longer run the ratio is back where it started: 85.1 kt per PJ in 2013-14, a high of 90.8 in 2015-16, and 85.3 in 2024-25. Net energy subtracts the energy a corporation produces, so for a power station it is roughly fuel burned minus electricity produced; the ratio is a rough guide, not an efficiency measure.

| Year | Scope 1 (Mt) | Net energy (PJ) | kt CO2-e per PJ |
| --- | ---: | ---: | ---: |
| 2013-14 | 305.8 | 3,592 | 85.1 |
| 2014-15 | 321.9 | 3,652 | 88.1 |
| 2015-16 | 329.1 | 3,624 | 90.8 |
| 2016-17 | 336.1 | 3,744 | 89.8 |
| 2017-18 | 336.7 | 3,781 | 89.0 |
| 2018-19 | 338.6 | 3,831 | 88.4 |
| 2019-20 | 328.0 | 3,742 | 87.7 |
| 2020-21 | 314.9 | 3,625 | 86.9 |
| 2021-22 | 307.1 | 3,590 | 85.6 |
| 2022-23 | 302.7 | 3,523 | 85.9 |
| 2023-24 | 298.1 | 3,464 | 86.1 |
| 2024-25 | 294.6 | 3,454 | 85.3 |

## Counting each power station once

The CER also publishes, for each year, every designated generation facility (power station) with the corporation that reported it ([`data/raw/generation/`](../data/raw/generation/), 2012-13 to 2024-25). A station that two corporations both report in full is listed twice there, with identical figures, so the double counting can be measured rather than read from the notes. The rule (`sql/station_double_counts.sql`): the same station name in the same year, under more than one corporation, with identical electricity, scope 1 and scope 2. It is only counted twice in the corporate table if both corporations are in that year's table. Another 33 station-years list one name under two corporations with *different* figures (all in `split_stations.csv`), for example Bayswater and Liddell in 2014-15 under AGL Energy and Macquarie Generation. That pattern fits a change of control during the year, where each corporation reports its own months, or a generic name ("Facility"); nothing is counted twice there.

![Coverage as published and counted once](charts/06_coverage_counted_once.png)

- **Two stations, 17 station-years.** Callide C is counted twice in 12 of the 13 years (every year except 2015-16), and Daandine in 2016-17 to 2020-21. The most in one year was 5.9 Mt in 2018-19, 1.7% of that year's published scope 1.
- **The corporate table's notes are close, but not exact.** Daandine was also counted twice in 2016-17, a year with no note in the corporate table (the power-station table has one). In 2021-22 Daandine is also listed under CLARKE ENERGY (AUSTRALIA) PTY. LTD., but that corporation is not in 2021-22's corporate table: its total (11,323 t of scope 1 + scope 2) is under the 50 kt publication threshold, so nothing is counted twice that year, although the corporate table's note names it. In 2015-16 Callide C is listed under CS Energy only, and OzGen's corporate total (5.5 Mt) is about half what it reported in the years either side (10.3 Mt in each), so that year the station is counted once.
- **This explains the coverage over 100% in Part 1.** As published, the table adds up to 98.5% to 100.5% of the CER's stated national scope 1, over 100% in 6 of 11 years. Counting each station once, it is 98.2% to 98.9% every year, never over 100%. That is consistent with the national total counting each station once.
- **The fall, counted once.** 2018-19 is still the peak. Scope 1 fell from 332.7 Mt to 290.9 Mt, **-41.8 Mt (-12.6%)**, against -44.0 Mt (-13.0%) as published, because 5.9 Mt was counted twice in 2018-19 and 3.7 Mt in 2024-25.
- **Same conclusion: the fall is not a change in who reports.** Without the two stations, corporations in both years changed by -40.9 Mt (-52.8 Mt of cuts, +11.9 Mt of rises); the two stations, counted once, by -2.2 Mt; corporations entering (+33.1 Mt) and leaving (-31.8 Mt) net to +1.3 Mt. Corporations in both years and the two stations together make -43.1 Mt, 103% of the fall.
- **Genuity's cut is mostly Callide C leaving its report.** As published, GENUITY PTY LTD changed by -6.48 Mt; without Callide C, by -0.70 Mt, so 89% of its apparent cut is the station's second report moving to IG POWER HOLDINGS LIMITED. It drops from 2nd to 21st among cutters. Callide C itself, counted once, changed by -2.08 Mt.
- **Cuts stay concentrated.** Counting each station once, the 5 biggest cutters (AGL ENERGY LIMITED, ANGLO AMERICAN AUSTRALIA LIMITED, SOUTH32 LIMITED, SANTOS LIMITED, C S ENERGY LIMITED) made 46.9% of all cuts (49.9% as published) and 6 corporations make half.

Each year, as published and counted once:

| Year | Published scope 1 (Mt) | Counted twice (Mt) | Each station once (Mt) | Stations counted twice | Share of CER total, published | Share of CER total, once |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| 2012-13 | 308.8 | 4.13 | 304.6 | Callide C |  |  |
| 2013-14 | 305.8 | 2.89 | 302.9 | Callide C |  |  |
| 2014-15 | 321.9 | 4.96 | 316.9 | Callide C | 100.1% | 98.6% |
| 2015-16 | 329.1 | 0.00 | 329.1 | none | 98.7% | 98.7% |
| 2016-17 | 336.1 | 5.02 | 331.0 | Callide C, Daandine | 100.2% | 98.7% |
| 2017-18 | 336.7 | 5.35 | 331.3 | Callide C, Daandine | 100.4% | 98.8% |
| 2018-19 | 338.6 | 5.87 | 332.7 | Callide C, Daandine | 100.3% | 98.6% |
| 2019-20 | 328.0 | 5.21 | 322.8 | Callide C, Daandine | 100.5% | 98.9% |
| 2020-21 | 314.9 | 4.61 | 310.3 | Callide C, Daandine | 100.2% | 98.7% |
| 2021-22 | 307.1 | 2.25 | 304.9 | Callide C | 99.3% | 98.5% |
| 2022-23 | 302.7 | 0.92 | 301.8 | Callide C | 98.8% | 98.5% |
| 2023-24 | 298.1 | 0.68 | 297.5 | Callide C | 98.5% | 98.3% |
| 2024-25 | 294.6 | 3.70 | 290.9 | Callide C | 99.5% | 98.2% |

The two stations in 2018-19 and 2024-25, counted once:

| Station | 2018-19, counted once (Mt) | Reported by (2018-19) | 2024-25, counted once (Mt) | Reported by (2024-25) | Change (Mt) |
| --- | ---: | --- | ---: | --- | ---: |
| Callide C Power Station | 5.78 | C S Energy Limited and OzGen Holdings Australia Pty Ltd | 3.70 | C S ENERGY LIMITED and IG POWER HOLDINGS LIMITED | -2.08 |
| Daandine Power Station | 0.09 | APT Pipelines Limited and Clarke Energy (Australia) Pty Ltd | 0.00 | APA INFRASTRUCTURE LIMITED | -0.09 |

The corporations whose change includes them:

| Corporation (latest name) | Change as published (Mt) | Of which shared stations, 2018-19 -> 2024-25 (Mt) | Change without them (Mt) | Rank among cutters, without them |
| --- | ---: | ---: | ---: | ---: |
| GENUITY PTY LTD | -6.48 | 5.78 -> 0.00 | -0.70 | 21 |
| C S ENERGY LIMITED | -5.03 | 5.78 -> 3.70 | -2.95 | 5 |
| APA INFRASTRUCTURE LIMITED | +0.63 | 0.09 -> 0.00 | +0.72 |  |

All of these are in `double_counted.csv`, `dedup_by_year.csv`, `period_stations.csv` and `dedup_period.csv`; `movers.csv` and `entries_exits.csv` carry each corporation's shared-station part.

## What it means for the business

- **The fall is not a change in who reports.** A bank, investor or sustainability team can read the 13% fall since 2018-19 as change at companies that are still reporting (-48.9 Mt as published). Counting each double-counted power station once, the fall is -41.8 Mt, and companies entering and leaving the table net to only +1.3 Mt.
- **A handful of companies made it.** 6 corporations made half of all cuts, led by AGL ENERGY LIMITED (-12.3 Mt). A portfolio's progress depends on whether it holds those few, not on the average company: 138 of 273 continuing corporations emitted more in 2024-25 than in 2018-19.
- **Mostly less energy used, not cleaner energy use.** 6 of the 10 biggest cuts came with a similar fall in energy use, and across all corporations emissions per unit of energy fell only 3.5% against a 9.8% fall in energy. An investor should ask whether a company's cut comes from lower output or from cleaner processes: the first can reverse if output rises.
- **Check before crediting a company.** A corporation's change can include buying, selling or re-reporting assets. Engagement and lending teams should ask which facilities explain a company's change before treating it as a reduction: 89% of Genuity's apparent cut is Callide C moving to another corporation's report.
- **De-duplicate jointly run assets before adding companies up.** Adding corporations' published figures counts Callide C twice: up to 5.9 Mt a year here. That is small against the national total (1.7% at most), but a portfolio or supply-chain footprint that holds both reporting corporations counts the whole station twice.

## Limits

- Linking by name can miss a corporation that changed both its name and its identifier in the same year, and could join two companies that used the same name in different years. The 6 corporations joined across a change of identifier were checked by hand.
- Purchases, sales and restructures are inside a corporation's change and in the entering/leaving figures; the corporate table cannot separate them. Changes to the NGER measurement rules between years are also inside the figures.
- Double counting is measured here only for power stations, from the CER's power-station tables. A jointly run mine or plant reported in full by two corporations would not be found. Stations are matched by name and identical figures, and reporters to the corporate table by name in the same year. Reporters of stations listed twice that are not in that year's corporate table: OAKEY 1 ASSET COMPANY PTY LTD and OAKEY 1 NEW HOLDCO PTY LTD (2020-21, Oakey 1 Solar Farm, no scope 1); CLARKE ENERGY (AUSTRALIA) PTY. LTD. (2021-22, Daandine Power Station, 11,323 t, under the threshold). Every other one was matched.
- Net energy for energy producers subtracts what they produce, so emissions per unit of net energy is only a rough guide to efficiency.
