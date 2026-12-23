"""Score a moderated usability test that compares two onboarding flows.

Each of eight testers tries both flows (order counterbalanced). A session
row records whether they submitted and how long it took. The scoring is
exact and small-sample: no normal approximations with n = 8.
"""

from math import comb
from statistics import median

import pandas as pd

REQUIRED_COLUMNS = ("tester_id", "flow", "order", "submitted", "seconds")
TARGET_SUCCESSES = 7
TARGET_TESTERS = 8
TARGET_SPEEDUP = 0.20


def validate_sessions(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    if set(df["flow"]) - {"A", "B"}:
        raise ValueError("flow must be 'A' (current) or 'B' (redesign)")
    counts = df.groupby("tester_id")["flow"].apply(lambda s: sorted(s.tolist()))
    bad = counts[counts.apply(lambda x: x != ["A", "B"])]
    if len(bad):
        raise ValueError(f"each tester must try flow A and flow B once: {list(bad.index)}")
    if not df["submitted"].isin([0, 1]).all():
        raise ValueError("submitted must be 0 or 1")
    if (df["seconds"] <= 0).any():
        raise ValueError("seconds must be positive")
    if set(df["order"]) - {1, 2}:
        raise ValueError("order must be 1 or 2")
    if (df.groupby("tester_id")["order"].nunique() != 2).any():
        raise ValueError("each tester must have one session in order 1 and one in order 2")
    first = df[df["order"] == 1]["flow"].value_counts()
    if abs(int(first.get("A", 0)) - int(first.get("B", 0))) > 1:
        raise ValueError("flow order is not counterbalanced")


def exact_two_sided_binomial(k: int, n: int) -> float:
    """Two-sided exact test of k successes out of n against p = 0.5."""
    if n == 0:
        return 1.0
    pk = comb(n, k)
    total = sum(comb(n, i) for i in range(n + 1) if comb(n, i) <= pk)
    return min(1.0, total / 2**n)


def score(df: pd.DataFrame) -> dict:
    validate_sessions(df)
    wide = df.pivot(index="tester_id", columns="flow", values=["submitted", "seconds"])
    n = len(wide)
    succ_a = int(wide["submitted"]["A"].sum())
    succ_b = int(wide["submitted"]["B"].sum())
    # McNemar exact test on discordant pairs.
    b_only = int(((wide["submitted"]["B"] == 1) & (wide["submitted"]["A"] == 0)).sum())
    a_only = int(((wide["submitted"]["A"] == 1) & (wide["submitted"]["B"] == 0)).sum())
    mcnemar_p = exact_two_sided_binomial(b_only, b_only + a_only)
    # Time compared only where the tester submitted with both flows.
    both = wide[(wide["submitted"]["A"] == 1) & (wide["submitted"]["B"] == 1)]
    med_a = median(both["seconds"]["A"]) if len(both) else None
    med_b = median(both["seconds"]["B"]) if len(both) else None
    speedup = None if not med_a else round(1 - med_b / med_a, 4)
    faster = int((both["seconds"]["B"] < both["seconds"]["A"]).sum())
    ties = int((both["seconds"]["B"] == both["seconds"]["A"]).sum())
    sign_p = exact_two_sided_binomial(faster, len(both) - ties)
    return {
        "testers": n,
        "successes_a": succ_a,
        "successes_b": succ_b,
        "discordant_b_only": b_only,
        "discordant_a_only": a_only,
        "mcnemar_exact_p": round(mcnemar_p, 4),
        "paired_completions": int(len(both)),
        "median_seconds_a": med_a,
        "median_seconds_b": med_b,
        "median_speedup": speedup,
        "testers_faster_on_b": faster,
        "sign_test_p": round(sign_p, 4),
        "meets_success_target": succ_b >= TARGET_SUCCESSES and n >= TARGET_TESTERS,
        "meets_speed_target": speedup is not None and speedup >= TARGET_SPEEDUP,
    }
