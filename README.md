# Côte d'Ivoire insurance data

Côte d'Ivoire's life and non-life insurers, from the yearbooks of FANAF (the federation of African insurers). Part of a set of country repositories that share one structure with the Kenya data.

**Explorer:** https://claude.ai/artifact/ERifsTtmzmN7gWUEi9kgkA

**Country profile:** [COUNTRY_PROFILE.md](COUNTRY_PROFILE.md) has the main indicators, premium by class and every insurer's premium for the latest two years, in local currency and US dollars. The explorer's Country profile page shows the same for every year, and `data/processed/country_profile.csv` holds the table. Rebuild with `python tools/country_profile.py`.

**Registered companies:** the explorer lists insurers and reinsurers by year on one page, and brokers and other licensed firms on another, one type at a time. `reference/register.csv` holds the names as printed, with the source; `reference/register_counts.csv` holds the numbers the regulator (or insurers' federation) published; `data/processed/register.csv` is the joined table. The `basis` column says where a name comes from: `register` is a printed list for that year, `filings` or `returns` means the insurer reported figures for the year (used when no list is available, so a licensed company that did not report is missing), and `licence_date` means the year was worked out from the licence date on a later list (so companies that have since closed are missing). Individual agents are counted, not named. Rebuild with `python tools/register.py`.

**Filled gaps (asterisk):** for a year with no published list of a type of company, a company is added when it is on both the last list before the gap and the first list after it. These rows have the basis `filled` and carry an asterisk in the explorer. Gaps longer than two years are left empty; the limit is in `reference/register_options.csv`. A firm that joined or left inside the gap is missing, so the filled number is a minimum. An insurer left off a published list is also added if it reported figures for that year and is in the data before and after. Filled rows are never used to work out who joined or left. No year qualifies so far.

## What is here

13 FANAF yearbooks (figures for 2006 to 2024) and FANAF's market brochure for 2019 to 2023. Each insurer has a page with premium and claims by class, commission, expenses, reinsurance, profit and solvency margin. `tools/fanaf.py` reads the pages of any FANAF country, so Senegal, Cameroon, Gabon, Burkina Faso and others can be added from the same files.

11,324 values on standard lines, 49 insurers, 2006 to 2024.

| File | What it is |
|---|---|
| `reference/figures.csv` | Every figure taken from the reports, with file, page and table |
| `data/processed/life_consolidated.xlsx` | Everything for Excel |
| `data/processed/life_annual_by_company.csv` | Per insurer, year and line: premium, claims, ratios, share, rank |
| `data/processed/life_market_by_line.csv` | The market per year and line |
| `data/processed/life_standard.csv.gz` | Every value on standard lines, in local currency and US$ |
| `data/raw/` | The source reports, with links and checksums in `manifest.csv` |
| `validation/` | Checks and coverage |

File names keep the `life_` prefix used in the Kenya repository; the `line` column gives the segment (`nl_` = non-life).

## Read this before using the data

- Source: 13 FANAF yearbooks from 2007 to 2024, with one page per insurer (premium and claims by class, other key figures) and a market page from the insurers' association ASA-CI. The regulator's own market reports are no longer online.
- 2019 has market totals only (rounded to CFAF 0.1bn): the yearbook that holds it could not be downloaded.
- Not every insurer files. The market totals are complete; insurers add up to 90% or more of them in most years, but only about 70% in 2022 and 75 to 80% in 2018. NSIA Vie, Yako, Wafa and GNA are missing for 2022. Market shares use the printed market total where there is one.
- Risk loss ratio for life: benefits paid divided by gross premium, by class. For group life (death, endowment and riders) this is close to a claims ratio. It is benefits paid in the year, not incurred, and gross of reinsurance.
- To 2008 the yearbooks split life into 'grande branche', group and capitalisation only, so individual and group life include savings in 2006 to 2008.
- Non-life claims by class are gross incurred claims (charges de sinistres). Net claims, net earned premium and the net ratios are worked out for each insurer's and the market's total by taking off the reinsurers' share, where printed (from 2011).
- Life net premium is gross premium less ceded premium. Management expenses are 'frais generaux' and later 'autres charges de l'exercice'.
- SanlamAllianz's 2023 is Sanlam plus Allianz, as the 2024 yearbook prints it, so 2023 and 2024 compare. To 2022 the two are separate, so the step up in 2023 is the merger, not growth.
- AMSA prints the same premium for 2008, 2009 and 2010, and SMA Vie for 2009 and 2010, which suggests repeated returns.
- Where a yearbook and the next one print different figures for a year, the figure printed for the year itself is used.
- Renamed insurers are one line. Most renames are proven by the yearbooks, which print the same premium under both names. Schiba and other new insurers appear only once they file.

## Checks

| Check | Pass |
|---|---|
| A year's figure agrees with the next report's prior-year column (2%) | 4104 of 4282 |
| Classes add up to the insurer's or market's total | 423 of 424 |

The misses are small gaps inside the yearbooks: a figure for one year printed differently a year later, or an insurer whose classes do not add up to its total.

## Rebuild

```bash
pip install -r requirements.txt
python tools/build_figures.py   # reads data/raw into reference/figures.csv (needs poppler-utils)
./run_all.sh                    # figures.csv to all outputs
python -m pytest -q tests
```

To add a report: put it in `data/raw/`, add its tables to `tools/build_figures.py`, and run the three commands. Figures are the regulator's; check them against the source page before relying on one.
