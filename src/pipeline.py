"""Build the youth unemployment analysis tables from the QLFS trends workbook."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .parse import parse_workbook

log = logging.getLogger("pipeline")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

INDICATORS = {  # QLFS label prefix -> column
    "Population": "population_k", "Labour Force": "labour_force_k", "Employed": "employed_k",
    "Unemployed": "unemployed_k", "Outside the Labour Force": "not_economically_active_k",
    "Labour force participation rate": "participation_rate", "Employed / population ratio": "absorption_rate",
    "LU1": "unemployment_rate", "LU3": "expanded_unemployment_rate",
}
PROVINCES = ["Western Cape", "Eastern Cape", "Northern Cape", "Free State", "KwaZulu-Natal",
             "North West", "Gauteng", "Mpumalanga", "Limpopo"]
FIXES = {"KwaZulu Natal": "KwaZulu-Natal", "Northen Cape": "Northern Cape", "Balck/African": "Black/African",
         "Western Cape - City of cape Town": "City of Cape Town", "Eastern Cape - Nelson mandela Bay": "Nelson Mandela Bay",
         "Eastern Cape - Buffalo City": "Buffalo City", "Free State - Mangaung": "Mangaung",
         "KwaZulu-Natal - eThekwini": "eThekwini", "Gauteng - Ekurhuleni": "Ekurhuleni",
         "Gauteng - City of Johannesburg": "City of Johannesburg", "Gauteng - City of Tshwane": "City of Tshwane"}
EDUCATION_ORDER = ["No schooling", "Less than primary completed", "Primary completed", "Secondary not completed",
                   "Secondary completed", "Tertiary", "Other"]


def _indicator_column(label: str) -> str | None:
    for prefix, col in sorted(INDICATORS.items(), key=lambda kv: -len(kv[0])):  # longest prefix first
        if label.startswith(prefix):
            return col
    return None


def _wide(block: pd.DataFrame, key: str) -> pd.DataFrame:
    b = block.assign(col=block["indicator"].map(_indicator_column)).dropna(subset=["col"])
    w = b.pivot_table(index=[key, "quarter_end", "quarter"], columns="col", values="value", aggfunc="first").reset_index()
    w.columns.name = None
    return w


def _rates_from_counts(df: pd.DataFrame) -> pd.DataFrame:
    df["unemployment_rate"] = (100 * df["unemployed_k"] / df["labour_force_k"]).round(1)
    df["absorption_rate"] = (100 * df["employed_k"] / df["population_k"]).round(1)
    df["participation_rate"] = (100 * df["labour_force_k"] / df["population_k"]).round(1)
    return df


def age_table(raw: pd.DataFrame) -> pd.DataFrame:
    t = raw[raw.table == "Table2.2"].copy()
    t["age_group"] = t["section"].str.replace(" years", "", regex=False)
    w = _wide(t, "age_group")
    counts = ["population_k", "labour_force_k", "employed_k", "unemployed_k", "not_economically_active_k"]
    derived = []
    for name, bands in {"15-34": ["15-24", "25-34"], "35-64": ["35-44", "45-54", "55-64"]}.items():
        d = w[w.age_group.isin(bands)].groupby(["quarter_end", "quarter"], as_index=False)[counts].sum()
        d["age_group"] = name
        derived.append(_rates_from_counts(d))
    out = pd.concat([w] + derived, ignore_index=True)
    out["is_youth"] = out["age_group"].isin(["15-24", "25-34", "15-34"])
    order = {"15-24": 1, "25-34": 2, "35-44": 3, "45-54": 4, "55-64": 5, "15-34": 6, "35-64": 7, "15-64": 8}
    out["sort_order"] = out["age_group"].map(order)
    return out.sort_values(["sort_order", "quarter_end"]).reset_index(drop=True)


def province_table(raw: pd.DataFrame) -> pd.DataFrame:
    t = raw[raw.table == "Table2.3"].copy()
    t["area"] = t["section"].replace(FIXES)
    t = t[~t["area"].str.contains("Non metro|Non Metro", regex=True)]
    w = _wide(t, "area")
    w["area_type"] = np.select([w.area == "South Africa", w.area.isin(PROVINCES)], ["National", "Province"], "Metro")
    return w.sort_values(["area_type", "area", "quarter_end"]).reset_index(drop=True)


def neet_table(raw: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for table, band in (("Table7b", "15-24"), ("Table7d", "15-34")):
        t = raw[raw.table == table].copy()
        t["category"] = t["indicator"].replace(FIXES)
        sex = {"Both sexes": "All", "Women": "Women", "Men": "Men"}
        groups = ["Black/African", "Coloured", "Indian/Asian", "White"]
        t["dimension"] = np.select(
            [t.category.isin(sex), t.category.isin(groups), t.category.isin(PROVINCES)],
            ["Sex", "Population group", "Province"], None)
        t.loc[t.category == "Both sexes", "category"] = "All youth"
        t = t.dropna(subset=["dimension"])
        frames.append(t.assign(age_band=band).rename(columns={"value": "neet_rate"})
                      [["age_band", "dimension", "category", "quarter_end", "quarter", "neet_rate"]])
    return pd.concat(frames, ignore_index=True)


def education_table(raw: pd.DataFrame) -> pd.DataFrame:
    t = raw[(raw.table == "Table6") & raw.parent.fillna("").str.startswith("Highest level of education")].copy()
    t["status"] = t["parent"].map(lambda p: "employed_k" if p.endswith("employed") and "unemployed" not in p
                                  else "unemployed_k" if p.endswith("unemployed") else "not_economically_active_k")
    w = t.pivot_table(index=["indicator", "quarter_end", "quarter"], columns="status", values="value").reset_index()
    w.columns.name = None
    w = w.rename(columns={"indicator": "education"})
    w["unemployment_rate"] = (100 * w["unemployed_k"] / (w["employed_k"] + w["unemployed_k"])).round(1)
    tot = w.groupby("quarter_end")["unemployed_k"].transform("sum")
    w["share_of_unemployed_pct"] = (100 * w["unemployed_k"] / tot).round(1)
    w["sort_order"] = w["education"].map({e: i for i, e in enumerate(EDUCATION_ORDER)})
    return w.sort_values(["sort_order", "quarter_end"]).reset_index(drop=True)


def unemployed_profile(raw: pd.DataFrame) -> pd.DataFrame:
    t = raw[raw.table == "Table4"]
    pick = {"Unemployed": "unemployed_k", "New entrants": "new_entrants_k", "Job losers": "job_losers_k",
            "Long-term unemployment (1 year and more)": "long_term_unemployed_k"}
    w = (t[t.indicator.isin(pick) & t.section.isna()].drop_duplicates(["indicator", "quarter_end"])
         .pivot_table(index=["quarter_end", "quarter"], columns="indicator", values="value").rename(columns=pick).reset_index())
    w.columns.name = None
    w["long_term_share_pct"] = (100 * w["long_term_unemployed_k"] / w["unemployed_k"]).round(1)
    w["new_entrant_share_pct"] = (100 * w["new_entrants_k"] / w["unemployed_k"]).round(1)
    return w


def key_findings(age, prov, neet, edu, prof) -> dict:
    q = age["quarter_end"].max()
    lab = age.loc[age.quarter_end == q, "quarter"].iloc[0]
    def val(df, filt, col, when=q):
        r = df[filt & (df.quarter_end == when)]
        return None if r.empty or pd.isna(r[col].iloc[0]) else round(float(r[col].iloc[0]), 1)
    year_ago = q - pd.offsets.QuarterEnd(4)
    first = age["quarter_end"].min()
    a = lambda g, col="unemployment_rate", when=q: val(age, age.age_group == g, col, when)
    pv = prov[(prov.area_type == "Province") & (prov.quarter_end == q)].sort_values("unemployment_rate")
    ed = edu[edu.quarter_end == q].set_index("education")
    return {
        "quarter": lab,
        "youth_15_34_unemployment_rate": a("15-34"), "youth_15_34_rate_year_ago": a("15-34", when=year_ago),
        "youth_15_34_rate_2008": a("15-34", when=first),
        "youth_15_24_unemployment_rate": a("15-24"), "age_25_34_unemployment_rate": a("25-34"),
        "adult_35_64_unemployment_rate": a("35-64"), "national_unemployment_rate": a("15-64"),
        "national_expanded_rate": a("15-64", "expanded_unemployment_rate"),
        "youth_15_24_expanded_rate": a("15-24", "expanded_unemployment_rate"),
        "unemployed_youth_15_34_millions": round(a("15-34", "unemployed_k") / 1000, 2),
        "youth_share_of_unemployed_pct": round(100 * a("15-34", "unemployed_k") / a("15-64", "unemployed_k"), 1),
        "youth_15_24_absorption_rate": a("15-24", "absorption_rate"),
        "neet_15_24_rate": val(neet, (neet.age_band == "15-24") & (neet.category == "All youth"), "neet_rate"),
        "neet_15_34_rate": val(neet, (neet.age_band == "15-34") & (neet.category == "All youth"), "neet_rate"),
        "lowest_province": [pv.iloc[0]["area"], round(float(pv.iloc[0]["unemployment_rate"]), 1)],
        "highest_province": [pv.iloc[-1]["area"], round(float(pv.iloc[-1]["unemployment_rate"]), 1)],
        "rate_tertiary": float(ed.loc["Tertiary", "unemployment_rate"]),
        "rate_secondary_completed": float(ed.loc["Secondary completed", "unemployment_rate"]),
        "rate_secondary_not_completed": float(ed.loc["Secondary not completed", "unemployment_rate"]),
        "share_unemployed_without_matric_pct": round(float(ed.loc[["No schooling", "Less than primary completed",
            "Primary completed", "Secondary not completed"], "share_of_unemployed_pct"].sum()), 1),
        "long_term_share_pct": val(prof, prof.quarter_end.notna(), "long_term_share_pct"),
        "new_entrant_share_pct": val(prof, prof.quarter_end.notna(), "new_entrant_share_pct"),
    }


def run() -> dict:
    wb = next(RAW.glob("QLFS_trends_*.xlsx"))
    raw = parse_workbook(wb)
    tables = {
        "age_quarterly": age_table(raw), "province_quarterly": province_table(raw), "neet_quarterly": neet_table(raw),
        "education_quarterly": education_table(raw), "unemployed_profile_quarterly": unemployed_profile(raw),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    findings = key_findings(*tables.values())
    findings["refreshed_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    findings["source_file"] = wb.name
    (OUT / "key_findings.json").write_text(json.dumps(findings, indent=2))
    log.info("Built tables for %s: %s", findings["quarter"], {k: len(v) for k, v in tables.items()})
    from .briefing import write_briefing
    write_briefing(findings, ROOT / "docs" / "briefing.md")
    return findings


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()
