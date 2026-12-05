# Methodology

## Source

All figures come from Statistics South Africa's **Quarterly Labour Force Survey (QLFS, P0211)**. The pipeline uses the *QLFS Trends 2008–YYYYQq* workbook, which Stats SA republishes every quarter with the full history from 2008 Q1. Using the trends file means past quarters are always the latest revised figures.

## Definitions

| Term | Definition (Stats SA) |
|---|---|
| Youth | People aged 15–34. Tables also show 15–24 and 25–34 separately. |
| Unemployed (official) | Did not work in the reference week, actively looked for work in the past four weeks, and could start within a week. |
| Expanded unemployment | Official unemployed plus discouraged work-seekers (want to work but have stopped looking). |
| Unemployment rate | Unemployed ÷ labour force × 100. |
| Absorption rate | Employed ÷ working-age population × 100. The share of an age group that has a job. |
| Participation rate | Labour force ÷ working-age population × 100. |
| NEET | Not in employment, education or training, as a share of the age group's population. |
| Long-term unemployed | Unemployed and looking for work for one year or more. |
| New entrants | Unemployed people who have never worked before. |

## Derived age groups

Stats SA publishes counts for 15–24, 25–34, 35–44, 45–54 and 55–64. The pipeline builds **15–34** and **35–64** by adding up the published counts (labour force, employed, unemployed, population) and then calculating each rate from those totals.

Rates are never averaged. Averaging the 15–24 and 25–34 rates would give each group equal weight, even though the 25–34 labour force is much larger. The test suite checks that the derived 15–64 rate matches the published national rate.

## Parsing the workbook

Each sheet is a print-formatted table:

1. Find the row of quarter labels (for example "Jan-Mar 2008" … "Jul-Sep 2026") and convert each label to a quarter-end date.
2. Treat rows with no values as section headings, so that indented rows below them get the right parent (for example "15–24" under "Unemployment rate").
3. Skip notes, sources and footnotes.
4. Match indicator names longest-first, so "Labour absorption rate" is not matched by the shorter "Employed".

The **Non-metro** rows in the metro table are dropped. They are a remainder, not a place.

## Checks before publishing

The workflow runs `pytest` after building the tables and only commits data if every check passes:

- quarter labels parse to the correct dates;
- every rate is between 0 and 100;
- each table includes the latest quarter;
- derived totals match published totals.

## Limitations

- The QLFS is a sample survey. Quarter-to-quarter changes of less than about one percentage point may not be statistically significant.
- Education and job-history breakdowns in the trends workbook cover **all ages**, not only youth. The briefing labels them that way.
- Stats SA revises population weights from time to time. Because the trends file is reloaded in full each quarter, past values can change slightly between releases.
