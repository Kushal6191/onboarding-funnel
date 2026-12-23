from dataclasses import replace

import pandas as pd
import pytest

from onboardfunnel.config import STEPS, FunnelAssumptions
from onboardfunnel.funnel import completion_time, largest_friction, readiness_gap, segment_dropoff, step_funnel
from onboardfunnel.simulate import continue_probability, simulate_events

SMALL = FunnelAssumptions(applicants=3000)


@pytest.fixture(scope="module")
def events():
    return simulate_events(SMALL)


def test_simulation_is_deterministic():
    a = simulate_events(SMALL)
    b = simulate_events(SMALL)
    pd.testing.assert_frame_equal(a, b)


def test_every_applicant_starts_and_steps_are_contiguous(events):
    assert events["applicant_id"].nunique() == SMALL.applicants
    for _, g in events.groupby("applicant_id"):
        idx = g["step_index"].tolist()
        assert idx == list(range(len(idx)))
        # only the last row can be a non-completion
        assert g["completed_step"].iloc[:-1].eq(1).all()


def test_submitted_rows_are_terminal(events):
    sub = events[events["step"] == "submitted"]
    assert (sub["seconds_on_step"] == 0).all()
    assert (sub["completed_step"] == 1).all()


def test_funnel_conservation(events):
    f = step_funnel(events)
    assert f["step"].tolist() == list(STEPS)
    reached = f["reached"].tolist()
    moved = f["moved_on"].tolist()
    # moved on from step k equals reached at step k + 1
    assert moved[:-1] == reached[1:]
    assert (f["reached"] == f["moved_on"] + f["dropped"]).all()
    assert f["share_of_starts_lost"].sum() + f["cumulative_reach"].iloc[-1] == pytest.approx(1.0, abs=1e-3)


def test_sql_matches_pandas(events):
    f = step_funnel(events).set_index("step")
    by_pandas = events.groupby("step").size()
    for step in STEPS:
        assert f.loc[step, "reached"] == by_pandas[step]


def test_largest_friction_is_a_document_step(events):
    fr = largest_friction(step_funnel(events))
    assert fr["step"] in ("identity_check", "address_proof")


def test_readiness_gap_direction(events):
    seg = segment_dropoff(events)
    for step in ("identity_check", "address_proof"):
        gap = readiness_gap(seg, step)
        assert gap["not_ready"] > gap["ready"]


def test_segments_sum_to_funnel(events):
    seg = segment_dropoff(events)
    f = step_funnel(events).set_index("step")
    for step, g in seg.groupby("step"):
        assert g["reached"].sum() == f.loc[step, "reached"]
        assert g["dropped"].sum() == f.loc[step, "dropped"]


def test_completion_time_only_counts_submitters(events):
    t = completion_time(events)
    assert len(t) == (events["step"] == "submitted").sum()
    assert (t > 0).all()


def test_continue_probability_penalties():
    a = FunnelAssumptions()
    ready_desktop = continue_probability(a, "address_proof", False, True)
    unready_mobile = continue_probability(a, "address_proof", True, False)
    assert unready_mobile < ready_desktop
    assert continue_probability(a, "personal_details", True, False) == a.base_continue["personal_details"]


@pytest.mark.parametrize(
    "change",
    [
        {"applicants": 10},
        {"share_mobile": 1.5},
        {"share_documents_ready": -0.1},
        {"log_sigma": 0},
        {"unready_time_multiplier": 0.5},
        {"mobile_document_penalty": 1.0},
        {"base_continue": {"start": 0.9}},
        {"unready_document_penalty": {"personal_details": 0.2}},
    ],
)
def test_invalid_assumptions_rejected(change):
    with pytest.raises(ValueError):
        simulate_events(replace(FunnelAssumptions(), **change))
