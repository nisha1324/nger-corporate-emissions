# Power BI build guide

How to turn the analysis into a Power BI report on Windows, with the same numbers as the README. Allow about an hour for the first build.

Everything Power BI needs is in this folder:

| File | What it is |
|---|---|
| [`data/*.parquet`](data) | The star schema: 3 fact tables and 3 dimensions (under 0.5 MB). Built by [`sql/star_schema.sql`](../sql/star_schema.sql) in DuckDB and written by `scripts/export_powerbi.py`, which reads each file back and checks it against the table it came from. |
| [`data/MANIFEST.json`](data/MANIFEST.json) | Row count, column types, null counts and column totals for every file. |
| [`measures.dax`](measures.dax) | 44 measures, plus 9 check queries. Paste it into DAX query view. |
| [`CHECKS.md`](CHECKS.md) | What the check queries should return. Tests tie every value to the results of Parts 1 to 3. |

> **Status:** the DAX has not been run inside Power BI yet, because Power BI Desktop only runs on Windows and this project was built on Linux. What is tested here: the measures use only tables and columns that exist in the export, every measure a query uses is defined, and each check value (computed in SQL with the same logic) matches Parts 1 to 3. The check queries in step 5 confirm the DAX on the first build.

## Why a star schema for this data

The CER publishes tonnes, so adding up looks safe. Three things in this data make a plain sum or row count wrong:

- **Some power stations are counted twice.** Callide C and Daandine are reported in full by two corporations in some years. In 2024-25 that is 3.699 Mt: the corporate table adds up to 294.625 Mt of scope 1, or 290.925 Mt with each station counted once. The double count is known by year, not by corporation, so it sits in its own table (`fct_double_count`) and the "Counted Once" measures are blank once a corporation is selected.
- **A facility can have two rows in a year.** A Safeguard facility that changed hands during the year has a row for each responsible emitter: 209 rows for 208 facilities in 2024-25. Counting rows overcounts, so the facility measures count distinct facilities, one year at a time.
- **Scope 1 and scope 2 are never added across corporations.** Scope 2 is the emissions from electricity a corporation buys, which are mostly the generators' scope 1, so adding the two counts the same tonnes twice. There is no "scope 1 + 2" measure on purpose.

So the facts keep the CER's grain and its tonnes, and every number in the report is a sum or a ratio of sums, worked out by a measure. A share is never an average of shares.

## 1. Before you start

- Install **Power BI Desktop** (free, from the Microsoft Store).
- Get the repo: `git clone https://github.com/nisha1324/nger-corporate-emissions`, or download the ZIP from GitHub. Python is not needed: the Parquet files are committed.
- In Power BI: **File → Options and settings → Options → Current file → Data load**, untick **Auto date/time** (this model has its own year table) and untick **Autodetect new relationships after data is loaded** (step 3 sets them explicitly).

## 2. Load the tables (Power Query)

1. **Home → Transform data** opens Power Query.
2. **Home → Manage parameters → New parameter:** name `DataFolder`, type **Text**, current value the full path to `powerbi\data\` with a trailing backslash, e.g. `C:\Users\you\nger-corporate-emissions\powerbi\data\`.
3. For each table below: **Home → New source → Blank query**, open **Advanced editor**, paste, change the file name, and rename the query to the name in the table.

```powerquery
let
    Source = Parquet.Document(File.Contents(DataFolder & "fct_corporate_year.parquet"))
in
    Source
```

| Query name | File | Rows | One row per… |
|---|---|---|---|
| `fct_corporate_year` | `fct_corporate_year.parquet` | 6,756 | published row of the corporate tables (controlling corporation or RTC holder × year), 2008-09 to 2024-25 |
| `fct_safeguard_facility` | `fct_safeguard_facility.parquet` | 461 | row of the Safeguard tables (facility × responsible emitter × year), 2023-24 and 2024-25 |
| `fct_double_count` | `fct_double_count.parquet` | 19 | power station listed under more than one reporter in a year, with the tonnes counted twice in the corporate table (zero in the 2 rows where fewer than two of its reporters are in it) |
| `dim_year` | `dim_year.parquet` | 17 | reporting year, with the CER's stated national totals and the two years Part 2 compares |
| `dim_corporation` | `dim_corporation.parquet` | 941 | controlling corporation followed across years, RTC holder, plus one "not linked" member |
| `dim_safeguard_site` | `dim_safeguard_site.parquet` | 243 | Safeguard facility followed across years, with its sector, state and industry |

Keep the table and column names as they are: the DAX uses them.

4. Check the types Power Query picked up: text → **Text**, keys and counts → **Whole number**, `year_start` and `year_end` → **Date**, true/false flags → **True/False**, tonnes, energy and the national totals → **Decimal number**. Keep `fct_corporate_year[id_number]` and `dim_corporation[latest_id_number]` as **Text**: ACNs are zero-padded to 9 digits, and a number type drops the leading zeros.
5. **Close & Apply.**

## 3. Relationships (Model view)

Create exactly these six:

| From | To | Cardinality | Cross-filter |
|---|---|---|---|
| `fct_corporate_year[year_key]` | `dim_year[year_key]` | Many to one | Single |
| `fct_corporate_year[corporation_key]` | `dim_corporation[corporation_key]` | Many to one | Single |
| `fct_safeguard_facility[year_key]` | `dim_year[year_key]` | Many to one | Single |
| `fct_safeguard_facility[corporation_key]` | `dim_corporation[corporation_key]` | Many to one | Single |
| `fct_safeguard_facility[site_key]` | `dim_safeguard_site[site_key]` | Many to one | Single |
| `fct_double_count[year_key]` | `dim_year[year_key]` | Many to one | Single |

```mermaid
erDiagram
    dim_year           ||--o{ fct_corporate_year     : year_key
    dim_corporation    ||--o{ fct_corporate_year     : corporation_key
    dim_year           ||--o{ fct_safeguard_facility : year_key
    dim_corporation    ||--o{ fct_safeguard_facility : corporation_key
    dim_safeguard_site ||--o{ fct_safeguard_facility : site_key
    dim_year           ||--o{ fct_double_count       : year_key
```

**Why is there no relationship between the fact tables?** They have different grains, and their tonnes overlap: a Safeguard facility's covered emissions are part of its corporation's scope 1, so adding the two tables would count the same tonnes twice. Each fact joins the dimensions, and the dimensions filter both.

**Why does `dim_corporation` have a "not linked" member?** The Safeguard table names each facility's responsible emitter, often an operating subsidiary, and Part 3 links it to a controlling corporation by name or by a hand-checked link. In 2024-25, 51 responsible emitters (7.9% of covered emissions) are not linked (Part 3, section 7). Their rows point to `corporation_key` -1, "(Safeguard emitter not linked to a corporation)", so that no Safeguard row drops out of a total. To show linked corporations only, filter `dim_corporation[reporter_type]` to "Controlling corporation".

**Why does `dim_safeguard_site` only filter the Safeguard facts?** The corporate tables have no sector, state or facility. A slicer on `dim_safeguard_site[sector]` or `dim_safeguard_site[state]` filters the Safeguard measures and leaves every corporate measure at its total. Keep sector and state slicers on the Safeguard pages.

**Why not "Mark as date table"?** Power BI's date table needs one row per day; `dim_year` has one row per reporting year (July to June). No time-intelligence functions are used: the previous-year measures step back one row on `year_index`.

Sort the text columns (Column tools → **Sort by column**):

| Column | Sort by |
|---|---|
| `dim_year[year_label]` | `year_key` |
| `dim_corporation[latest_size_band]` | `latest_size_band_sort` |

Then hide what report users should not drag onto a visual: every `*_key` and `*_id` column, every numeric column of the three fact tables (the measures replace them), the `cer_national_…` columns of `dim_year` (the coverage measures use them one year at a time), and `fct_corporate_year[reporter_type]` (slice on `dim_corporation[reporter_type]`). Hide `fct_corporate_year[scope12_published_t]` above all: it is scope 1 + scope 2 as published in 2011-12 only, and summing it across corporations adds scope 2 to scope 1.

## 4. Measures (DAX query view)

1. Open **DAX query view** (its icon is in the bar on the left, after Report, Table and Model view).
2. Paste all of [`measures.dax`](measures.dax) and click **Run**. The check queries run with the measures defined in the query only.
3. Click **Update model with changes**: it adds every measure to its table.
4. In Model view, set formats: the `%` measures → **Percentage, 1 decimal place** (2 while you check against `CHECKS.md`); the `(t)` measures → **Whole number with thousands separator** (or divide by 1,000,000 in a visual's display units to show Mt); `Corporations Reporting`, `Safeguard Facilities`, `Facilities Above Baseline` and the carbon-unit counts → **Whole number**.

If your version has no DAX query view, add each one with **New measure** and paste the part after `MEASURE table[`, i.e. `Name = expression`.

The measures follow the same rules as the Python and SQL analysis:

| Rule | Why it matters | In the DAX |
|---|---|---|
| "Corporate" means controlling corporations | Parts 1 to 3 compare corporations; RTC holders report particular facilities on another company's behalf | `KEEPFILTERS ( fct_corporate_year[reporter_type] = "Controlling corporation" )` |
| Coverage counts RTC holders too | The CER's national total includes them | `Scope 1 Coverage Of National Total %` is built on `Scope 1 (t)`, not on the corporate measure |
| Double counts are by year only | Which corporation's report to take a station out of is not known | `Corporate Scope 1 Counted Once (t)` is blank when a corporation is in context |
| Safeguard means facilities in the scheme | 58B eligible facilities are below the threshold, listed only because they can earn SMCs | `KEEPFILTERS ( fct_safeguard_facility[in_scheme] = TRUE () )` in every Safeguard measure |
| Facilities are counted, not rows | A facility that changed hands has two rows | `DISTINCTCOUNT ( fct_safeguard_facility[facility_key] )`, blank for more than one year |
| Shortfall and headroom stay apart | Netting hides facilities above their baseline behind those below | `Shortfall (t)` − `Headroom (t)` = `Gap To Baseline (t)` |
| Shares are ratios of sums | A share recomputed for whatever is in context stays right under any filter | `DIVIDE ( … )`, never `AVERAGE`; the top 10 is recomputed in context |

## 5. Check the numbers

Run the 9 `EVALUATE` queries at the end of `measures.dax` (still in DAX query view; pick a result from the drop-down) and compare with [`CHECKS.md`](CHECKS.md). They cover the corporate totals by year (with the double count and coverage), Part 2's groups, the size bands, the biggest cutters, the Safeguard scheme by year, its sectors, states and corporations, and the grand totals.

If something does not match:

- **Everything is off:** a relationship is missing or points the wrong way. Model view should show exactly the six in step 3.
- **Check 1's double-counted column shows the same figure in every year:** the `fct_double_count` relationship to `dim_year` is missing.
- **Check 5's Safeguard columns are the same for both years:** the `fct_safeguard_facility` relationship to `dim_year` is missing.
- **Every sector in check 6 (or state in check 7) shows the whole scheme:** the `site_key` relationship is missing.
- **Every corporation in check 8 shows the whole scheme's Safeguard figures:** the `corporation_key` relationship from `fct_safeguard_facility` is missing.
- **A facility count is blank:** more than one year is in context. Facility counts are one year at a time.

## 6. Report pages

Four pages, one per question a sustainability or finance team would ask.

| Page | Question | Visuals |
|---|---|---|
| **1. Corporate trend and coverage** | Is reported scope 1 falling, and how much of the national total does the table cover? | Cards for the latest year (`dim_year[part2_role]` = latest): `Corporate Scope 1 (t)`, `Corporate Scope 1 Change On Year %`, `Corporations Reporting`, `Top 10 Share Of Corporate Scope 1 %`. Line chart: `year_label` by `Corporate Scope 1 (t)` and `Corporate Scope 1 Counted Once (t)`. Line chart: `year_label` by `Scope 1 Coverage Of National Total %` and `Scope 1 Coverage Counted Once %`. Table: `latest_size_band` with `Corporations Reporting`, `Corporate Scope 1 (t)`, `Share Of Corporate Scope 1 %`, filtered to the latest year. |
| **2. Who is cutting** | Who made the fall since the 2018-19 peak, and how much is companies entering and leaving the table? | Column chart: `part2_group` by `Corporate Scope 1 Change Start To Latest (t)` (entered, in both years, left: the bridge from Part 2). Slicer: `part2_group`. Table: `corporation_label`, `Corporate Scope 1 Start (t)`, `Corporate Scope 1 Latest (t)`, `Corporate Scope 1 Change Start To Latest (t)`, `Corporate Scope 1 Change Start To Latest %`, sorted by the change. Line chart for the selected corporation: `year_label` by `Corporate Scope 1 (t)`. |
| **3. Safeguard sectors and states** | Which sectors and states are above their baselines? | Slicer: `year_label`, filtered to `dim_year[has_safeguard_table]` = true, single select. Table by `sector`: `Safeguard Facilities`, `Covered Emissions (t)`, `Methane Share Of Covered %`, `Gap To Baseline (t)`, `Facilities Above Baseline`, `Shortfall (t)`, `Shortfall Share Of Scheme %`, `Covered Emissions Change On Year %`, `Baseline Change On Year %`. Bar chart by `state`: `Covered Share Of Scheme %` and `Shortfall Share Of Scheme %`. Cards: `Facilities Above Baseline %`, `ACCU Share Of Units Surrendered %`, `SMCs Issued`. |
| **4. Corporations and their Safeguard facilities** | Which corporations carry the shortfall, and how much of their scope 1 is under a facility baseline? | Slicer: `year_label` as on page 3. Table by `corporation_label`: `Safeguard Facilities`, `Covered Emissions (t)`, `Shortfall (t)`, `Headroom (t)`, `Shortfall Share Of Scheme %`, `Share Of Scope 1 At Safeguard Facilities %`, sorted by shortfall. Table for the selected corporation by `site_name`, `sector` and `state`: `Covered Emissions (t)`, `Baseline (t)`, `Gap To Baseline (t)`. |

Add a text box on each page with the caveats that travel with the numbers:

- Page 1: corporations below the publication threshold are not in the table; coverage starts in 2014-15, the first year with a stated national total; the "counted once" lines are blank when one corporation is selected. Energy is only comparable from 2013-14 on (`dim_year[net_energy_comparable]`): the column's meaning changes before then.
- Page 2: a corporation entering or leaving the table is a change in who reports, not a cut or a rise in emissions. Genuity's cut is mostly Callide C moving to another corporation's report (Part 2); the model shows it as published.
- Page 3: the sector change compares all of a sector's facilities in each year, so facilities entering and leaving the scheme count. Facility counts need one year in the slicer. Sector and state slicers do not filter the corporate measures.
- Page 4: shares are of the whole scheme, including the "not linked" member (7.9% of covered emissions in 2024-25). A share of scope 1 above 100% (two corporation-years: QGC Midstream in 2023-24 and OneSteel in 2024-25) may mean a facility changed control during the year or a report was resubmitted between the two tables' publication dates; neither table says which. Electricity generators show little at Safeguard facilities because grid-connected power stations come under a sector-wide baseline, not facility baselines.

## 7. Save and share

- Save as `powerbi/nger_corporate_emissions.pbix`. (If the Power BI Project preview feature is turned on, saving as `.pbip` stores the model as text files, which show up better in git diffs.)
- Export a screenshot of each page to `powerbi/screenshots/` (PNG) so the README can show the report without Power BI.

## Refreshing with a newer year

When the CER publishes a new year, add its files to `nger/source.py` (the corporate and RTC tables to `_SPECS`, the power-station table to `_GEN_SPECS`, the Safeguard table to `_SG_SPECS`), each with its URL, SHA-256 and size. Then:

```bash
python scripts/download_data.py           # downloads the new files and checks every file against its pinned hash
python scripts/fetch_national_totals.py   # the CER's stated national totals, if the new year's page is out
python scripts/profile_report.py && python scripts/changes_report.py && python scripts/safeguard_report.py
python scripts/export_powerbi.py          # Parquet + manifest, read back and checked
python scripts/powerbi_checks.py          # new CHECKS.md
pytest -q
```

Before refreshing Power BI, read `results/safeguard_unlinked.csv`: a new responsible emitter is only linked to a corporation by name or by a hand-checked link in `data/reference/safeguard_emitter_links.csv`, each with its evidence. Then **Home → Refresh** in Power BI. The latest year moves by itself: `dim_year[part2_role]` marks the newest year in `nger/source.py` as latest, and the start year is recomputed as the recent peak in published corporate scope 1 (Part 1).
