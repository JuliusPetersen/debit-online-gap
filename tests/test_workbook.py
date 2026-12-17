"""Recalculate the Excel model with the `formulas` package and compare it with analysis/bank_model.py.

Run: .venv/bin/python -m pytest -q tests
"""
import json
import pathlib
import sys

import formulas
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import bank_model as bm  # noqa: E402

XLSX = ROOT / "public" / "downloads" / "debit-online-gap-model.xlsx"
FACTS = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())


@pytest.fixture(scope="module")
def solved():
    model = formulas.ExcelModel().loads(str(XLSX)).finish()
    sol = model.calculate()
    out = {}
    for key, value in sol.items():
        ref = key.split("]")[-1].replace("'", "").upper()  # e.g. RESULTS!B5
        v = value.value[0][0] if hasattr(value, "value") else value
        out[ref] = v
    return out


def cell(solved, ref):
    return solved[ref.upper()]


@pytest.mark.parametrize("col,scenario", [("B", "low"), ("C", "base"), ("D", "high")])
def test_results_match_python(solved, col, scenario):
    py = bm.scenario(scenario)
    assert cell(solved, f"RESULTS!{col}5") == pytest.approx(py["payments"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}6") == pytest.approx(py["value_eur"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}11") == pytest.approx(py["net_eur"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}14") == pytest.approx(py["uplift_vs_baseline"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}15") == pytest.approx(py["per_customer_after"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}17") == pytest.approx(py["adopters"], rel=1e-9)
    assert cell(solved, f"RESULTS!{col}18") == pytest.approx(py["net_per_adopter_eur"], rel=1e-9)


def test_pilot_sample_size(solved):
    assert cell(solved, "PILOT!B12") == bm.pilot_sample_size()


def test_all_checks_pass(solved):
    checks = {k: v for k, v in solved.items() if k.startswith("CHECKS!B")}
    assert checks, "no checks found"
    assert all(bool(v) for v in checks.values()), checks


def test_country_shares_match_facts(solved):
    # Germany is the second row of the sorted country table (Netherlands is lowest).
    assert cell(solved, "COUNTRIES!J6") == pytest.approx(FACTS["de_online_share_n"], rel=1e-9)
    assert cell(solved, "COUNTRIES!M6") == pytest.approx(FACTS["de_remote_debit_per_capita_2025"], rel=1e-9)
