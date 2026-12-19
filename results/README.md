# Archived experiment data

The original trial-level JSONL files are retained in the verified supplementary evidence ZIP, **not yet stored here**:

- `results/trials.jsonl` — 492 original controlled cases.
- `results/unforced_trials.jsonl` — 120 original exploratory cases.
- `reproduction/results/trials.jsonl` — 492 independently rerun cases.
- `reproduction/results/unforced_trials.jsonl` — 120 independently rerun exploratory cases.

The aggregate summaries and environment metadata committed here were transcribed from that archived evidence. `SHA256SUMS.txt` is the **manifest of the separate original archive**, not a manifest for the current Git repository. Some repository files (including this README and audit.py) have changed from the archived copies; the original archived checksums should not be applied to them. To validate original records, obtain `concurrency_pilot_verified.zip` and run its included `audit.py`. Do not claim the repository alone provides the complete historical trial records.

New runs created by `python pilot.py` and `python unforced.py` will create fresh files at the paths above; those new runs should not be substituted for the original data.
