"""Recompute trial classifications from archived JSONL with the source oracle."""
import collections
import json
from pathlib import Path
from pilot import evaluate

ROOT = Path(__file__).resolve().parent

def audit(path):
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        trial = json.loads(line)
        initial = {int(k): v for k, v in trial["initial"].items()}
        final = {int(k): v for k, v in trial["final"].items()}
        records = [tuple(row) for row in trial["records"]]
        expected = trial["expected_success_count"]
        result = evaluate(trial["scenario"], initial, trial["requests"],
                          trial["responses"], final, records, expected,
                          422 if trial.get("invalid") else 409)
        if result["classification"] != trial["classification"]:
            raise AssertionError(f"Mismatch in {path}: {trial}")
        rows.append(trial)
    print(path, len(rows), collections.Counter(x["classification"] for x in rows))
    return len(rows)

if __name__ == "__main__":
    for name in ("results/trials.jsonl", "results/unforced_trials.jsonl",
                 "reproduction/results/trials.jsonl",
                 "reproduction/results/unforced_trials.jsonl"):
        p = ROOT / name
        if p.is_file():
            audit(p)
