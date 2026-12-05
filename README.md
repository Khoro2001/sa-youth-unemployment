# Youth Unemployment in South Africa

**An automated labour-market analysis and policy briefing built on Stats SA's Quarterly Labour Force Survey (QLFS).**

Every week a GitHub Actions pipeline checks Stats SA for the newest QLFS release. It downloads the official trends workbook (2008 to the latest quarter), parses more than a dozen formatted tables into tidy datasets, recalculates the headline youth indicators, and rewrites a short policy briefing. The live dashboard and the Power BI report both read the refreshed data.

🔗 **Live dashboard:** https://khoro2001.github.io/sa-youth-unemployment/
📄 **Policy briefing (auto-generated):** [docs/briefing.md](docs/briefing.md)

![Dashboard overview](docs/images/dashboard_overview.png)

---

## Key findings (2026 Q3)

| Indicator | Value |
|---|---|
| Youth (15–34) unemployment rate | **47.3%**, up from 43.7% a year ago and 32.7% in 2008 |
| Unemployment rate, ages 15–24 | **63.6%** (expanded definition: 72.7%) |
| Unemployment rate, ages 25–34 | 41.4% |
| Unemployment rate, adults 35–64 | 24.2% |
| National unemployment rate | 33.7% (expanded: 44.0%) |
| Unemployed young people (15–34) | **4.97 million**, 58% of all unemployed |
| 15–24s who have a job (absorption rate) | **9.8%**, fewer than 1 in 10 |
| Youth not in employment, education or training (NEET) | 35.7% of 15–24s, 44.7% of 15–34s |
| Lowest / highest provincial unemployment rate | Western Cape 19.4% / Eastern Cape 44.3% |
| Unemployment rate by education (all ages) | Tertiary 18.6% · Matric 36.2% · No matric 40.9% |
| Unemployed people without a matric | 45.5% |
| Unemployed for a year or more | **80.3%** |
| Unemployed people who have never worked | 44.3% |

*All figures come from the latest QLFS release and update automatically each quarter. Rates follow the official (narrow) definition unless marked "expanded".*

### What the data says

1. **Youth unemployment is structural, not cyclical.** The youth rate has climbed almost 15 percentage points since 2008, while the adult rate has stayed far lower. A young South African is roughly twice as likely to be unemployed as an adult aged 35–64.
2. **The problem is getting in, not staying in.** Four in five unemployed people have been looking for a year or more, and more than four in ten have never had a job. The labour market is closed to first-time workers.
3. **Education helps, but a matric is not enough.** The gap between matric and no matric is small (36% vs 41%). Tertiary education roughly halves the risk.
4. **Geography matters.** The Eastern Cape's rate is more than double the Western Cape's. Youth NEET rates in the Northern Cape, North West and KwaZulu-Natal are above 50%.

The [policy briefing](docs/briefing.md) turns these numbers into three recommendations. It is rewritten by the pipeline on every refresh, so the figures in it always match the data.

---

## Architecture

```
 Stats SA website                GitHub Actions (weekly, Tuesday)
 ─────────────────               ──────────────────────────────────────────────
 QLFS Trends 2008–YYYYQq.xlsx ──► download.py  find newest release, save raw file
                                     │
                                     ▼
                                  parse.py     read formatted "block" sheets:
                                     │          quarter headers, section rows,
                                     │          indented sub-rows, footnotes
                                     ▼
                                  pipeline.py  build 5 tidy tables + derived
                                     │          15–34 / 35–64 groups + KPIs
                                     ▼
                                  briefing.py  write docs/briefing.md
                                     │
                                     ▼
                                  pytest  ──►  commit data/processed/ to main
                                                       │
                           ┌───────────────────────────┴──────────────────────┐
                           ▼                                                  ▼
               GitHub Pages dashboard                          Power BI report (PBIP)
               docs/index.html (Chart.js)                      reads the same CSVs
```

### Pipeline steps

| Step | File | What it does |
|---|---|---|
| Extract | `src/download.py` | Stats SA renames the trends file every quarter. The downloader works backwards from the current quarter until it finds the newest published workbook, then records the release in `data/raw/release.txt`. |
| Parse | `src/parse.py` | The workbook is formatted for printing, not for analysis. The parser finds each table's row of quarter labels, keeps track of section headings and indented sub-rows (for example "Youth 15–24" under "Unemployment rate"), skips notes and footnotes, and converts labels like "Jul-Sep 2026" into a real quarter-end date. |
| Transform | `src/pipeline.py` | Builds five tidy tables. Age groups 15–34 and 35–64 are not published directly, so they are **re-derived from the underlying counts** (unemployed ÷ labour force), not by averaging rates. Indicator names are matched longest-first so "Labour absorption rate" is never mistaken for "Employed". |
| Report | `src/briefing.py` | Writes the policy briefing from the latest figures, with wording chosen so each claim matches what the data actually measures (for example, education figures are labelled "all ages"). |
| Test | `tests/` | Checks quarter parsing, that derived youth rates match published totals, that rates stay between 0 and 100, and that every table covers the latest quarter. |
| Publish | `.github/workflows/pipeline.yml` | Runs the whole chain on a schedule and commits refreshed data as `github-actions[bot]`. The dashboard and Power BI report pick it up automatically. |

---

## Data model

Five tables, one row per category per quarter, from 2008 Q1 to the latest quarter.

| Table | Grain | Main columns |
|---|---|---|
| `age_quarterly` | Age group × quarter | population, labour force, employed, unemployed, unemployment / expanded / absorption / participation rates |
| `province_quarterly` | Province or metro × quarter | Same labour-force measures, plus `area_type` (Province / Metro) |
| `neet_quarterly` | Age band × group × quarter | NEET rate by sex, population group and province, for 15–24 and 15–34 |
| `education_quarterly` | Education level × quarter | Employed, unemployed, unemployment rate, share of all unemployed |
| `unemployed_profile_quarterly` | Quarter | Job losers, new entrants, long-term unemployed and their shares |

Counts are in thousands, as published by Stats SA. Full column definitions are in [docs/data_dictionary.md](docs/data_dictionary.md), and the calculation rules are in [docs/methodology.md](docs/methodology.md).

---

## Power BI report

The report is stored as a **Power BI Project (PBIP)**, so the semantic model (TMDL) and report pages (PBIR) are version-controlled as text and the whole report can be reviewed in a pull request. Each table loads directly from this repository's CSV files, so a data refresh in Power BI always pulls the pipeline's latest output.

| Page | Visuals |
|---|---|
| **Overview** | KPI cards (youth rate, 15–24 rate, absorption, NEET); unemployment rate by age since 2008; latest unemployment vs absorption by age |
| **Where** | Unemployment by province and by metro; youth NEET rate by province |
| **Who** | Unemployment by education level; youth NEET by sex and population group |
| **Duration** | Long-term unemployment card; long-term and never-worked shares over time |

DAX measures use a "latest quarter" pattern (`CALCULATE(MAX(quarter_end), ALL(table))`), so the cards always show the newest release without manual filtering. The report uses a custom theme (`powerbi/theme.json`) that matches the web dashboard.

---

## Tech stack

| Area | Tools |
|---|---|
| Data source | Statistics South Africa Quarterly Labour Force Survey (QLFS) trends workbook |
| Language | Python 3.12 |
| Data processing | pandas, openpyxl (parsing print-formatted Excel), requests |
| Testing | pytest |
| Automation | GitHub Actions (weekly scheduled check for new releases) |
| Reporting | Auto-generated Markdown policy briefing |
| Dashboard | HTML, CSS and JavaScript with Chart.js and PapaParse, hosted on GitHub Pages |
| BI | Power BI Project (PBIP): TMDL semantic model, PBIR report, DAX measures |

---

## Repository structure

```
sa-youth-unemployment/
├── src/
│   ├── download.py        # find and download the newest QLFS trends workbook
│   ├── parse.py           # turn formatted Excel blocks into tidy rows
│   ├── pipeline.py        # build tables, derive youth groups, compute KPIs
│   └── briefing.py        # write the policy briefing
├── tests/                 # pytest checks on parsing and outputs
├── data/
│   ├── raw/               # latest Stats SA workbook + release marker
│   └── processed/         # tidy CSVs and key_findings.json (refreshed weekly)
├── docs/
│   ├── index.html         # live dashboard (GitHub Pages)
│   ├── briefing.md        # auto-generated policy briefing
│   ├── methodology.md
│   ├── data_dictionary.md
│   └── images/
├── powerbi/
│   ├── SAYouthUnemployment.pbip
│   ├── SAYouthUnemployment.SemanticModel/   # TMDL model + DAX measures
│   ├── SAYouthUnemployment.Report/          # PBIR report pages
│   ├── build_pbip.py      # generates the project from a single definition
│   └── theme.json
└── .github/workflows/pipeline.yml
```

---

## Skills demonstrated

- **Industry and labour-market analysis:** turning an official statistical release into findings and policy recommendations
- **Messy-source data engineering:** parsing print-formatted Excel with nested headings, footnotes and changing file names
- **Correct statistical aggregation:** re-deriving rates from counts rather than averaging percentages
- **Automation:** a scheduled, self-updating pipeline with tests that block bad data from being published
- **Power BI:** a version-controlled semantic model, DAX "latest period" measures and a multi-page report
- **Web dashboards:** a static, no-server dashboard on GitHub Pages
- **Writing for decision-makers:** an auto-generated briefing that keeps the numbers and the narrative in sync

---

## Source and licence

Data: Statistics South Africa, *Quarterly Labour Force Survey* (P0211), trends workbook 2008 to the latest quarter. Stats SA data is used with attribution. This project is not affiliated with Stats SA.

Code: MIT licence. See [LICENSE](LICENSE).
