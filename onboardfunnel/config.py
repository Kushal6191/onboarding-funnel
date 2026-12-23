"""Assumptions for the synthetic onboarding funnel.

Everything here is invented for a portfolio exercise. Nothing is taken
from a real bank. The numbers are chosen to be plausible, and each one is
written down so a reviewer can change it and rerun the analysis.
"""

from dataclasses import dataclass, field

STEPS = (
    "start",
    "personal_details",
    "identity_check",
    "address_proof",
    "employment_income",
    "fund_account",
    "submitted",
)

STEP_LABELS = {
    "start": "Start application",
    "personal_details": "Personal details",
    "identity_check": "ID upload and selfie",
    "address_proof": "Proof of address",
    "employment_income": "Employment and income",
    "fund_account": "Fund the account",
    "submitted": "Application submitted",
}

# Steps that ask for a document the applicant may not have at hand.
DOCUMENT_STEPS = ("identity_check", "address_proof")


@dataclass(frozen=True)
class FunnelAssumptions:
    applicants: int = 20_000
    seed: int = 20270524
    share_mobile: float = 0.68
    # Share of applicants who have every document ready when they start.
    share_documents_ready: float = 0.55
    # Base chance of continuing past each step (the step's own friction).
    base_continue: dict = field(
        default_factory=lambda: {
            "start": 0.93,
            "personal_details": 0.95,
            "identity_check": 0.90,
            "address_proof": 0.93,
            "employment_income": 0.96,
            "fund_account": 0.90,
        }
    )
    # Extra drop at a document step when the applicant is not ready.
    unready_document_penalty: dict = field(
        default_factory=lambda: {"identity_check": 0.18, "address_proof": 0.38}
    )
    # Extra drop on mobile at a document step (camera upload is harder).
    mobile_document_penalty: float = 0.04
    # Median seconds spent on each step, and the spread on the log scale.
    median_seconds: dict = field(
        default_factory=lambda: {
            "start": 25,
            "personal_details": 95,
            "identity_check": 150,
            "address_proof": 210,
            "employment_income": 80,
            "fund_account": 120,
        }
    )
    log_sigma: float = 0.55
    # Time multiplier at a document step when the applicant is not ready.
    unready_time_multiplier: float = 2.2

    def validate(self) -> None:
        if self.applicants < 100:
            raise ValueError("applicants must be at least 100")
        for name in ("share_mobile", "share_documents_ready"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1")
        expected = set(STEPS[:-1])
        for name in ("base_continue", "median_seconds"):
            if set(getattr(self, name)) != expected:
                raise ValueError(f"{name} must list every step except 'submitted'")
        for step, p in self.base_continue.items():
            if not 0.0 < p <= 1.0:
                raise ValueError(f"base_continue[{step}] must be in (0, 1]")
        for step, p in self.unready_document_penalty.items():
            if step not in DOCUMENT_STEPS or not 0.0 <= p < 1.0:
                raise ValueError(f"bad unready_document_penalty for {step}")
        if not 0.0 <= self.mobile_document_penalty < 1.0:
            raise ValueError("mobile_document_penalty must be in [0, 1)")
        if self.log_sigma <= 0 or self.unready_time_multiplier < 1:
            raise ValueError("log_sigma must be > 0 and unready_time_multiplier >= 1")
        for step, s in self.median_seconds.items():
            if s <= 0:
                raise ValueError(f"median_seconds[{step}] must be positive")
