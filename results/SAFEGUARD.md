# Part 3: sectors and the Safeguard Mechanism

The Safeguard Mechanism covers every Australian facility that emits more than 100,000 t CO2-e of covered scope 1 a year: mines, gas plants, smelters, refineries, airlines and rail freight. Each has a **baseline**, a limit that generally falls by 4.9% a year since the 2023 reform. A facility above its baseline must surrender carbon units for the difference: Australian carbon credit units (**ACCUs**) or Safeguard Mechanism credit units (**SMCs**). A facility below it can be issued SMCs for the headroom and sell or bank them. Grid-connected power stations share one sector-wide baseline (198 Mt) instead; the CER says their total stayed under it in 2024-25, so their emissions were not covered emissions.

Data: the CER's *Baselines and emissions table* for 2023-24 and 2024-25 (CC BY 4.0), one row per facility with its responsible emitter, state and industry (ANZSIC). Industries are grouped into 9 broad sectors by ANZSIC code (`nger/safeguard.py`, `SECTORS`); the ANZSIC detail is in `safeguard_industries.csv`.

## Summary

- **The parse matches the CER.** 14 of the 17 scheme totals the CER states (facilities, covered and net emissions, baselines, units surrendered and issued) match the table within rounding. The CER's "total excess" cannot be rebuilt exactly from the table (section 1).
- **Baselines are falling 3 times as fast as emissions.** From 2023-24 to 2024-25, covered emissions fell 2.3% (136.0 Mt to 132.8 Mt) and baselines 7.3% (136.1 Mt to 126.2 Mt). Before carbon units, the scheme went from +0.21 Mt against its baselines to +7.43 Mt.
- **Most facilities are above their baseline, and the shortfall is growing.** 149 of 208 facilities (72%) were above their baseline in 2024-25, with a shortfall of 14.42 Mt, up 58% from 9.11 Mt. Headroom below baselines fell from 8.90 Mt to 6.99 Mt.
- **Coal mining is the pressure point.** It is 49% of the 2024-25 shortfall (7.09 Mt) and 66% of the scheme's net gap. Its covered emissions rose 0.7% while its baselines fell 11.2%; 62% of its covered emissions are methane. Of the 9 facilities whose shortfall was at least as large as their whole baseline, 6 are coal mines. At the mines in the scheme both years, covered emissions rose 4.5% (1.32 Mt).
- **Most of the fall in covered emissions is facilities leaving the scheme, not cuts.** The 195 facilities in the scheme both years changed their covered emissions by -0.51 Mt (-0.4%). The 24 that left took 4.49 Mt out of the total (13 of them by falling below the 100,000 t threshold) and the 12 that entered added 1.85 Mt: a net 2.64 Mt of the 3.15 Mt fall (section 5).
- **The gap is widening because baselines fall, not because emissions rise.** Of the +7.22 Mt change in the scheme's position against its baselines, +6.39 Mt (89%) is baselines falling at the same facilities; their emissions on the baseline measure changed by +0.04 Mt. 21 facilities went from below their baseline to above it, 14 the other way.
- **Queensland carries 40% of the shortfall** (5.82 Mt) with 28% of covered emissions; coal mining is its biggest sector. Western Australia has the most covered emissions (35%) (section 6).
- **Ten corporations hold 44% of the scheme's covered emissions.** Linking each facility's responsible emitter to the corporations of Parts 1 and 2 covers 92% of 2024-25's covered emissions. The 10 biggest corporations have 44% of covered emissions, and the 10 with the biggest shortfalls 48% of the shortfall. Of the 20 biggest corporate emitters, the 11 with under 5% of their scope 1 at Safeguard facilities are all electricity generators, whose grid-connected power stations come under the sector-wide baseline; 8 have 80% or more (section 7).
- **Oil and gas extraction is the biggest emitter but roughly in balance.** 41.5 Mt covered in 2024-25; the shortfall of facilities above their baselines (2.59 Mt) and the headroom of those below (2.68 Mt) almost cancel out.
- **Offsets do most of the work.** ACCUs were 81% of the 13.4 million units surrendered in 2024-25 (85% in 2023-24). SMCs issued (6.7 million) were well above SMCs surrendered (2.6 million), which the CER reads as emitters banking them for later years.
- **The Safeguard covers 45% of the corporate table's scope 1.** 132.8 Mt of covered emissions against 294.6 Mt of scope 1 from controlling corporations (Part 1). The rest includes grid-connected power stations and facilities under the 100,000 t threshold.

## 1. Checking the parse against the CER's stated totals

The CER's *2024-25 Safeguard Mechanism data insights* states scheme totals for both years, "correct as at 1 April 2026". Facility counts must match exactly; tonnes and units within the CER's rounding (0.05).

| Year | Figure | CER states | This table | Matches |
| --- | --- | ---: | ---: | --- |
| 2023-24 | Baselines (Mt) | 136.1 | 136.07 | yes |
| 2023-24 | Covered emissions (Mt) | 136.0 | 135.96 | yes |
| 2023-24 | Facilities covered | 219 | 219 | yes |
| 2023-24 | Net emissions (Mt) | 127.3 | 127.28 | yes |
| 2023-24 | SMCs issued (million) | 8.3 | 8.30 | yes |
| 2023-24 | Total excess over baselines (Mt) | 9.2 | 9.11 | **no** |
| 2024-25 | ACCUs surrendered (million) | 10.8 | 10.83 | yes |
| 2024-25 | Baselines (Mt) | 126.2 | 126.17 | yes |
| 2024-25 | Covered emissions (Mt) | 132.8 | 132.81 | yes |
| 2024-25 | Facilities covered | 208 | 208 | yes |
| 2024-25 | Facilities above baseline | 141 | 149 | **no** |
| 2024-25 | Facilities surrendering units | 139 | 139 | yes |
| 2024-25 | Net emissions (Mt) | 120.3 | 120.30 | yes |
| 2024-25 | SMCs issued (million) | 6.7 | 6.70 | yes |
| 2024-25 | SMCs surrendered (million) | 2.6 | 2.58 | yes |
| 2024-25 | Total excess over baselines (Mt) | 13.7 | 14.42 | **no** |
| 2024-25 | Units surrendered (million) | 13.4 | 13.41 | yes |

Two things were needed to match. A facility that changed hands during the year has one row per responsible emitter (Blackwater and Daunia mines in 2023-24, Telfer in 2024-25) and is counted once. And the "eligible facilities under 58B" (12 in 2023-24, 19 in 2024-25), below the threshold but in the table because they can earn SMCs, are left out of the totals, as the CER says it does.

The CER's "total excess" and its count of facilities above baseline do not match. This report measures a facility's position before carbon units as covered emissions plus ACCUs issued to it, minus its baseline. The table's net emissions and net position follow from that exactly on every row (tested). On that measure, 14.42 Mt and 149 facilities in 2024-25 against the CER's 13.7 Mt and 141. Leaving out the 9 facilities on a multi-year monitoring period, whose position is assessed over several years, gives 13.70 Mt and 142, but the same rule takes 2023-24 further from the CER's figure (8.20 Mt against 9.2 Mt). The CER does not publish how it calculates these, so the report uses the measure above and does not quote the CER's.

## 2. The scheme in two years

|  | 2023-24 | 2024-25 |
| --- | ---: | ---: |
| Facilities in the scheme | 219 | 208 |
| Covered emissions (Mt) | 135.96 | 132.81 |
| ACCUs issued to facilities, added back (million) | 0.33 | 0.91 |
| Baselines (Mt) | 136.07 | 126.17 |
| Emissions minus baselines, before units (Mt) | +0.21 | +7.43 |
| Facilities above baseline | 147 | 149 |
| Their shortfall (Mt) | 9.11 | 14.42 |
| Headroom of facilities below baseline (Mt) | 8.90 | 6.99 |
| ACCUs surrendered (million, incl. deemed) | 7.61 | 10.83 |
| SMCs surrendered (million) | 1.39 | 2.58 |
| ACCU share of units surrendered | 84.6% | 80.8% |
| SMCs issued (million) | 8.30 | 6.70 |
| Facilities still above baseline after units | 11 | 11 |
| Their remaining excess (Mt) | 0.73 | 1.04 |
| Facilities on a multi-year monitoring period | 18 | 9 |

Baselines fell faster than emissions, so the scheme as a whole moved from almost exactly at its baselines in 2023-24 to 7.43 Mt above them in 2024-25. Facilities met their shortfalls mostly by surrendering units; 11 were still above their baseline when the table was published (1.04 Mt). Each is either on a multi-year monitoring period, which is settled over the whole period, or noted as in an "excess emissions situation" (still above its baseline at the 1 April compliance deadline).

## 3. Sectors

### 2024-25

| Sector | Facilities | Covered (Mt) | Methane | Before units (Mt) | Baselines (Mt) | Net (Mt) | Above baseline | Shortfall (Mt) | Headroom (Mt) | ACCUs surr. (m) | SMCs surr. (m) | SMCs issued (m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oil and gas extraction | 27 | 41.45 | 4% | 41.45 | 41.54 | -0.09 | 15 (56%) | 2.59 | 2.68 | 1.94 | 0.65 | 2.69 |
| Coal mining | 66 | 31.69 | 62% | 31.69 | 26.78 | +4.91 | 51 (77%) | 7.09 | 2.18 | 5.05 | 1.35 | 2.18 |
| Metals manufacturing | 18 | 22.55 | 0% | 22.55 | 21.62 | +0.93 | 13 (72%) | 1.40 | 0.47 | 0.89 | 0.21 | 0.47 |
| Metal ore mining | 49 | 11.68 | 0% | 11.68 | 10.56 | +1.13 | 42 (86%) | 1.89 | 0.76 | 1.56 | 0.30 | 0.59 |
| Transport | 14 | 10.71 | 1% | 10.73 | 10.16 | +0.56 | 10 (71%) | 0.65 | 0.09 | 0.64 | 0.01 | 0.07 |
| Fuels, chemicals and fertiliser | 11 | 6.12 | 0% | 6.72 | 6.60 | +0.12 | 7 (64%) | 0.49 | 0.37 | 0.46 | 0.04 | 0.30 |
| Cement, lime, glass and minerals | 8 | 5.21 | 0% | 5.21 | 5.23 | -0.02 | 4 (50%) | 0.16 | 0.18 | 0.14 | 0.02 | 0.18 |
| Electricity, gas, water and waste | 11 | 2.55 | 45% | 2.82 | 2.87 | -0.05 | 6 (55%) | 0.11 | 0.16 | 0.11 | 0.00 | 0.13 |
| Food, paper and other manufacturing | 4 | 0.85 | 7% | 0.77 | 0.82 | -0.05 | 1 (33%) | 0.04 | 0.09 | 0.04 | 0.00 | 0.09 |

Methane = share of covered emissions. Before units = covered emissions plus ACCUs issued to the facility, for facilities with a baseline (the one facility with no baseline yet, 0.10 Mt, is in food, paper and other manufacturing). Net = before units minus baselines. Shortfall and headroom are the sums over the facilities above and below their baselines; a sector can be net below its baselines and still have a large shortfall to meet, because one facility's headroom does not offset another's shortfall unless SMCs change hands.

![Shortfall and headroom by sector](charts/08_safeguard_sector_gap.png)

### Change from 2023-24 to 2024-25

| Sector | Facilities | Covered 2023-24 (Mt) | Covered 2024-25 (Mt) | Covered change | Baselines 2023-24 (Mt) | Baselines 2024-25 (Mt) | Baseline change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oil and gas extraction | 27 -> 27 | 42.58 | 41.45 | -2.7% | 44.23 | 41.54 | -6.1% |
| Coal mining | 67 -> 66 | 31.46 | 31.69 | +0.7% | 30.14 | 26.78 | -11.2% |
| Metals manufacturing | 20 -> 18 | 23.56 | 22.55 | -4.3% | 23.01 | 21.62 | -6.0% |
| Metal ore mining | 52 -> 49 | 12.14 | 11.68 | -3.8% | 11.64 | 10.56 | -9.3% |
| Transport | 14 -> 14 | 10.52 | 10.71 | +1.8% | 10.32 | 10.16 | -1.5% |
| Fuels, chemicals and fertiliser | 13 -> 11 | 6.44 | 6.12 | -5.0% | 6.71 | 6.60 | -1.7% |
| Cement, lime, glass and minerals | 9 -> 8 | 5.64 | 5.21 | -7.6% | 5.78 | 5.23 | -9.4% |
| Electricity, gas, water and waste | 13 -> 11 | 2.72 | 2.55 | -6.2% | 3.29 | 2.87 | -12.8% |
| Food, paper and other manufacturing | 4 -> 4 | 0.90 | 0.85 | -5.8% | 0.96 | 0.82 | -14.3% |

![Change in emissions and baselines by sector](charts/07_safeguard_sector_change.png)

These are each year's facilities, so a facility joining or leaving the scheme counts as a change. Section 5 separates the two.

## 4. The 15 biggest shortfalls, 2024-25

| Facility | Responsible emitter | Sector | State | Covered (Mt) | Baseline (Mt) | Shortfall (Mt) | Shortfall / baseline | Still above after units (Mt) |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| North West Shelf Project | Woodside Energy Ltd. | Oil and gas extraction | WA | 5.750 | 4.829 | 0.921 | 19% | 0 |
| Moranbah North Mine | ANGLO COAL (MORANBAH NORTH MANAGEMENT) PTY LIMITED | Coal mining | QLD | 1.407 | 0.646 | 0.761 | 118% | 0 |
| Curragh Mine (MYMP) | CORONADO AUSTRALIA HOLDINGS PTY LTD | Coal mining | QLD | 1.093 | 0.535 | 0.558 | 104% | 0.558 |
| Kestrel Mine | Kestrel Coal Group Pty Ltd | Coal mining | QLD | 1.263 | 0.708 | 0.555 | 78% | 0 |
| Ashton Coal Mine (Underground) | ASHTON COAL OPERATIONS PTY LIMITED | Coal mining | NSW | 0.683 | 0.194 | 0.489 | 252% | 0 |
| Gorgon Operations | CHEVRON AUSTRALIA PTY LTD | Oil and gas extraction | WA | 9.022 | 8.543 | 0.478 | 6% | 0 |
| Goonyella Broadmeadow Mine | BM Alliance Coal Operations Pty Limited | Coal mining | QLD | 1.359 | 0.890 | 0.469 | 53% | 0 |
| Liberty Primary Steel Whyalla Steelworks | ONESTEEL MANUFACTURING PTY LIMITED | Metals manufacturing | SA | 1.288 | 0.839 | 0.449 | 54% | 0.251 |
| Centurion Coal Mine | Centurion Coal Mining Pty Ltd | Coal mining | QLD | 0.591 | 0.161 | 0.430 | 268% | 0 |
| Queensland Alumina Limited Refinery | QUEENSLAND ALUMINA LIMITED | Metals manufacturing | QLD | 3.170 | 2.814 | 0.356 | 13% | 0 |
| Gippsland Basin facility | ESSO AUSTRALIA RESOURCES PTY LTD | Oil and gas extraction | VIC | 1.634 | 1.329 | 0.305 | 23% | 0 |
| Warkworth Mine | Warkworth Mining Ltd | Coal mining | NSW | 1.065 | 0.763 | 0.302 | 40% | 0 |
| Olive Downs Complex | PEMBROKE RESOURCES NOMINEE PTY LTD | Coal mining | QLD | 0.393 | 0.100 | 0.293 | 293% | 0 |
| DEN01 | Dendrobium Coal Pty Ltd | Coal mining | NSW | 0.478 | 0.199 | 0.279 | 140% | 0 |
| Carborough Downs Coal Mine | FITZROY (CQ) PTY LTD | Coal mining | QLD | 0.794 | 0.531 | 0.263 | 50% | 0 |

The shortfall is spread out: the 10 biggest are 38% of the total, across 149 facilities above their baselines. 9 facilities had a shortfall at least as large as their baseline, 6 in coal mining, 2 in metal ore mining, 1 in oil and gas extraction.

## 5. The same facilities in both years

Section 3 compares each year's facilities. Here each facility is followed from 2023-24 to 2024-25, so a sector's change splits into what happened at the same facilities and what came from facilities entering or leaving the scheme.

**Following facilities.** Most keep their name. 3 names differ only in punctuation (an en dash for a hyphen) and are matched on letters and digits. 10 more facility names are linked by hand in [`data/reference/safeguard_facility_links.csv`](../data/reference/safeguard_facility_links.csv), each with its reason: names changed after a sale (Blackwater and Daunia, which moved from BMA to Whitehaven), a misspelling ("Collinsvile"), a company name used as the facility name (Kestrel), Rio Tinto's Gudai-Darri mine listed under its former name Koodaideri (source in the file), and Fisherman's Landing, reported as two facilities in 2024-25 and followed as one. Every linked name is in `safeguard_site_links.csv`; every facility and its change is in `safeguard_sites.csv`.

Not linked: Chain Valley Colliery (2023-24) and Vales Point Power Station (2024-25). Possibly the same coal-mining facility under a new name (both industry 060, NSW, 589 kt and 563 kt, Delta companies), but the responsible emitters differ (Delta Electricity Pty Ltd; Delta Power & Energy Pty Ltd) and no source was found that says they are the same facility, so they are counted as one leaving and one entering.

### Covered emissions

|  | Facilities | Mt |
| --- | ---: | ---: |
| Covered emissions, 2023-24 |  | 135.96 |
| Change at facilities in the scheme both years | 195 | -0.51 |
| Entered: new to the table | 10 | +1.60 |
| Entered: rose above the 100,000 t threshold | 2 | +0.25 |
| Left: not in the latest table | 11 | -1.53 |
| Left: fell below the threshold (58B eligible facility) | 13 | -2.96 |
| Covered emissions, 2024-25 |  | 132.81 |

The facilities in the scheme both years cut covered emissions by only 0.4% (89 cut, 106 rose). Most of the fall in the scheme total comes from facilities leaving (-4.49 Mt, against +1.85 Mt from facilities entering). 13 of those leaving fell below the 100,000 t threshold and stayed in the table as 58B eligible facilities. They had 2.96 Mt of covered emissions in 2023-24 and 0.70 Mt in 2024-25, so their emissions did fall, by 2.27 Mt. The biggest were Grosvenor Mine, Darwin LNG Plant and Qenos Altona Manufacturing; the table does not say why. The other 11 are not in the 2024-25 table at all (the biggest, Chain Valley Colliery, 0.59 Mt).

### Position against baselines

|  | Mt |
| --- | ---: |
| Emissions minus baselines, 2023-24 | +0.21 |
| Baselines fell at the same facilities | +6.39 |
| Emissions change at the same facilities (covered + ACCUs issued) | +0.04 |
| Facilities that left the scheme | +0.60 |
| Facilities that entered the scheme | +0.19 |
| Emissions minus baselines, 2024-25 | +7.43 |

![What widened the gap against baselines](charts/09_safeguard_gap_bridge.png)

Almost all of the widening is baselines falling at facilities that were there both years. Their covered emissions fell 0.51 Mt, but ACCUs issued to them for abatement at the facility rose from 0.33 million to 0.88 million, and the scheme adds those back (abatement credited as ACCUs is not also a cut against the baseline). On that measure their emissions changed by +0.04 Mt. Facilities that left had been net below their baselines, so their exit removed 0.60 Mt of net headroom from the total (the most: Grosvenor Mine, 0.62 Mt).

### By sector

| Sector | Same facilities | Their covered change | Cut / rose | Entered (Mt) | Left (Mt) | Gap from baselines (Mt) | Gap from emissions (Mt) | Crossed above / below |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oil and gas extraction | 26 | -1.00 Mt (-2.4%) | 12 / 14 | +0.11 | -0.24 | +2.69 | -1.00 | 4 / 2 |
| Coal mining | 62 | +1.32 Mt (+4.5%) | 25 / 37 | +0.91 | -2.00 | +1.55 | +1.32 | 6 / 4 |
| Metals manufacturing | 17 | -0.74 Mt (-3.2%) | 11 / 6 | +0.11 | -0.38 | +1.14 | -0.74 | 3 / 0 |
| Metal ore mining | 47 | -0.01 Mt (-0.0%) | 21 / 26 | +0.25 | -0.70 | +0.68 | -0.01 | 2 / 2 |
| Transport | 12 | +0.18 Mt (+1.7%) | 5 / 7 | +0.24 | -0.22 | +0.15 | +0.17 | 1 / 1 |
| Fuels, chemicals and fertiliser | 11 | -0.10 Mt (-1.6%) | 5 / 6 | +0.00 | -0.23 | -0.20 | +0.50 | 2 / 2 |
| Cement, lime, glass and minerals | 7 | -0.21 Mt (-3.8%) | 5 / 2 | +0.00 | -0.22 | +0.34 | -0.24 | 2 / 2 |
| Electricity, gas, water and waste | 10 | +0.10 Mt (+4.5%) | 4 / 6 | +0.13 | -0.41 | -0.01 | +0.11 | 1 / 1 |
| Food, paper and other manufacturing | 3 | -0.05 Mt (-6.8%) | 1 / 2 | +0.10 | -0.10 | +0.04 | -0.05 | 0 / 0 |

Coal mining had the biggest rise at the same facilities: +1.32 Mt (+4.5%), masked in section 3 by the mines that left (-2.00 Mt). The only other sectors whose same facilities rose were transport (+0.18 Mt) and electricity, gas, water and waste (+0.10 Mt). Oil and gas extraction cut 1.00 Mt (-2.4%) at the same facilities, less than its baselines fell (2.69 Mt). Gap columns: the change in emissions minus baselines at the same facilities, split into the part from baselines changing and the part from emissions (covered + ACCUs issued) changing; positive widens the gap. Baselines at the same facilities rose slightly in 2 sectors (fuels, chemicals and fertiliser; electricity, gas, water and waste). Crossed above / below: facilities that moved from below their baseline to above it, and back.

## 6. States and territories, 2024-25

| State | Facilities | Covered (Mt) | Share | Methane | Net (Mt) | Above baseline | Shortfall (Mt) | Share of shortfall | Shortfall 2023-24 (Mt) | Headroom (Mt) | Biggest sector |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| WA | 72 | 46.78 | 35% | 2% | +1.47 | 56 (78%) | 3.98 | 28% | 2.39 | 2.51 | Oil and gas extraction (51%) |
| QLD | 66 | 36.81 | 28% | 31% | +3.19 | 48 (74%) | 5.82 | 40% | 3.36 | 2.64 | Coal mining (50%) |
| NSW | 33 | 22.66 | 17% | 41% | +1.91 | 20 (61%) | 2.75 | 19% | 2.06 | 0.84 | Coal mining (59%) |
| National | 4 | 8.22 | 6% | 0% | +0.35 | 3 (75%) | 0.41 | 3% | 0.14 | 0.05 | Transport (100%) |
| NT | 7 | 7.29 | 6% | 2% | +0.22 | 6 (86%) | 0.28 | 2% | 0.25 | 0.07 | Oil and gas extraction (90%) |
| VIC | 13 | 4.92 | 4% | 18% | +0.48 | 9 (69%) | 0.54 | 4% | 0.51 | 0.06 | Oil and gas extraction (38%) |
| SA | 6 | 3.95 | 3% | 2% | -0.35 | 2 (33%) | 0.45 | 3% | 0.36 | 0.80 | Metals manufacturing (43%) |
| TAS | 6 | 2.02 | 2% | 0% | +0.15 | 4 (67%) | 0.17 | 1% | 0.04 | 0.01 | Cement, lime, glass and minerals (54%) |
| QLD; SA | 1 | 0.14 | 0% | 16% | +0.02 | 1 (100%) | 0.02 | 0% | 0.00 | 0.00 | Transport (100%) |

Queensland has 40% of the shortfall with 28% of covered emissions: its shortfall went from 3.36 Mt to 5.82 Mt, and coal mining is 50% of its covered emissions. Western Australia has the most covered emissions (35%), mostly oil and gas extraction. The biggest fall in headroom was in New South Wales, from 2.03 Mt to 0.84 Mt. "National" is how the table lists transport facilities that run across states (airlines, rail freight); a facility listed in two states is its own row.

## 7. The corporations behind the facilities

The Safeguard table names each facility's *responsible emitter*, the company with operational control, often an operating subsidiary ("Hamersley Iron Pty. Limited"). Parts 1 and 2 follow *controlling corporations*, the top Australian company of each group ("RIO TINTO LIMITED"). Neither table carries the other's identifier, so each year's responsible emitters are linked to that year's corporate table (`nger/owners.py`) by the same name, or by a hand-checked link in [`data/reference/safeguard_emitter_links.csv`](../data/reference/safeguard_emitter_links.csv) with its evidence: the group's name in the emitter's or facility's name, or a published ownership source (annual reports, ASX announcements, company sites). Links are made per year, because ownership changes: Appin and Dendrobium (Illawarra Metallurgical Coal) are South32's in 2023-24 and Golden M NSW's in 2024-25. No link is made from matching figures alone.

Every link is checked against the corporate table. Covered emissions are part of scope 1, so a corporation's linked covered emissions should not be more than the scope 1 it published; a hand link that puts a corporation more than 1% over stops the build. Corporation-years over their scope 1: QGC MIDSTREAM INVESTMENTS PTY LTD in 2023-24; ONESTEEL MANUFACTURING PTY LIMITED in 2024-25. The likely reasons are a facility whose control changed during the year, so that part of its year is in another corporation's total, or a report resubmitted between the two tables' publication dates. Neither table says which.

| Year | Linked by | Responsible emitters | Facility rows | Covered (Mt) | Share of covered |
| --- | --- | ---: | ---: | ---: | ---: |
| 2023-24 | Same name | 38 | 56 | 28.51 | 21.0% |
| 2023-24 | Hand-checked: group name | 38 | 58 | 65.33 | 48.1% |
| 2023-24 | Hand-checked: published ownership | 46 | 54 | 31.68 | 23.3% |
| 2023-24 | Not linked | 51 | 53 | 10.44 | 7.7% |
| 2024-25 | Same name | 37 | 50 | 28.12 | 21.2% |
| 2024-25 | Hand-checked: group name | 36 | 53 | 62.31 | 46.9% |
| 2024-25 | Hand-checked: published ownership | 46 | 54 | 31.86 | 24.0% |
| 2024-25 | Not linked | 51 | 52 | 10.51 | 7.9% |

### The 10 corporations with the most covered emissions, 2024-25

| Corporation | Facilities | Covered (Mt) | Share of its scope 1 | Methane | Shortfall (Mt) | Headroom (Mt) | Net (Mt) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CHEVRON AUSTRALIA HOLDINGS PTY LTD | 2 | 13.04 | 100% | 4% | 0.48 | 0.00 | +0.47 |
| WOODSIDE ENERGY GROUP LTD | 5 | 8.18 | 100% | 2% | 1.11 | 0.00 | +1.11 |
| INPEX HOLDINGS AUSTRALIA PTY LTD | 1 | 6.25 | 100% | 2% | 0.00 | 0.07 | -0.07 |
| RIO TINTO LIMITED | 15 | 6.13 | 83% | 0% | 0.81 | 0.45 | +0.36 |
| BLUESCOPE STEEL LIMITED | 1 | 6.06 | 97% | 0% | 0.00 | 0.29 | -0.29 |
| GLENCORE HOLDINGS PTY LIMITED | 11 | 4.70 | 83% | 42% | 0.63 | 0.43 | +0.20 |
| QANTAS AIRWAYS LIMITED | 1 | 4.62 | 100% | 0% | 0.22 | 0.00 | +0.22 |
| SOUTH32 LIMITED | 2 | 3.34 | 96% | 0% | 0.15 | 0.00 | +0.15 |
| ALCOA AUSTRALIAN HOLDINGS PTY LTD | 4 | 3.31 | 62% | 0% | 0.17 | 0.17 | -0.00 |
| RTA HOLDCO AUSTRALIA 5 PTY LTD | 1 | 3.17 | 100% | 0% | 0.36 | 0.00 | +0.36 |

79 corporations have Safeguard facilities in 2024-25. Grouped by corporation, the Safeguard is more concentrated than by facility: the 10 biggest corporations have 44% of covered emissions, and the 10 with the biggest shortfalls have 48% of the shortfall (the 10 biggest facilities: 38%, section 4). All shares are of the whole scheme, including facilities not linked to a corporation. The biggest shortfall is WOODSIDE ENERGY GROUP LTD's (1.11 Mt). 6 corporations had a facility above its baseline but were at or below their baselines across all their facilities: on paper, the headroom of their other facilities would cover it, if those facilities earn SMCs for it. Net = shortfall minus headroom, before carbon units.

### How much of the biggest emitters' scope 1 faces a Safeguard baseline, 2024-25

![Share of the biggest corporations' scope 1 at Safeguard facilities](charts/10_safeguard_corp_exposure.png)

| Rank | Corporation | Scope 1 (Mt) | At Safeguard facilities (Mt) | Share | Facilities | At power stations |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | AGL ENERGY LIMITED | 30.44 | 0.00 | 0% | 0 | 100% |
| 2 | ENERGYAUSTRALIA HOLDINGS LIMITED | 17.58 | 0.00 | 0% | 0 | 100% |
| 3 | STANWELL CORPORATION LIMITED | 16.23 | 0.00 | 0% | 0 | 100% |
| 4 | ORIGIN ENERGY LIMITED | 15.80 | 0.56 | 4% | 2 | 95% |
| 5 | CHEVRON AUSTRALIA HOLDINGS PTY LTD | 13.07 | 13.04 | 100% | 2 | 0% |
| 6 | PIONEER SAIL HOLDINGS PTY LIMITED | 10.46 | 0.00 | 0% | 0 | 100% |
| 7 | C S ENERGY LIMITED | 10.41 | 0.00 | 0% | 0 | 100% |
| 8 | WOODSIDE ENERGY GROUP LTD | 8.18 | 8.18 | 100% | 5 | 0% |
| 9 | RIO TINTO LIMITED | 7.41 | 6.13 | 83% | 15 | 13% |
| 10 | NRG VICTORIA I PTY LTD | 6.37 | 0.00 | 0% | 0 | 100% |
| 11 | INPEX HOLDINGS AUSTRALIA PTY LTD | 6.25 | 6.25 | 100% | 1 | 0% |
| 12 | BLUESCOPE STEEL LIMITED | 6.22 | 6.06 | 97% | 1 | 0% |
| 13 | SEV.EN GLOBAL INVESTMENTS PTY LTD | 6.11 | 0.00 | 0% | 0 | 100% |
| 14 | GLENCORE HOLDINGS PTY LIMITED | 5.68 | 4.70 | 83% | 11 | 4% |
| 15 | ALCOA AUSTRALIAN HOLDINGS PTY LTD | 5.31 | 3.31 | 62% | 4 | 38% |
| 16 | QANTAS AIRWAYS LIMITED | 4.62 | 4.62 | 100% | 1 | 0% |
| 17 | GENUITY PTY LTD | 4.35 | 0.00 | 0% | 0 | 99% |
| 18 | ELECTRICITY GENERATION AND RETAIL CORPORATION | 4.28 | 0.00 | 0% | 0 | 100% |
| 19 | IG POWER HOLDINGS LIMITED | 3.70 | 0.00 | 0% | 0 | 100% |
| 20 | SOUTH32 LIMITED | 3.48 | 3.34 | 96% | 2 | 0% |

Of the 20 corporations with the most scope 1, 11 have under 5% of it at Safeguard facilities and 8 have 80% or more. Together 30% of their 185.9 Mt is at Safeguard facilities. All 11 with under 5% report 95% or more of their scope 1 at power stations (the CER's power-station table, Part 2): electricity generators, whose grid-connected stations come under the sector-wide baseline, not facility baselines. The 8 with 80% or more are CHEVRON AUSTRALIA HOLDINGS, WOODSIDE ENERGY GROUP, RIO TINTO, INPEX HOLDINGS AUSTRALIA, BLUESCOPE STEEL, GLENCORE HOLDINGS, QANTAS AIRWAYS and SOUTH32. Across the corporate table, the linked facilities hold 42% of all corporations' scope 1 in 2024-25.

The corporations are as the corporate table publishes them, and it lists some groups under more than one controlling corporation: Rio Tinto's Queensland Alumina and Tomago stakes are reported by RTA Holdco Australia 5 and Pechiney Consolidated Australia, both wholly-owned Rio Tinto companies, not by Rio Tinto Limited.

### Not linked, 2024-25

51 responsible emitters (10.51 Mt covered) are not linked. The largest: HV OPERATIONS PTY LTD (0.67 Mt); Centurion Coal Mining Pty Ltd (0.59 Mt); Delta Power & Energy Pty Ltd (0.56 Mt); Shoalhaven Starches Pty Ltd (0.40 Mt); THIESS PTY LTD (0.32 Mt). Two are left unlinked on purpose. Hunter Valley Operations (HV Operations) is a joint venture of Yancoal (51%) and Glencore (49%) under its own management, and neither table shows which partner reports it. Delta's colliery (Chain Valley in 2023-24, listed as "Vales Point Power Station" in 2024-25) belongs to Sev.en Global Investments, but Sev.en's published scope 1 is within 0.02 Mt of its Vales Point power station's alone in both years, which leaves no room for the colliery's 0.56-0.59 Mt. The rest are mostly mid-sized mines and plants owned by a group whose name they do not carry, each of which would need its own ownership source. All are listed in `safeguard_unlinked.csv`.

## What it means for the business

- **Compliance costs are set to rise for most Safeguard facilities, not a few.** Baselines keep falling each year, 72% of facilities are already above their baseline, and the shortfall grew 58% in one year. A lender or investor should treat Safeguard units as a growing operating cost and ask each borrower how much of its baseline it will cover with its own cuts.
- **A facility with flat emissions falls further behind every year.** At the 195 facilities in the scheme both years, emissions on the baseline measure were flat (+0.04 Mt) while their baselines fell 6.39 Mt. Judging a borrower or holding by whether its emissions are falling is not enough; the question is whether they fall faster than its baseline.
- **Read a falling total with care.** Most of the fall in covered emissions came from facilities leaving the scheme, not from facilities that stayed. For a portfolio or a sector, the same-facility change is the measure of progress.
- **Coal mining has the widest gap between its emissions and its limits.** For a coal-exposed portfolio, the questions are each mine's shortfall as a share of its baseline and whether its methane (62% of the sector's covered emissions) can be captured; for 6 mines the shortfall is at least as large as the baseline itself.
- **The credit market is lopsided.** Most units surrendered are ACCUs, while SMCs issued outrun SMCs surrendered. Facilities below their baselines (oil and gas extraction was issued the most) earn SMCs that, on the CER's reading, are mostly banked rather than sold, so facilities with a shortfall depend on the ACCU market and its prices.
- **Queensland is where the cost concentrates.** It has 40% of the shortfall from 28% of covered emissions, so regional lenders, suppliers and the state budget are more exposed to Safeguard costs there than the state's share of emissions suggests.
- **Engage at group level, and judge a group by its net position.** 10 corporations hold 44% of covered emissions, and the 10 with the biggest shortfalls hold 48% of the shortfall, so a lender or investor reaches a large part of the scheme through a handful of groups. A group's facilities below their baselines can offset its facilities above them through SMCs, so its net position across all facilities measures its exposure better than any one site.
- **The same tonne carries different compliance risk.** The biggest corporate emitters, the electricity generators, have almost none of their scope 1 under a facility baseline; LNG, steel and mining groups have most or all of theirs. Ranking a portfolio by scope 1 alone overstates the generators' Safeguard exposure and understates the resource groups'.
- **The Safeguard is not the whole story.** It covers under half of the corporate table's scope 1. A company's corporate total (Parts 1 and 2) and its Safeguard position answer different questions, and both are needed to judge its progress.

## Limits

- Two years of data: the reformed scheme started in 2023-24.
- Facilities are followed across years by name, plus hand-checked links for renames (section 5). A facility renamed with no other clue would count as one leaving and one entering; the one possible case found is listed, not linked.
- The broad sectors are this project's grouping of ANZSIC codes. The CER's own sector chart uses its own, unpublished grouping, so sector totals are not compared with it.
- Responsible emitters are linked to corporations by name and by checked ownership sources (section 7); 51 emitters (8% of 2024-25's covered emissions) are not linked. Where an ownership source is dated outside 2023-24 and 2024-25 (Glencore's entity list is as at March 2026), it is used for both years only where no change of owner was found.
- Carbon unit prices are not in the data, so the report does not put a dollar figure on the shortfall.
- The CER may republish a year's table after NGER resubmissions; the pinned hashes show if it has.
