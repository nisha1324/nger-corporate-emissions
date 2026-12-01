# Part 3: sectors and the Safeguard Mechanism

*Part 3 is under way: this report covers the scheme and its sectors. Following facilities from year to year and linking them to Part 2's corporations come next.*

The Safeguard Mechanism covers every Australian facility that emits more than 100,000 t CO2-e of covered scope 1 a year: mines, gas plants, smelters, refineries, airlines and rail freight. Each has a **baseline**, a limit that generally falls by 4.9% a year since the 2023 reform. A facility above its baseline must surrender carbon units for the difference: Australian carbon credit units (**ACCUs**) or Safeguard Mechanism credit units (**SMCs**). A facility below it can be issued SMCs for the headroom and sell or bank them. Grid-connected power stations share one sector-wide baseline (198 Mt) instead; the CER says their total stayed under it in 2024-25, so their emissions were not covered emissions.

Data: the CER's *Baselines and emissions table* for 2023-24 and 2024-25 (CC BY 4.0), one row per facility with its responsible emitter, state and industry (ANZSIC). Industries are grouped into 9 broad sectors by ANZSIC code (`nger/safeguard.py`, `SECTORS`); the ANZSIC detail is in `safeguard_industries.csv`.

## Summary

- **The parse matches the CER.** 14 of the 17 scheme totals the CER states (facilities, covered and net emissions, baselines, units surrendered and issued) match the table within rounding. The CER's "total excess" cannot be rebuilt exactly from the table (section 1).
- **Baselines are falling 3 times as fast as emissions.** From 2023-24 to 2024-25, covered emissions fell 2.3% (136.0 Mt to 132.8 Mt) and baselines 7.3% (136.1 Mt to 126.2 Mt). Before carbon units, the scheme went from +0.21 Mt against its baselines to +7.43 Mt.
- **Most facilities are above their baseline, and the shortfall is growing.** 149 of 208 facilities (72%) were above their baseline in 2024-25, with a shortfall of 14.42 Mt, up 58% from 9.11 Mt. Headroom below baselines fell from 8.90 Mt to 6.99 Mt.
- **Coal mining is the pressure point.** It is 49% of the 2024-25 shortfall (7.09 Mt) and 66% of the scheme's net gap. Its covered emissions rose 0.7% while its baselines fell 11.2%; 62% of its covered emissions are methane. Of the 9 facilities whose shortfall was at least as large as their whole baseline, 6 are coal mines.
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

These are each year's facilities, so a facility joining or leaving the scheme counts as a change. Following the same facilities in both years is the next step.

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

## What it means for the business

- **Compliance costs are set to rise for most Safeguard facilities, not a few.** Baselines keep falling each year, 72% of facilities are already above their baseline, and the shortfall grew 58% in one year. A lender or investor should treat Safeguard units as a growing operating cost and ask each borrower how much of its baseline it will cover with its own cuts.
- **Coal mining has the widest gap between its emissions and its limits.** For a coal-exposed portfolio, the questions are each mine's shortfall as a share of its baseline and whether its methane (62% of the sector's covered emissions) can be captured; for 6 mines the shortfall is at least as large as the baseline itself.
- **The credit market is lopsided.** Most units surrendered are ACCUs, while SMCs issued outrun SMCs surrendered. Facilities below their baselines (oil and gas extraction was issued the most) earn SMCs that, on the CER's reading, are mostly banked rather than sold, so facilities with a shortfall depend on the ACCU market and its prices.
- **The Safeguard is not the whole story.** It covers under half of the corporate table's scope 1. A company's corporate total (Parts 1 and 2) and its Safeguard position answer different questions, and both are needed to judge its progress.

## Limits

- Two years of data: the reformed scheme started in 2023-24.
- Sector changes compare each year's facilities, not the same facilities (next step).
- The broad sectors are this project's grouping of ANZSIC codes. The CER's own sector chart uses its own, unpublished grouping, so sector totals are not compared with it.
- Responsible emitters are the companies with operational control, not the controlling corporations of Parts 1 and 2; they are not linked yet.
- Carbon unit prices are not in the data, so the report does not put a dollar figure on the shortfall.
- The CER may republish a year's table after NGER resubmissions; the pinned hashes show if it has.
