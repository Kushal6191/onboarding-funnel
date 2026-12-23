"""Regenerate every output in evaluation/ from the synthetic data."""

from pathlib import Path

from onboardfunnel.report import build

if __name__ == "__main__":
    r = build(Path(__file__).resolve().parent)
    f = r["friction"]
    print(f"Started {r['started']:,}, submitted {r['submitted']:,} ({r['completion']:.1%})")
    print(f"Largest friction: {f['label']} ({f['share_of_starts_lost']:.1%} of starts lost)")
    print(f"Pilot: {r['n_pilot']:,} applicants per arm")
