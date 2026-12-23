"""Generate a synthetic event log for the current onboarding flow."""

import numpy as np
import pandas as pd

from .config import DOCUMENT_STEPS, STEPS, FunnelAssumptions


def continue_probability(a: FunnelAssumptions, step: str, mobile: bool, ready: bool) -> float:
    p = a.base_continue[step]
    if step in DOCUMENT_STEPS:
        if not ready:
            p *= 1.0 - a.unready_document_penalty.get(step, 0.0)
        if mobile:
            p *= 1.0 - a.mobile_document_penalty
    return p


def simulate_events(a: FunnelAssumptions | None = None) -> pd.DataFrame:
    """One row per applicant per step reached.

    Columns: applicant_id, device, documents_ready, step, step_index,
    seconds_on_step, completed_step. The last row an applicant reaches has
    completed_step = 0 unless it is 'submitted'.
    """
    a = a or FunnelAssumptions()
    a.validate()
    rng = np.random.default_rng(a.seed)
    mobile = rng.random(a.applicants) < a.share_mobile
    ready = rng.random(a.applicants) < a.share_documents_ready
    rows = []
    for i in range(a.applicants):
        for k, step in enumerate(STEPS):
            if step == "submitted":
                rows.append((i, mobile[i], ready[i], step, k, 0.0, 1))
                break
            median = a.median_seconds[step]
            if step in DOCUMENT_STEPS and not ready[i]:
                median *= a.unready_time_multiplier
            seconds = float(np.round(median * np.exp(rng.normal(0.0, a.log_sigma)), 1))
            went_on = rng.random() < continue_probability(a, step, bool(mobile[i]), bool(ready[i]))
            rows.append((i, mobile[i], ready[i], step, k, seconds, int(went_on)))
            if not went_on:
                break
    df = pd.DataFrame(
        rows,
        columns=[
            "applicant_id",
            "mobile",
            "documents_ready",
            "step",
            "step_index",
            "seconds_on_step",
            "completed_step",
        ],
    )
    df["device"] = np.where(df["mobile"], "mobile", "desktop")
    df["documents_ready"] = df["documents_ready"].astype(int)
    return df.drop(columns="mobile")[
        [
            "applicant_id",
            "device",
            "documents_ready",
            "step",
            "step_index",
            "seconds_on_step",
            "completed_step",
        ]
    ]
