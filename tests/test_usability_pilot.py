from math import comb
from pathlib import Path

import pandas as pd
import pytest

from onboardfunnel.pilot import PilotPlan, applicants_needed_for_time, n_per_arm_proportion, n_per_arm_speedup
from onboardfunnel.usability import exact_two_sided_binomial, score, validate_sessions

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = pd.read_csv(ROOT / "data" / "usability_sample.csv")


def test_template_has_required_columns():
    cols = pd.read_csv(ROOT / "data" / "usability_template.csv").columns
    for c in ("tester_id", "flow", "order", "submitted", "seconds"):
        assert c in cols


def test_sample_is_labelled_as_sample():
    assert SAMPLE["notes"].str.contains("SAMPLE").all()


def test_sample_score_values():
    s = score(SAMPLE)
    assert (s["testers"], s["successes_a"], s["successes_b"]) == (8, 6, 7)
    assert (s["discordant_b_only"], s["discordant_a_only"]) == (2, 1)
    assert s["paired_completions"] == 5
    assert s["median_seconds_a"] == 701 and s["median_seconds_b"] == 561
    assert s["median_speedup"] == pytest.approx(1 - 561 / 701, abs=1e-4)
    assert s["meets_success_target"] is True
    assert s["meets_speed_target"] is False  # 19.97% is just short of 20%


def test_exact_binomial_known_values():
    assert exact_two_sided_binomial(0, 0) == 1.0
    assert exact_two_sided_binomial(5, 5) == pytest.approx(2 / 32)
    assert exact_two_sided_binomial(4, 8) == pytest.approx(1.0)
    expected = sum(comb(8, i) for i in (0, 1, 7, 8)) / 256
    assert exact_two_sided_binomial(7, 8) == pytest.approx(expected)


def test_validation_rejects_missing_flow():
    with pytest.raises(ValueError):
        validate_sessions(SAMPLE[~((SAMPLE["tester_id"] == "T1") & (SAMPLE["flow"] == "B"))])


def test_validation_rejects_bad_values():
    bad = SAMPLE.copy()
    bad.loc[0, "submitted"] = 2
    with pytest.raises(ValueError):
        validate_sessions(bad)
    bad = SAMPLE.copy()
    bad.loc[0, "seconds"] = 0
    with pytest.raises(ValueError):
        validate_sessions(bad)
    bad = SAMPLE.copy()
    bad.loc[0, "flow"] = "C"
    with pytest.raises(ValueError):
        validate_sessions(bad)


def test_validation_rejects_uncounterbalanced_order():
    bad = SAMPLE.copy()
    bad["order"] = bad["flow"].map({"A": 1, "B": 2})
    with pytest.raises(ValueError):
        validate_sessions(bad)


def test_proportion_sample_size_reference():
    # Fleiss formula, p0 = 0.5, p1 = 0.6, alpha 0.05, power 0.8 -> 388 per arm
    assert n_per_arm_proportion(0.5, 0.6) == 388


def test_sample_size_grows_with_power():
    assert n_per_arm_proportion(0.47, 0.52, PilotPlan(power=0.9)) > n_per_arm_proportion(0.47, 0.52)


def test_speedup_sample_size():
    n = n_per_arm_speedup(0.2, 0.35)
    assert 30 <= n <= 50
    assert n_per_arm_speedup(0.1, 0.35) > n


def test_applicants_needed_for_time():
    assert applicants_needed_for_time(39, 0.5) == 78


@pytest.mark.parametrize(
    "call",
    [
        lambda: n_per_arm_proportion(0.5, 0.5),
        lambda: n_per_arm_proportion(0, 0.2),
        lambda: n_per_arm_speedup(1.2, 0.3),
        lambda: n_per_arm_speedup(0.2, 0),
        lambda: applicants_needed_for_time(10, 0),
        lambda: n_per_arm_proportion(0.4, 0.5, PilotPlan(alpha=0.7)),
    ],
)
def test_pilot_input_validation(call):
    with pytest.raises(ValueError):
        call()
