import shutil
from pathlib import Path

from onboardfunnel.report import build

ROOT = Path(__file__).resolve().parent.parent


def test_report_matches_committed(tmp_path):
    for d in ("data", "sql"):
        shutil.copytree(ROOT / d, tmp_path / d)
    build(tmp_path)
    for name in ("report.md", "funnel.csv", "segment_dropoff.csv", "funnel.svg"):
        assert (tmp_path / "evaluation" / name).read_text() == (ROOT / "evaluation" / name).read_text(), name


def test_report_states_data_is_synthetic():
    text = (ROOT / "evaluation" / "report.md").read_text()
    assert "synthetic" in text and "SAMPLE" in text
