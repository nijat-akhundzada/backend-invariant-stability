# Backend Invariant Stability — Controlled Reference Pilot

Research artifact for **“Evaluating Business Invariant Violations under Concurrent Backend Operations: A Controlled Pilot Study for AI-Assisted Software Engineering”** by Nijat Akhundzada.

## Scope and research integrity

This repository contains an executable **reference-control pilot**, not a benchmark of independently generated LLM applications. Six deliberately constructed variants compare protected versus faulty transaction ordering across inventory, fixed-slot reservations and synthetic internal transfers. **SQLite** and in-process FastAPI/HTTPX are used; neither PostgreSQL nor production network traffic is tested. No model API is invoked.

The future LLM-generation study described in the manuscript has **not** been executed. Rates observed in intentionally constructed faulty references must not be interpreted as LLM defect prevalence.

## Reproduce

Use Python 3.12+ and a clean virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python pilot.py
python unforced.py
python audit.py
```

The scripts write to `results/`. Keep the archived original JSONL records separate before rerunning, because new runs overwrite those output filenames. Concurrent scheduling, particularly the unforced follow-up, may vary between runs.

## Design

- Three scenarios × two variants × two execution modes × two fixtures × two widths (2 and 8) × 10 repetitions = **480 workload trials**.
- Twelve additional invalid-input checks produce **492 controlled cases**.
- A separate unforced follow-up has 120 faulty-reference concurrent cases.
- Each trial initializes an independent SQLite database.
- The faulty controlled implementation uses a thread barrier between availability checking and the transaction; this is an *intentional reference-only intervention*.
- The protected implementation holds a `BEGIN IMMEDIATE` transaction across read, check, update and operation recording.
- The evaluator independently checks committed state and response-to-record consistency, not merely HTTP response status.

## Original and reproduced findings

| Group | Original | Independent rerun in a changed environment |
|---|---:|---:|
| Sequential violations | 0/240 | 0/240 |
| Protected concurrent violations | 0/120 | 0/120 |
| Faulty controlled concurrent violations | 100/120 | 100/120 |
| Faulty unforced concurrent violations | 97/120 | 75/120 |
| Invalid-input cases passed | 12/12 | 12/12 |
| Oracle self-checks passed | 6/6 | 6/6 |

The unforced difference is descriptive and cannot isolate scheduler effects from changed dependency/runtime versions. The controlled counts are reproducible within these recorded executions; this does not establish general correctness or independent replication by another research group.

## Files and evidence

`pilot.py` implements the reference variants, fixtures, controlled test campaign and separate SQL-state oracle. `unforced.py` implements the exploratory campaign. `audit.py` re-evaluates archived JSONL records using the same oracle. The verified evidence bundle [`evidence/concurrency_pilot_verified.zip`](evidence/concurrency_pilot_verified.zip) contains original and reproduced raw records, CSV summaries, runtime metadata, logs, reproduction code and checksum manifests. Keep the archive and its manifest together when distributing the research.

The repository source code can regenerate a fresh experiment. **The original evidence bundle is stored inside this repository at [`evidence/concurrency_pilot_verified.zip`](evidence/concurrency_pilot_verified.zip). It contains original and reproduced trial-level JSONL records, execution logs, audit reports and checksum manifests. Extract the archive into a separate directory before reviewing its historical data.** Do not treat freshly regenerated output as the historical source data.

## Paper

The latest reviewed PDF manuscript is stored at [`paper/Research_Paper.pdf`](paper/Research_Paper.pdf). It is a controlled reference pilot rather than an evaluation of independently generated LLM services.

## Citation

Akhundzada, N. (2026). *Evaluating Business Invariant Violations under Concurrent Backend Operations: A Controlled Pilot Study for AI-Assisted Software Engineering.* Controlled reference pilot, research manuscript.

## Limitations

Reference applications were deliberately selected; tests cover synthetic cases and a limited invariant oracle. Internal barriers force known faulty schedules. SQLite, ASGI in-process calls and fixed workloads do not generalize directly to PostgreSQL or production deployments. No inferential claim is made about LLM-generated code.
