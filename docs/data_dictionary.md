# Data dictionary

All tables are in `data/processed/` and are rebuilt by the pipeline every week. Counts are in thousands.


## age_quarterly

600 rows · 2008 Q1 to 2026 Q3

| Column | Type | Description |
|---|---|---|
| `age_group` | str | Age band (15-24, 25-34, ..., plus derived 15-34, 35-64 and 15-64 totals) |
| `quarter_end` | str | Last day of the survey quarter |
| `quarter` | str | Quarter label, e.g. 2026 Q3 |
| `absorption_rate` | float64 | Employed / population (%) |
| `employed_k` | float64 | Employed (thousands) |
| `expanded_unemployment_rate` | float64 | Includes discouraged work-seekers (%) |
| `labour_force_k` | float64 | Employed + unemployed (thousands) |
| `not_economically_active_k` | float64 | Not in the labour force (thousands) |
| `participation_rate` | float64 | Labour force / population (%) |
| `population_k` | float64 | Working-age population (thousands) |
| `unemployed_k` | float64 | Unemployed, official definition (thousands) |
| `unemployment_rate` | float64 | Unemployed / labour force (%) |
| `is_youth` | bool | True for age bands within 15-34 |
| `sort_order` | int64 | Display order |

## education_quarterly

525 rows · 2008 Q1 to 2026 Q3

| Column | Type | Description |
|---|---|---|
| `education` | str | Highest level of education completed |
| `quarter_end` | str | Last day of the survey quarter |
| `quarter` | str | Quarter label, e.g. 2026 Q3 |
| `employed_k` | float64 | Employed (thousands) |
| `not_economically_active_k` | float64 | Not in the labour force (thousands) |
| `unemployed_k` | float64 | Unemployed, official definition (thousands) |
| `unemployment_rate` | float64 | Unemployed / labour force (%) |
| `share_of_unemployed_pct` | float64 | This education level's share of all unemployed (%) |
| `sort_order` | int64 | Display order |

## neet_quarterly

1,824 rows · 2012 Q3 to 2026 Q3

| Column | Type | Description |
|---|---|---|
| `age_band` | str | NEET age band: 15-24 or 15-34 |
| `dimension` | str | Breakdown: All, Sex, Population group or Province |
| `category` | str | Value within the breakdown (e.g. Female, Gauteng, All youth) |
| `quarter_end` | str | Last day of the survey quarter |
| `quarter` | str | Quarter label, e.g. 2026 Q3 |
| `neet_rate` | float64 | Share not in employment, education or training (%) |

## province_quarterly

1,118 rows · 2008 Q1 to 2026 Q3

| Column | Type | Description |
|---|---|---|
| `area` | str | Province or metro name |
| `quarter_end` | str | Last day of the survey quarter |
| `quarter` | str | Quarter label, e.g. 2026 Q3 |
| `absorption_rate` | float64 | Employed / population (%) |
| `employed_k` | float64 | Employed (thousands) |
| `expanded_unemployment_rate` | float64 | Includes discouraged work-seekers (%) |
| `labour_force_k` | float64 | Employed + unemployed (thousands) |
| `not_economically_active_k` | float64 | Not in the labour force (thousands) |
| `participation_rate` | float64 | Labour force / population (%) |
| `population_k` | float64 | Working-age population (thousands) |
| `unemployed_k` | float64 | Unemployed, official definition (thousands) |
| `unemployment_rate` | float64 | Unemployed / labour force (%) |
| `area_type` | str | Province or Metro |

## unemployed_profile_quarterly

75 rows · 2008 Q1 to 2026 Q3

| Column | Type | Description |
|---|---|---|
| `quarter_end` | str | Last day of the survey quarter |
| `quarter` | str | Quarter label, e.g. 2026 Q3 |
| `job_losers_k` | float64 | Unemployed who lost a job (thousands) |
| `long_term_unemployed_k` | float64 | Looking for 1 year or more (thousands) |
| `new_entrants_k` | float64 | Never worked before (thousands) |
| `unemployed_k` | float64 | Unemployed, official definition (thousands) |
| `long_term_share_pct` | float64 | Long-term unemployed / unemployed (%) |
| `new_entrant_share_pct` | float64 | New entrants / unemployed (%) |

## key_findings.json

Headline figures for the latest quarter, used by the dashboard KPI cards and the briefing.

