"""What is published must be what was calculated."""

import json
from pathlib import Path

import pytest

from analysis.data import read
from analysis.run import STUDY_DAY, rounded, study
from dashboard.build import build
from extract.bcb import KEYS

ROOT = Path(__file__).resolve().parents[1]
N = json.loads((ROOT / "results/numbers.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
INF, SELIC, LOAN, NEXT = N["inflation"], N["selic"], N["private_payroll"], N["now"]["inflation_expected"]


def flat(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        out.update(flat(v, f"{prefix}{k}.") if isinstance(v, dict) else {prefix + k: v})
    return out


def test_stored_data_has_no_repeated_keys():
    for name, keys in KEYS.items():
        assert not read(name).duplicated(keys).any(), name


def test_study_can_be_repeated():
    """The stored data still gives the published numbers. Revisions by the source may move them a little."""
    now, published = flat(rounded(study(STUDY_DAY)["numbers"])), flat(N)
    assert {k: v for k, v in published.items() if isinstance(v, str)} == {k: v for k, v in now.items() if isinstance(v, str)}
    for k, v in published.items():
        if not isinstance(v, str):
            assert now[k] == pytest.approx(v, abs=0.05), k


def test_dashboard_file_is_current():
    assert json.loads((ROOT / "dashboard/data.json").read_text(encoding="utf-8")) == json.loads(json.dumps(build()))


@pytest.mark.parametrize("text", [
    f"{INF['all']['mae']:.1f} points", f"{INF['all']['bias']:.1f} points", f"{INF['all']['bias_low']:.1f} to {INF['all']['bias_high']:.1f}",
    f"{INF['naive']['mae']:.1f}", f"{INF['target']['mae']:.1f}", f"{INF['range_held']:.0%}", f"{INF['last_ten_years']['mae']:.1f}",
    f"{SELIC['all']['mae']:.1f} points", f"{SELIC['naive']['mae']:.1f}",
    f"{LOAN['late']:.1f}%", f"{LOAN['late'] - LOAN['late_change']:.1f}%", f"{LOAN['rate']:.1f}%", f"{LOAN['rate'] - LOAN['rate_change']:.1f}%",
    f"{NEXT['focus']:.1f}%", f"{NEXT['low']:.1f}% to {NEXT['high']:.1f}%",
])
def test_readme_numbers_come_from_the_results(text):
    assert text in README
