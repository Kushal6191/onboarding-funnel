"""Sample size for a future randomized pilot of the redesigned flow.

Two outcomes:
* completion rate (start -> submitted), two-sided two-proportion z-test;
* completion time among completers, compared on the log scale, where a
  relative speed-up r means a difference of log(1 - r) in mean log time.
"""

from dataclasses import dataclass
from math import ceil, log, sqrt
from statistics import NormalDist

_Z = NormalDist()


def _z(p: float) -> float:
    return _Z.inv_cdf(p)


@dataclass(frozen=True)
class PilotPlan:
    alpha: float = 0.05
    power: float = 0.80

    def validate(self) -> None:
        if not 0 < self.alpha < 0.5 or not 0.5 < self.power < 1:
            raise ValueError("alpha must be in (0, 0.5) and power in (0.5, 1)")


def n_per_arm_proportion(p0: float, p1: float, plan: PilotPlan = PilotPlan()) -> int:
    """Applicants per arm to detect completion moving from p0 to p1."""
    plan.validate()
    if not (0 < p0 < 1 and 0 < p1 < 1) or p0 == p1:
        raise ValueError("p0 and p1 must differ and lie strictly between 0 and 1")
    za, zb = _z(1 - plan.alpha / 2), _z(plan.power)
    pbar = (p0 + p1) / 2
    num = za * sqrt(2 * pbar * (1 - pbar)) + zb * sqrt(p0 * (1 - p0) + p1 * (1 - p1))
    return ceil((num / (p1 - p0)) ** 2)


def n_per_arm_speedup(speedup: float, log_sd: float, plan: PilotPlan = PilotPlan()) -> int:
    """Completers per arm to detect a relative cut in median time."""
    plan.validate()
    if not 0 < speedup < 1 or log_sd <= 0:
        raise ValueError("speedup must be in (0, 1) and log_sd > 0")
    delta = abs(log(1 - speedup))
    za, zb = _z(1 - plan.alpha / 2), _z(plan.power)
    return ceil(2 * ((za + zb) * log_sd / delta) ** 2)


def applicants_needed_for_time(completers_per_arm: int, completion_rate: float) -> int:
    """Starts per arm so that enough applicants finish to test time."""
    if not 0 < completion_rate <= 1:
        raise ValueError("completion_rate must be in (0, 1]")
    return ceil(completers_per_arm / completion_rate)
