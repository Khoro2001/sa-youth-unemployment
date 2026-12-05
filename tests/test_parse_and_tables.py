import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import parse, pipeline  # noqa: E402


def test_quarter_labels():
    assert parse.quarter_from_label("Jul-Sep 2026") == (pd.Timestamp("2026-09-30"), "2026 Q3")
    assert parse.quarter_from_label("Jan-Mar 2008")[1] == "2008 Q1"
    assert parse.quarter_from_label("Thousand") is None


def _sheet():
    rows = [
        ["Table 2.2: Labour force characteristics by age group", None, None],
        [None, "Apr-Jun 2026", "Jul-Sep 2026"],
        [None, "Thousand", "Thousand"],
        ["15-24 years", None, None],
        ["Population 15-24 years", 100.0, 100.0],
        ["Labour Force", 30.0, 30.0],
        ["Employed", 12.0, 10.0],
        ["Unemployed", 18.0, 20.0],
        ["Outside the Labour Force", 70.0, 70.0],
        ["Key rates in relation to the working-age population", None, None],
        ["Employed / population ratio (Absorption)", 12.0, 10.0],
        ["LU1- Unemployment rate", 60.0, 66.7],
        ["25-34 years", None, None],
        ["Population 25-34 years", 100.0, 100.0],
        ["Labour Force", 70.0, 70.0],
        ["Employed", 42.0, 40.0],
        ["Unemployed", 28.0, 30.0],
        ["Outside the Labour Force", 30.0, 30.0],
        ["For all values of 10 000 or lower the sample size is too small", None, None],
    ]
    return pd.DataFrame(rows)


def test_parse_sheet_sections_and_subheadings():
    long = parse.parse_sheet(_sheet(), "Table2.2")
    assert set(long.section) == {"15-24 years", "25-34 years"}       # 'Key rates…' is not a section
    assert long.quarter.nunique() == 2


def test_absorption_not_confused_with_employed():
    assert pipeline._indicator_column("Employed / population ratio (Absorption)") == "absorption_rate"
    assert pipeline._indicator_column("Employed") == "employed_k"
    assert pipeline._indicator_column("LU1- Unemployment rate") == "unemployment_rate"


def test_youth_rate_is_pooled_from_counts_not_averaged():
    long = parse.parse_sheet(_sheet(), "Table2.2")
    age = pipeline.age_table(long)
    youth = age[(age.age_group == "15-34") & (age.quarter == "2026 Q3")].iloc[0]
    # (20 + 30) / (30 + 70) = 50%, not the average of 66.7% and 42.9%
    assert youth.unemployment_rate == pytest.approx(50.0)
    assert youth.absorption_rate == pytest.approx(25.0)
