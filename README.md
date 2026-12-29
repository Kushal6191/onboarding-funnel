# Retail banking onboarding funnel

**Problem:** Where do people give up when opening a bank account online, and how would you prove a redesign helps?  
**What I built:** A SQL funnel analysis, a usability test kit and a sized experiment.  
**Result:** Two document steps lose 34.2% of applicants, more than all other steps combined. Proving a 5-point gain needs 1,569 applicants per group.  
**Data:** Synthetic: 20,000 simulated applicants.

![Funnel chart by step](evaluation/funnel.svg)

Project 06 of my engineering management portfolio. The question: **where do applicants abandon a bank's online account opening, and how would you prove a redesign fixes it?**

The project has three parts:

1. **Find the friction.** I simulate an event log for the current flow and analyse it with SQL.
2. **Screen a redesign.** A usability test kit puts eight testers through both flows and scores them with exact small-sample tests.
3. **Size the real test.** I work out how large a randomized pilot needs to be.

> **Data notice.** All applicant data is synthetic and every assumption is in `onboardfunnel/config.py`. No real bank data is used. The usability numbers in the report come from SAMPLE rows, invented only to show how sessions are scored. No real usability sessions have been run yet.

## Headline results (synthetic data)

| | |
|---|---|
| Applicants simulated | 20,000 |
| Submitted applications | 9,371 (46.9%) |
| Largest single drop | ID upload and selfie: 17.6% of all starts lost |
| Both document steps together | 34.2% of starts lost, more than all other steps combined |
| Applicants without documents ready | 28.6% drop at ID upload, vs 12.9% with documents ready |
| Pilot size to detect +5 points completion | 1,569 applicants per arm (alpha 0.05, power 80%) |

The redesign (flow B) puts the document checklist on the first screen, adds save-and-return, and accepts a wider list of address documents.

The full write-up is in [`evaluation/report.md`](evaluation/report.md) and the chart is [`evaluation/funnel.svg`](evaluation/funnel.svg).

## How it works

| Piece | File | What it does |
|---|---|---|
| Assumptions | `onboardfunnel/config.py` | Sets step pass rates, extra drop when documents aren't ready, mobile camera penalty and time distributions. All are validated on load. |
| Simulation | `onboardfunnel/simulate.py` | Creates one row per applicant per step. The seed is fixed, so it is reproducible. |
| SQL analysis | `sql/*.sql`, `onboardfunnel/funnel.py` | Counts step conversion and drop-off by device and document readiness in SQLite, and reports the step that loses the largest share of starts. |
| Usability kit | `onboardfunnel/usability.py`, `data/usability_template.csv` | Puts 8 testers through both flows with the order counterbalanced. Runs an exact McNemar test for submissions and an exact sign test for time. Targets are 7/8 submissions and a 20% faster median. |
| Pilot design | `onboardfunnel/pilot.py` | Sizes a two-proportion test for completion and a log-scale test for completion time. |
| Report | `onboardfunnel/report.py`, `run.py` | Writes `evaluation/report.md`, the CSVs and the SVG chart. |

## Run it

```bash
pip install -r requirements.txt -c constraints.txt
python run.py        # regenerates evaluation/
python -m pytest -q  # 37 tests
```

To score real sessions, fill in `data/usability_template.csv` and pass it to `onboardfunnel.usability.score`.

## What this does not show

- The funnel shape comes from my assumptions, so the friction finding is only as good as those assumptions. With real event data, replace `simulate_events` with a query on the bank's logs.
- Eight testers can screen a design but cannot prove an effect. That is the job of the pilot.
- Figma prototypes of flows A and B are not included yet; this repository holds the analysis and test kit.

## Tools

Python (pandas, NumPy), SQL (SQLite) and pytest, with GitHub Actions running the tests on Python 3.11 to 3.13.

MIT License. Author: Kushal Swaraj Ankush.
