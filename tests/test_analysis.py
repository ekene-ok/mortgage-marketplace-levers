"""Run: python -m pytest tests"""
from pathlib import Path
import subprocess
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def headline():
    return pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"].astype(float)


def test_pipeline_reproduces_headline_numbers():
    for script in ["src/generate_data.py", "src/run_analysis.py"]:
        subprocess.run([sys.executable, script], cwd=ROOT, check=True, capture_output=True)
    h = headline()
    assert round(h["net_as_run"]) == 25_920_900
    assert round(h["cap_when_behind_gain"]) == 825_160
    assert round(h["minutes_drop"], 1) == 22.1


def test_cut_when_behind_beats_the_whole_rush_cut_in_every_run():
    h = headline()
    assert h["seeds_when_behind_beats_always"] == 1.0
    assert h["seeds_cap_when_behind_share_positive"] > 0.8
    assert h["seeds_always_cap_share_positive"] < 0.2


def test_shorter_qualification_never_pays():
    h = headline()
    assert h["seeds_short_qual_share_positive"] == 0.0


def test_rush_leads_look_cheap_but_cost_renewals():
    h = headline()
    assert h["spend_per_extra_funded"] < 3200              # cheaper than a funded loan earns
    assert h["extra_renewal_loss"] > h["extra_new_lending_gain"]


def test_faster_first_calls_convert_better():
    st = pd.read_csv(ROOT / "results" / "speed_to_lead.csv")
    assert st.lead_to_submission.is_monotonic_decreasing
