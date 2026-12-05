"""Write a two-page briefing note from the latest key findings.

The briefing is regenerated with every data refresh, so its numbers always match the
latest Stats SA release. The recommendations are tied to the evidence they rest on.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def _neet_extremes(processed: Path) -> tuple[list, list]:
    n = pd.read_csv(processed / "neet_quarterly.csv")
    q = n["quarter_end"].max()
    p = n[(n.quarter_end == q) & (n.age_band == "15-34") & (n.dimension == "Province")].sort_values("neet_rate")
    top = p.tail(3)[::-1][["category", "neet_rate"]].values.tolist()
    low = p.head(1)[["category", "neet_rate"]].values.tolist()
    return top, low


def write_briefing(f: dict, path: Path) -> None:
    processed = Path(path).resolve().parents[1] / "data" / "processed"
    top, low = _neet_extremes(processed)
    change = f["youth_15_34_unemployment_rate"] - f["youth_15_34_rate_year_ago"]
    direction = "up" if change > 0 else "down"
    top_txt = ", ".join(f"{p} ({r:.1f}%)" for p, r in top)
    text = f"""# Briefing note: Youth unemployment in South Africa, {f['quarter']}

*Prepared from Stats SA's Quarterly Labour Force Survey. Figures update automatically with each release.*

---

## The headline

**{f['youth_15_34_unemployment_rate']:.1f}% of young people (15–34) in the labour force are unemployed**,
{direction} {abs(change):.1f} percentage points from a year ago and up from {f['youth_15_34_rate_2008']:.1f}% in 2008.
That is **{f['unemployed_youth_15_34_millions']:.1f} million young people**, {f['youth_share_of_unemployed_pct']:.0f}% of everyone
who is unemployed. For comparison, the rate for adults aged 35–64 is {f['adult_35_64_unemployment_rate']:.1f}%.

The youngest are hit hardest: **{f['youth_15_24_unemployment_rate']:.1f}%** of 15–24-year-olds in the labour force
are unemployed ({f['youth_15_24_expanded_rate']:.1f}% on the expanded definition, which includes discouraged work-seekers),
and only **{f['youth_15_24_absorption_rate']:.1f}%** of all 15–24-year-olds have a job.

## Key evidence

| Indicator | Latest |
|---|---|
| Youth unemployment rate (15–34) | {f['youth_15_34_unemployment_rate']:.1f}% |
| Unemployment rate, 15–24 | {f['youth_15_24_unemployment_rate']:.1f}% |
| Unemployment rate, 25–34 | {f['age_25_34_unemployment_rate']:.1f}% |
| National unemployment rate (official / expanded) | {f['national_unemployment_rate']:.1f}% / {f['national_expanded_rate']:.1f}% |
| Young people (15–34) not in employment, education or training (NEET) | {f['neet_15_34_rate']:.1f}% |
| Unemployed for a year or longer | {f['long_term_share_pct']:.1f}% of the unemployed |
| Unemployed who have never worked (new entrants) | {f['new_entrant_share_pct']:.1f}% of the unemployed |
| Unemployment rate: incomplete secondary / matric / tertiary | {f['rate_secondary_not_completed']:.1f}% / {f['rate_secondary_completed']:.1f}% / {f['rate_tertiary']:.1f}% |
| Province with the highest / lowest unemployment rate | {f['highest_province'][0]} ({f['highest_province'][1]:.1f}%) / {f['lowest_province'][0]} ({f['lowest_province'][1]:.1f}%) |

**What the evidence says**

1. **The problem is getting in, not staying in.** {f['new_entrant_share_pct']:.0f}% of unemployed people (all ages) have never had
   a job, and {f['long_term_share_pct']:.0f}% have been looking for a year or more. Getting a first foothold is the main barrier.
2. **Education protects, but a matric alone is not enough.** Across all ages, the unemployment rate falls from
   {f['rate_secondary_not_completed']:.1f}% without a matric to {f['rate_secondary_completed']:.1f}% with one, and to
   {f['rate_tertiary']:.1f}% with a tertiary qualification. {f['share_unemployed_without_matric_pct']:.0f}% of the unemployed did not finish school.
3. **Where you live matters.** Unemployment ranges from {f['lowest_province'][1]:.1f}% in {f['lowest_province'][0]} to
   {f['highest_province'][1]:.1f}% in {f['highest_province'][0]}. Youth NEET rates are highest in {top_txt},
   against {low[0][1]:.1f}% in {low[0][0]}.

## Recommendations

1. **Make the first job easier to get.** With nearly half of the unemployed never having worked, prioritise
   programmes that create first work experience: paid internships and learnerships, incentives that reduce the cost
   of hiring a first-time worker, and public employment schemes that give young people a verifiable track record.
2. **Keep young people learning, with a second chance to finish school.** The {f['rate_secondary_not_completed'] - f['rate_tertiary']:.0f}-point gap
   between those without a matric and graduates argues for reducing drop-out, expanding second-chance matric
   programmes, and growing TVET and short occupational qualifications linked to employer demand.
3. **Target the provinces where young people are most disconnected.** Direct place-based youth programmes,
   transport support for work-seekers, and local job-matching services first to the provinces with the highest NEET rates:
   {top_txt}.

---
*Definitions: "youth" follows the South African definition (15–34). The official unemployment rate counts people who
looked for work in the past four weeks; the expanded rate also counts discouraged work-seekers. NEET = not in employment,
education or training. Source: Statistics South Africa, P0211 Quarterly Labour Force Survey, {f['quarter']} (trends workbook).*
"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
