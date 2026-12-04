# Australian corporate emissions: who emits most, and who is cutting

[![CI](https://github.com/nisha1324/nger-corporate-emissions/actions/workflows/ci.yml/badge.svg)](https://github.com/nisha1324/nger-corporate-emissions/actions/workflows/ci.yml)

**Status: complete.** All five parts are done: data profile, who is cutting, the Safeguard Mechanism, a Power BI
model, and the summary below.

Every large Australian company group reports its greenhouse gas emissions and energy use to the Clean Energy
Regulator under the National Greenhouse and Energy Reporting (NGER) scheme, and the regulator publishes a table of
them each February. A sustainability team can use it to benchmark against peers, a bank or investor to see how
concentrated the emissions in its lending or portfolio are, and a procurement team to size the emissions in its
supply chain.

This project reads 17 years of those tables (2008-09 to 2024-25) as **a sustainability, finance or ESG analyst**
would: how much is reported and how reliable it is, which corporations and sectors emit most, who is actually
cutting, and how that compares with the government's Safeguard Mechanism baselines. It is SQL (DuckDB) and Python
on real public data, with no machine learning, and ends with a star-schema model ready for Power BI.

## Summary

**In one line:** reported emissions are falling, but slowly, and mostly through a few companies using less energy;
meanwhile Safeguard Mechanism limits are falling faster than emissions and most large industrial sites are already
above theirs, so the cost of compliance is spreading, and it lands hardest on coal mining, Queensland and a short
list of groups.

- **Reported emissions are falling slowly, and the fall is real** (Parts 1 and 2). Controlling corporations
  emitted 294.6 Mt of scope 1 in 2024-25, 13.0% below the 2018-19 peak. The corporations in the table in both
  years account for more than the whole fall (-48.9 Mt against -44.0 Mt), so it is not a change in who reports.
  Counting each double-counted power station once, the fall is -41.8 Mt (-12.6%).
- **A few companies made most of the cuts, mostly by using less energy** (Part 2). 6 corporations made half of
  all cuts, led by AGL Energy (-12.3 Mt), while 138 of the 273 corporations in both years emitted more. Net energy
  fell 9.8% and emissions per unit of energy only 3.5%.
- **Published figures need checking before they are credited or added up** (Part 2). Power stations reported in
  full by two corporations (Callide C, and Daandine in 5 years) put up to 5.9 Mt a year into the table twice, and
  89% of Genuity's apparent cut is Callide C moving to another corporation's report.
- **Safeguard limits are falling faster than emissions** (Part 3). 149 of 208 facilities (72%) were above their
  baseline in 2024-25, and their combined shortfall grew 58% in a year, to 14.42 Mt. At the 195 facilities in the
  scheme both years, emissions on the scheme's measure changed by +0.04 Mt while their baselines fell by 6.39 Mt:
  89% of the widening gap.
- **The cost lands on coal mining, Queensland and a short list of groups** (Part 3). Coal mining has 49% of the
  shortfall, and 62% of its covered emissions are methane. Queensland has 40% of the shortfall with 28% of covered
  emissions. Ten corporations hold 44% of the scheme's covered emissions.
- **Scope 1 is a poor guide to Safeguard exposure** (Part 3). Of the 20 corporations with the most scope 1, the 11
  with under 5% of it at Safeguard facilities all report 95% or more at power stations; 8 have 80% or more at
  Safeguard facilities. The Safeguard covers 45% of the corporate table's scope 1.
- **The data is ready for a team's own questions** (Part 4). Six tables as Parquet, 44 DAX measures that keep the
  rules above, and 9 check queries whose expected values are tied to Parts 1 to 3.

![What widened the gap against baselines](results/charts/09_safeguard_gap_bridge.png)

### What to do, in order

For a bank, investor or corporate sustainability team with exposure to Australia's large emitters. Ranked by how
directly each bears on cost and risk; every row rests on a measured result.

| # | Recommendation | Who | Evidence |
| --- | --- | --- | --- |
| 1 | Judge each Safeguard facility by whether its emissions fall faster than its baseline, on the same facilities, and ask how much of the gap it will close with its own cuts rather than carbon units. | Lender, investor | Part 3: at the 195 facilities in the scheme both years, emissions +0.04 Mt against baselines -6.39 Mt; 72% of facilities above their baseline; shortfall up 58% |
| 2 | Look at coal-mining and Queensland exposure first, and at mine methane in particular. | Lender, investor | Part 3: coal mining 49% of the shortfall (7.09 Mt), covered emissions +0.7% against baselines -11.2%, 62% methane; Queensland 40% of the shortfall with 28% of covered emissions |
| 3 | Engage a short list of groups, and judge each on its net position across all its facilities, not one site. | Engagement / ESG team | Part 1: 12 corporations emit half of scope 1. Part 3: 10 corporations hold 44% of covered emissions, and the 10 with the biggest shortfalls 48% of the shortfall |
| 4 | Rank Safeguard exposure by the share of a company's scope 1 under a facility baseline, not by its scope 1. | Investor, risk team | Part 3: of the 20 biggest scope 1 emitters, 11 have under 5% at Safeguard facilities and 8 have 80% or more |
| 5 | Before crediting a company's cut, check which facilities explain it and whether its energy use fell with it. | Lender, investor | Part 2: 89% of Genuity's -6.48 Mt is Callide C moving to another report; for 6 of the 10 biggest cutters, emissions per unit of energy changed by less than 10% |
| 6 | Count jointly run power stations once when adding companies up for a portfolio or supply-chain footprint. | Sustainability reporting | Part 2: Callide C counted twice in 12 of 13 years and Daandine in 5, up to 5.9 Mt a year. Part 4: `fct_double_count` gives totals counted once |
| 7 | Build recurring reporting on the Part 4 model and its check values, not on the raw yearly files. | BI / reporting team | Part 1: four column layouts and two text encodings across the years. Part 4: 9 check queries tied to Parts 1 to 3 |

### The limits that matter most

- **A company's change is not always a cut** (Part 2). The corporate tables have no facility or industry detail,
  so purchases, sales and restructures sit inside a corporation's change; check the facilities before crediting it.
- **The Safeguard view is short and has no prices** (Part 3). The reformed scheme has two years of data, carbon unit
  prices are not in it (so there is no dollar figure), and 51 responsible emitters (8% of 2024-25's covered
  emissions) are not linked to a corporation.
- **The Power BI report has not been built** (Part 4). Power BI Desktop runs only on Windows, so the DAX has not
  been run; its check values are what a built report must match.

All limits are listed under [Limits](#limits).

## The data

- **Source:** Clean Energy Regulator (CER), [NGER reporting data and registers](https://cer.gov.au/markets/reports-and-data/nger-reporting-data-and-registers):
  *Greenhouse and energy information by controlling corporation* and *by reporting transfer certificate holder*,
  one CSV of each per reporting year (July to June), 2008-09 to 2024-25. The 2024-25 table is "information as at
  27 February 2026".
- **Licence:** CC BY 4.0 ([CER copyright page](https://cer.gov.au/about-us/our-policies/copyright)). Based on
  Clean Energy Regulator material licensed under a Creative Commons Attribution 4.0 licence; this project parses,
  combines and summarises it.
- **Files:** 34 CSVs, about 600 KB in total, committed in [`data/raw/`](data/raw/) with their URLs and SHA-256
  pinned in [`nger/source.py`](nger/source.py) and download times in [`data/SNAPSHOT.json`](data/SNAPSHOT.json).
  The CER sometimes republishes a year's table after compliance work; `python scripts/download_data.py --refetch DIR`
  shows whether anything has changed since this snapshot.
- **National totals** stated on each year's "published data highlights" page (2014-15 on) are recorded in
  [`data/reference/cer_national_totals.csv`](data/reference/cer_national_totals.csv), to check how much of the
  national total the published tables cover.
- **Power stations:** the CER's *Greenhouse and energy information by designated generation facility* tables, one
  per year from 2012-13 to 2024-25 (CSV, except 2019-20, which is published as xlsx only; ~0.9 MB in total), same
  licence, committed in [`data/raw/generation/`](data/raw/generation/) with URLs and SHA-256 pinned. Each lists
  every power station with the corporation that reported it, which is how Part 2 finds stations counted twice.
- **Safeguard Mechanism:** the CER's [*Baselines and emissions table*](https://cer.gov.au/markets/reports-and-data/safeguard-data)
  for 2023-24 and 2024-25, the two years since the 2023 reform (CSV, ~95 KB in total), same licence, committed in
  [`data/raw/safeguard/`](data/raw/safeguard/) with URLs and SHA-256 pinned. One row per Safeguard facility (the
  sites with over 100,000 t of covered scope 1 a year): responsible emitter, state, industry (ANZSIC), baseline,
  covered emissions, carbon units issued and surrendered, and net position against the baseline. The CER's stated
  scheme totals from its *2024-25 Safeguard Mechanism data insights* (as at 1 April 2026) are recorded in
  [`data/reference/cer_safeguard_headlines.csv`](data/reference/cer_safeguard_headlines.csv) to check the parse.
  Facilities renamed between the two years are linked by hand in
  [`data/reference/safeguard_facility_links.csv`](data/reference/safeguard_facility_links.csv), each with its
  reason (and one possible link that was not made). Each year's responsible emitters are linked to the corporate
  table's controlling corporations by name, or by hand in
  [`data/reference/safeguard_emitter_links.csv`](data/reference/safeguard_emitter_links.csv), each link with its
  evidence (the group's name, or a public ownership source such as an annual report's list of subsidiaries).
- **What it does not include:** corporations below the publication threshold (50 kt CO2-e of scope 1 + scope 2),
  and any industry or state breakdown in the corporate tables (the Safeguard tables add both, for the largest
  facilities). NGER does not collect emissions from agriculture, forestry, private vehicles or households;
  the CER puts its coverage at about 68% of Australia's emissions.

## Roadmap

| Part | What | Status |
| --- | --- | --- |
| 1 | **Source, snapshot and data profile**: parsing 17 years of changing layouts, 20 data-quality checks, totals against the CER's stated national totals, concentration, scope 1 vs scope 2 | done: [`results/PROFILE.md`](results/PROFILE.md) |
| 2 | **Who is cutting**: each corporation followed across years by its ABN/ACN (through renames), change split into same-company cuts versus companies entering and leaving the table, the biggest cutters and risers, emissions per unit of energy, and the size of the double-counted power stations | done: [`results/CHANGES.md`](results/CHANGES.md) |
| 3 | **Sectors and the Safeguard Mechanism**: the CER's facility-level Safeguard data (industry, covered emissions against baselines, 2023-24 and 2024-25): which sectors, facilities and corporations are above their baselines | done: [`results/SAFEGUARD.md`](results/SAFEGUARD.md) |
| 4 | **Star-schema model for Power BI**: fact and dimension tables as Parquet, DAX measures, check queries and a build guide | done: [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md) |
| 5 | **Summary**: findings, ranked recommendations and limits | done: [Summary](#summary) and [Limits](#limits) |

## Part 1 findings

Full report: [`results/PROFILE.md`](results/PROFILE.md).

- **Reported direct emissions are falling, slowly.** Corporations in the published table emitted **294.6 Mt** of
  scope 1 in 2024-25. That is down **13.0%** from the 2018-19 peak of 338.6 Mt, with a fall every year since.
  Scope 2 (emissions from electricity bought) fell faster, 18.8% over the same years, to 68.8 Mt.
- **For scope 1, the published table is in effect the national NGER total.** Corporations and RTC holders add up to
  98.5% to 100.5% of the scope 1 total the CER states each year from 2014-15, and 94.4% to 96.8% of scope 2.
  (Counting two double-counted power stations once brings every year under 100%: Part 2.)
- **A handful of corporations emit most of it.** The 10 largest emitted 46.1% of scope 1 in 2024-25; 12
  corporations account for half and 42 for 80%, out of 398. The 16 corporations with 5 Mt or more of scope 1 + 2
  have 56.5% of scope 1.
- **For 152 of the 398, the electricity they buy is the bigger source.** Those corporations emit more as scope 2
  than as scope 1: 2.8% of scope 1 but 56.4% of scope 2.
- **The files need real cleaning before they can be compared across years.** Four column layouts, UTF-8 with and
  without a byte-order mark and Windows-1252, footnote digits stuck to names ("Boral Limited2"), two corporations listed with no figures, ABN
  columns holding company numbers, addresses or blanks, a one-digit ABN typo caught by its check digit, and an
  energy column whose meaning changes (its total falls from 8,218 PJ to 3,611 PJ between 2011-12 and 2012-13).
  The table's notes name two power stations that two corporations each report in full, Callide C (noted in 11 of the 12 years from 2013-14) and Daandine (2017-18
  to 2021-22); Part 2 measures the double counting. 8 of 9 tested quality checks pass; the one "note" is the ABN typo.

**What it means for the business.** An engagement or lending programme does not need to cover hundreds of
companies to cover most reported emissions: 12 corporations cover half. But the headline totals cannot be used to
track an individual company or sector's progress: the number of corporations changes every year (392 to 422 since
2010-11) and the energy measure changes. Part 2 follows the same corporations from year to year to separate real cuts from changes in who
reports.

![Emissions by year](results/charts/01_emissions_by_year.png)

![Largest emitters](results/charts/02_top_emitters.png)

## Part 2 findings

Full report: [`results/CHANGES.md`](results/CHANGES.md).

- **The fall is not a change in who reports.** From 2018-19 to 2024-25, the 273 corporations in the table in both
  years changed scope 1 by **-48.9 Mt**, more than the whole fall of 44.0 Mt. The 125 corporations that entered
  the table and the 145 that left net to +4.9 Mt. Counting each double-counted power station once, the fall is
  **-41.8 Mt** (-12.6%) and companies entering and leaving net to only +1.3 Mt.
- **A handful of companies made the cuts.** 135 of the 273 cut and 138 rose. The 5 biggest cutters made **49.9%**
  of all cuts and 6 make half, led by AGL Energy (-12.3 Mt, -28.8%). The biggest rise by a corporation in both years was 0.96 Mt.
- **Mostly less energy used, not cleaner energy use.** For 6 of the 10 biggest cutters, emissions per unit of net
  energy changed by less than 10%. Across all corporations, net energy fell 9.8% and emissions per unit of energy
  only 3.5%.
- **Some "cuts" are a power station changing reports.** Two corporations each report Callide C in full. In 2024-25
  the second report moved from Genuity to IG Power Holdings, which entered the table with 3.7 Mt. So **89%** of
  Genuity's -6.48 Mt is Callide C leaving its report; without it, Genuity drops from the 2nd biggest cutter to 21st.
- **Counted once, the table sits just under the national total.** Callide C is counted twice in 12 of 13 years and
  Daandine in 5, up to 5.9 Mt a year (1.7% of that year's scope 1). As published, the table adds up to 98.5% to 100.5% of the
  CER's national scope 1, over 100% in 6 of 11 years; counting each station once, 98.2% to 98.9% every year. The
  power-station tables also show where the corporate table's notes are off: Daandine was counted twice in 2016-17
  with no note, and in 2021-22 the note names Clarke Energy, which is under the publication threshold.
- **Following companies takes care.** 724 corporations since 2013-14; 102 were published under more than one
  name (Caltex -> Ampol, Adelaide Brighton -> Adbri, OzGen -> Genuity) and are followed by ABN or ACN. Three
  identifiers are set aside: one fails its check digit, and two 2020-21 ACNs appear under other companies'
  names in other years.

**What it means for the business.** A lender or investor can read the fall since 2018-19 as change at companies
that are still reporting, but should check which facilities explain a company's change before crediting it: a
purchase, a sale or a re-reported power station looks the same as a cut in this table. Because the cuts are
concentrated, a portfolio's progress depends on whether it holds the few companies that made them. And anyone
adding companies' figures together, for a portfolio or a supply chain, should count jointly run power stations
once: adding the published figures counts Callide C twice.

![Bridge from 2018-19 to 2024-25](results/charts/04_change_bridge.png)

![Biggest cuts and rises](results/charts/05_movers.png)

![Coverage as published and counted once](results/charts/06_coverage_counted_once.png)

## Part 3 findings

Full report: [`results/SAFEGUARD.md`](results/SAFEGUARD.md): the Safeguard Mechanism, its sectors and states, the
same facilities followed across both years, and the corporations behind them.

- **The parsed tables match the regulator.** 14 of the 17 scheme totals the CER states for 2023-24 and 2024-25
  match the table (219 and 208 facilities; 132.8 Mt of covered emissions in 2024-25). The 3 that do not are its
  "total excess" figures, which cannot be rebuilt from the published table; the report shows both.
- **Limits are tightening faster than emissions are falling.** From 2023-24 to 2024-25, covered emissions fell
  2.3% and baselines 7.3%. Before carbon units, Safeguard facilities went from +0.21 Mt against their baselines to
  +7.43 Mt.
- **Most facilities are over their limit.** 149 of 208 (72%) were above their baseline in 2024-25, with a combined
  shortfall of 14.42 Mt, up 58% in a year.
- **Coal mining is the pressure point.** It has 49% of the shortfall (7.09 Mt). Its covered emissions rose 0.7%
  while its baselines fell 11.2%, and 62% of its covered emissions are methane. Oil and gas extraction, the
  biggest emitter (41.5 Mt), is roughly at its baselines overall.
- **Most of the fall in covered emissions is facilities leaving, not cuts.** Following each facility across both
  years (13 facility names that changed between the years are linked, 10 of them by hand with a reason), the 195
  in the scheme both years cut covered emissions by only 0.4% (0.51 Mt). Facilities leaving took out 4.49 Mt, 13 of them by
  falling below the 100,000 t threshold, and facilities entering added 1.85 Mt.
- **The gap is widening because baselines fall, not because emissions rise.** 89% of the +7.22 Mt change in the
  scheme's position against its baselines is baselines falling at the same facilities; on the scheme's measure
  (covered emissions plus ACCUs issued) their emissions changed by +0.04 Mt. At the coal mines in the scheme both
  years, covered emissions rose 4.5%.
- **Queensland has 40% of the shortfall** (5.82 Mt) with 28% of covered emissions; coal mining is half of its
  covered emissions.
- **Offsets do most of the work.** ACCUs were 81% of the 13.4 million units surrendered in 2024-25, and SMCs issued
  (6.7 million) were well above SMCs surrendered (2.6 million).
- **Ten corporations hold 44% of the scheme's covered emissions.** Each facility's responsible emitter (often an operating
  subsidiary) is linked to a controlling corporation of Parts 1 and 2 by name or by one of 167 hand-checked links,
  covering 92% of covered emissions in both years. The 10 biggest corporations have 44% of 2024-25's covered
  emissions, and the 10 with the biggest shortfalls have 48% of the shortfall, against 38% for the 10 biggest
  facilities (all shares of the whole scheme). Woodside has the biggest shortfall (1.11 Mt).
- **A big scope 1 is not the same as Safeguard exposure.** Of the 20 corporations with the most scope 1, the 11
  with under 5% of it at Safeguard facilities all report 95% or more at power stations; 8, from Chevron, Woodside
  and INPEX to BlueScope and Qantas, have 80% or more.
- **The Safeguard covers 45% of the corporate table's scope 1** in 2024-25. Grid-connected power stations are
  outside its facility baselines, and smaller facilities are under its threshold.

**What it means for the business.** Safeguard compliance is becoming a cost for most large industrial sites, not a
few, and it grows each year that baselines fall faster than emissions. A facility whose emissions stay flat falls
further behind every year, so the question for each borrower or holding is whether its emissions fall faster than
its baseline, and progress should be judged on the same facilities, not on a scheme total that falls as facilities
leave. Coal mining carries most of the shortfall,
and methane is most of its emissions, so coal exposure is where a lender or investor should look first. Oil and gas
is roughly in balance overall but split between facilities that must surrender units and facilities that earn
credits. Queensland, with its coal mines, is where the cost concentrates. Ten corporations hold 44% of the scheme's
covered emissions, so engagement works best at group level, judged on each group's net position across its facilities.
The biggest corporate emitters, the electricity generators, have almost none of their scope 1 under a facility
baseline, while LNG, steel and mining groups have most or all of theirs, so ranking a portfolio by scope 1 alone
misreads its Safeguard exposure. And because the Safeguard covers under half of reported scope 1, a company's Safeguard position and its
corporate total (Parts 1 and 2) need to be read together.

![Shortfall and headroom by sector](results/charts/08_safeguard_sector_gap.png)

![What widened the gap against baselines](results/charts/09_safeguard_gap_bridge.png)

![Change in emissions and baselines by sector](results/charts/07_safeguard_sector_change.png)

![Share of the biggest corporations' scope 1 at Safeguard facilities](results/charts/10_safeguard_corp_exposure.png)

## Part 4: a model for Power BI

The SQL: [`sql/star_schema.sql`](sql/star_schema.sql). The files: [`powerbi/data/`](powerbi/data/), with row counts,
column types and column totals in [`MANIFEST.json`](powerbi/data/MANIFEST.json).

Parts 1 to 3 answer fixed questions. A sustainability or finance team will want to ask its own: one corporation's
trend, its facilities against their baselines, a sector in one state. So the same data is exported as a star schema
that Power BI Desktop reads directly from Parquet, with no Python needed:

| Table | One row per | Rows |
| --- | --- | --- |
| `fct_corporate_year` | published row of the corporate tables (controlling corporations and RTC holders), 2008-09 to 2024-25 | 6,756 |
| `fct_safeguard_facility` | row of the Safeguard tables (facility, responsible emitter and year), 2023-24 and 2024-25 | 461 |
| `fct_double_count` | power station listed under more than one reporter in a year, with the tonnes counted twice in the corporate table (Part 2) | 19 |
| `dim_year` | reporting year, with the CER's stated national totals and the two years Part 2 compares | 17 |
| `dim_corporation` | controlling corporation followed across years (915), RTC holder (25), plus one member for Safeguard rows not linked to a corporation | 941 |
| `dim_safeguard_site` | Safeguard facility followed across years, with its sector, state, industry and Part 3 status | 243 |

Design choices:

- **Tonnes, not percentages or ranks.** Every fact carries tonnes CO2-e (energy in GJ) as published, so every
  number in a report is a sum or a ratio of sums and stays right under any filter.
- **The facts keep the CER's grain.** A Safeguard facility that changed hands during a year keeps a row for each
  responsible emitter, each linked to its own corporation, as in Part 3. Facilities are counted with a distinct
  count of the published facility, as the CER counts them.
- **Power stations counted twice are a separate table**, so a yearly total can be shown as published or with each
  station counted once (Part 2).
- **One name per row in visuals.** Corporations carry their latest published name. Seven companies also hold an RTC
  under the same name, so RTC holders are labelled "(RTC holder)" to keep the two apart.

The build stops if the star loses, duplicates or changes anything: one fact row per source row, every key found in
its dimension, yearly totals by table equal to the source, every Safeguard emitter linked in Part 3 still on its
corporation (and that corporation in that year's table), and the gap identities on every row. The tests also
rebuild Part 1's yearly totals and size bands, Part 2's corporation groups and double counts, and Part 3's scheme
and per-corporation figures from the star, and check that the committed Parquet files regenerate byte for byte.

**Measures.** [`powerbi/measures.dax`](powerbi/measures.dax) defines 44 DAX measures on the same rules as the
analysis, so that a report built on them gives the same numbers as Parts 1 to 3:

- "Corporate" measures count controlling corporations only. Coverage of the CER's national totals also counts RTC
  holders, as the national totals do.
- Totals with each double-counted power station counted once are shown only when no corporation is selected: the
  double count is known by year, not by corporation.
- Safeguard measures cover facilities in the scheme only, and facility counts are for one year at a time. Before units
  is summed over facilities with a baseline, so before units minus baseline is the gap.
- Shares are ratios of sums, never averages, and the top 10 is recomputed for whatever is in context.

Power BI Desktop runs only on Windows, so the DAX has not been run here. Instead each of its 9 check queries has
a twin in SQL over the same Parquet files ([`scripts/powerbi_checks.py`](scripts/powerbi_checks.py)), and
[`powerbi/CHECKS.md`](powerbi/CHECKS.md) lists what they return: the corporate totals by year, Part 2's groups and
biggest cutters, the size bands, and the Safeguard scheme, sectors, states and corporations. The tests tie every
check value to the committed results of Parts 1 to 3, and check that the DAX uses only tables, columns and values
that exist in the export and that every measure is in a check query or used by another measure. Running the check
queries in Power BI will be the first real test of the DAX.

**Build guide.** [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md) takes a Power BI user from the Parquet
files to a four-page report in about an hour: load the six tables through one folder parameter, create six
relationships (each fact to its dimensions, none between the facts, whose tonnes overlap), sort and hide columns,
paste the measures, run the check queries against `CHECKS.md`, with what to look at first if a check does not match.
The pages follow the analysis (corporate trend and coverage, who is cutting, Safeguard sectors and states,
corporations and their Safeguard facilities), each with the caveats that travel with its numbers. The tests check
the guide against the export, the DAX and the results: row counts, that the relationships are exactly the
fact-to-dimension keys (unique on the dimension side, with no orphan rows), sort columns, every measure and column
it names, and each figure it quotes.

```mermaid
erDiagram
    dim_year           ||--o{ fct_corporate_year     : year_key
    dim_corporation    ||--o{ fct_corporate_year     : corporation_key
    dim_year           ||--o{ fct_safeguard_facility : year_key
    dim_corporation    ||--o{ fct_safeguard_facility : corporation_key
    dim_safeguard_site ||--o{ fct_safeguard_facility : site_key
    dim_year           ||--o{ fct_double_count       : year_key
```

**So what for the business?** A sustainability or finance team gets the NGER and Safeguard data as a model it can
slice by corporation, sector, state and year without redoing the cleaning, and the measures keep the rules that
made Parts 1 to 3 right (no double-counted stations in totals, facilities counted once, no scope 1 + 2 across
corporations). The Power BI file itself has to be built on Windows; until it is, the check values are the contract
it must meet.

## Limits

Each report lists its own limits ([`CHANGES.md`](results/CHANGES.md#limits),
[`SAFEGUARD.md`](results/SAFEGUARD.md#limits)); these are the ones that apply to the project as a whole.

- **Coverage** (Part 1). Only corporations above the publication threshold (50 kt CO2-e of scope 1 + scope 2) are
  published, and NGER does not collect emissions from agriculture, forestry, private vehicles or households; the CER
  puts its coverage at about 68% of Australia's emissions. The corporate tables have no industry or state column.
- **Comparing years** (Parts 1 and 2). The energy column changes meaning in 2012-13, so energy is compared only
  from 2013-14 on. Purchases, sales, restructures and changes to the NGER measurement rules are inside each
  corporation's change. Corporations are followed by ABN/ACN and name; one that changed both its name and its
  identifier in the same year would look like one leaving and one entering.
- **Double counting** (Part 2) is measured only for power stations, from the CER's power-station tables. A jointly
  run mine or plant reported in full by two corporations would not be found.
- **The Safeguard view** (Part 3) covers the two years since the 2023 reform. Its sectors are this project's
  grouping of ANZSIC codes, not the CER's. 51 responsible emitters (8% of 2024-25's covered emissions) are not
  linked to a corporation. Carbon unit prices are not in the data, so the shortfall is in tonnes, not dollars.
- **Power BI** (Part 4). The DAX has not been run in Power BI, which needs Windows; the SQL twins of its check
  queries have.
- **One snapshot.** The CER sometimes republishes a year's tables after compliance work; the pinned SHA-256 hashes
  and `python scripts/download_data.py --refetch DIR` show whether anything has changed.

## How to run

Python 3.12.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt          # exact versions the committed outputs were made with
python scripts/download_data.py --check       # the 49 committed files match the pinned hashes (no network)
python scripts/profile_report.py              # builds data/nger.duckdb, writes results/ (Part 1)
python scripts/changes_report.py              # Part 2: results/CHANGES.md, its CSVs, charts 04-06
python scripts/safeguard_report.py            # Part 3: results/SAFEGUARD.md, its CSVs, charts 07-10
python scripts/export_powerbi.py              # Part 4: star schema -> powerbi/data/*.parquet and MANIFEST.json
python scripts/powerbi_checks.py              # Part 4: powerbi/CHECKS.md, the values the DAX check queries must return
pytest -q
```

`python scripts/download_data.py` re-downloads any missing file; `--refetch DIR` downloads all 49 into another
folder and compares them with the pins. `python scripts/fetch_national_totals.py` rebuilds the national totals file
from the CER's highlights pages.

**Tests.** The parser is tested on a hand-made three-file snapshot (`tests/conftest.py`: a byte-order mark, a
Windows-1252 file, lines above the header, a corporation with no figures, a footnote, blank padding, an address in
the ABN column, an invalid ABN) and every Part 1 and Part 2 query against results worked out by hand. The
cross-year linking is tested on small tables for each rule (renames, an ACN inside an ABN, a failed check digit,
a borrowed number, two rows of one year). The power-station parser and the double-counting queries have their own
fixture (two layouts, a station reported in full by two corporations, one by a corporation outside the table, one
split between two corporations with different figures, a short total row, an xlsx). The Safeguard parser and
Part 3 queries have a two-year fixture (Windows-1252 and UTF-8, a facility split between two responsible emitters,
a 58B eligible facility, a multi-year monitoring period, a facility with no baseline, a note over two lines, a
renamed facility linked by hand, a facility that falls below the threshold) with every result worked out by hand.
The facility-linking rules (punctuation, hand links, a split, and each way a link file can be wrong) are tested on
small tables, and so are the emitter-to-corporation rules (same name, a link that changes between years, a link
beyond the corporation's scope 1, each way the link file can be wrong); the fixture's corporation results (a
facility split between two corporations) are worked out by hand. On the real data, the tests check the pinned hashes, known values, known
links (Caltex -> Ampol) and non-links, that each year's change splits exactly into its three parts and matches
Part 1's totals, that the bridge with each power station counted once adds up exactly, that the Safeguard
table's net emissions and net position identities hold on every row, that every hand link is used, that
known emitters are linked to the right corporation in each year (Appin to South32, then Golden M NSW) and the two
deliberate non-links stay unlinked, that the
same-facility bridges add up exactly in tonnes and the states add up to the scheme, that
`results/PROFILE.md`, `results/CHANGES.md`, `results/SAFEGUARD.md` and every CSV regenerate exactly, and that every
figure in this README matches the committed results. The Part 4 star schema is tested on the same fixtures with
values worked out by hand, and 14 errors planted in a built star are each stopped by its build check. CI also
rebuilds all three reports, the Power BI files and their check values, and fails if anything under `results/` or
`powerbi/` changes.

## Project layout

```
nger/source.py        the 49 files: URLs, SHA-256, paths
nger/load.py          parser for every layout (encodings, headers, odd rows, names, ABN/ACN check digits)
nger/generation.py    parser for the power-station tables (CSV and xlsx layouts)
nger/build.py         loads everything into DuckDB
nger/profile.py       runs the Part 1 queries; headline figures
nger/entities.py      follows each corporation across years (identifier, ACN-in-ABN and name links)
nger/changes.py       runs the Part 2 queries; headline figures
nger/safeguard.py     parser for the Safeguard baselines and emissions tables; ANZSIC sectors; follows facilities
                      across years (same name, punctuation, hand-checked links)
nger/owners.py        links each Safeguard responsible emitter to a controlling corporation (same name, or
                      hand-checked links with their evidence), checked against the corporation's scope 1
nger/sectors.py       runs the Part 3 queries; headline figures
nger/star.py          builds the Part 4 star schema (sql/star_schema.sql), checks it, writes Parquet
sql/                  one query per table in the report, the quality checks, and the star schema
scripts/              download, national totals, reports, Power BI export and check values
results/              PROFILE.md, CHANGES.md, SAFEGUARD.md, CSVs, charts
powerbi/data/         the star schema as Parquet, and MANIFEST.json
powerbi/measures.dax  the DAX measures and 9 check queries
powerbi/CHECKS.md     what the check queries should return (generated)
powerbi/POWERBI_GUIDE.md  step-by-step Power BI build: load, relationships, measures, checks, report pages
```
