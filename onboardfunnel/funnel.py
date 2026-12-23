"""Funnel analysis with SQL (SQLite) plus pandas for medians."""

import sqlite3
from pathlib import Path

import pandas as pd

from .config import STEP_LABELS

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def _query(events: pd.DataFrame, name: str) -> pd.DataFrame:
    sql = (SQL_DIR / f"{name}.sql").read_text()
    with sqlite3.connect(":memory:") as con:
        events.to_sql("events", con, index=False)
        return pd.read_sql_query(sql, con)


def step_funnel(events: pd.DataFrame) -> pd.DataFrame:
    """Reached, moved on and dropped per step, with rates and median time."""
    f = _query(events, "step_funnel")
    started = int(f.loc[f["step_index"] == 0, "reached"].iloc[0])
    f["label"] = f["step"].map(STEP_LABELS)
    f["step_conversion"] = (f["moved_on"] / f["reached"]).round(4)
    f["share_of_starts_lost"] = (f["dropped"] / started).round(4)
    f["cumulative_reach"] = (f["reached"] / started).round(4)
    med = (
        events[events["step"] != "submitted"]
        .groupby("step")["seconds_on_step"]
        .median()
    )
    f["median_seconds"] = f["step"].map(med).round(1)
    sub = f["step"] == "submitted"
    f.loc[sub, ["moved_on", "dropped", "step_conversion", "share_of_starts_lost"]] = [
        f.loc[sub, "reached"].iloc[0],
        0,
        1.0,
        0.0,
    ]
    return f[
        [
            "step_index",
            "step",
            "label",
            "reached",
            "moved_on",
            "dropped",
            "step_conversion",
            "share_of_starts_lost",
            "cumulative_reach",
            "median_seconds",
        ]
    ]


def segment_dropoff(events: pd.DataFrame) -> pd.DataFrame:
    return _query(events, "segment_dropoff")


def largest_friction(funnel: pd.DataFrame) -> dict:
    """The step that loses the most applicants, as a share of all starts."""
    steps = funnel[funnel["step"] != "submitted"]
    row = steps.loc[steps["share_of_starts_lost"].idxmax()]
    return {
        "step": row["step"],
        "label": row["label"],
        "dropped": int(row["dropped"]),
        "share_of_starts_lost": float(row["share_of_starts_lost"]),
        "step_conversion": float(row["step_conversion"]),
        "median_seconds": float(row["median_seconds"]),
    }


def readiness_gap(segments: pd.DataFrame, step: str) -> dict:
    """Drop rate at a step for applicants with and without documents ready."""
    s = segments[segments["step"] == step]
    out = {}
    for ready, grp in s.groupby("documents_ready"):
        out[int(ready)] = round(float(grp["dropped"].sum() / grp["reached"].sum()), 4)
    return {"ready": out.get(1), "not_ready": out.get(0)}


def completion_time(events: pd.DataFrame) -> pd.Series:
    """Total seconds per applicant who submitted."""
    done = events.loc[events["step"] == "submitted", "applicant_id"]
    t = events[events["applicant_id"].isin(done)].groupby("applicant_id")["seconds_on_step"].sum()
    return t
