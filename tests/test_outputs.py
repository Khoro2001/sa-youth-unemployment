"""Checks on the published tables. They run after the pipeline and block bad data from being committed."""
import json
import pathlib

import pandas as pd
import pytest

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "processed"
TABLES = ["age_quarterly", "province_quarterly", "neet_quarterly", "education_quarterly", "unemployed_profile_quarterly"]
pytestmark = pytest.mark.skipif(not (OUT / "key_findings.json").exists(), reason="pipeline has not run yet")


@pytest.mark.parametrize("name", TABLES)
def test_rates_are_percentages(name):
    df = pd.read_csv(OUT / f"{name}.csv")
    rate_cols = [c for c in df.columns if c.endswith("_rate") or c.endswith("_pct")]
    for c in rate_cols:
        s = df[c].dropna()
        assert s.between(0, 100).all(), f"{name}.{c} outside 0-100"


@pytest.mark.parametrize("name", TABLES)
def test_every_table_has_latest_quarter(name):
    latest = json.loads((OUT / "key_findings.json").read_text())["quarter"]
    assert latest in set(pd.read_csv(OUT / f"{name}.csv").quarter)


def test_derived_total_matches_published_national_rate():
    age = pd.read_csv(OUT / "age_quarterly.csv")
    prov = pd.read_csv(OUT / "province_quarterly.csv")
    derived = age[age.age_group == "15-64"].set_index("quarter").unemployment_rate
    national = prov[prov.area == "South Africa"].set_index("quarter").unemployment_rate
    common = derived.index.intersection(national.index)
    assert len(common) > 0
    assert (derived[common] - national[common]).abs().max() <= 0.2
