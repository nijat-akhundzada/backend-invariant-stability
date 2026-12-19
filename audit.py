"""Re-evaluate every archived trial against the independent state oracle."""
import json
import collections
from pathlib import Path

from pilot import evaluate, oracle_checks

assert oracle_checks() == 6
for folder in [Path("results"), Path("reproduction/results")]:
    for path in sorted(folder.glob("*trials.jsonl")):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        counts = collections.Counter()
        for record in rows:
            result = evaluate(
                record["scenario"],
                {int(k): v for k, v in record["initial"].items()},
                record["requests"],
                record["responses"],
                {int(k): v for k, v in record["final"].items()},
                [tuple(item) for item in record["records"]],
                record["expected_success_count"],
                422 if record["invalid"] else 409,
            )
            assert all(record[key] == value for key, value in result.items())
            counts[record["scenario"], record["variant"],
                   record["mode"], record["classification"]] += 1
        print(path, len(rows), "requests",
              sum(len(record["requests"]) for record in rows))
        for item in sorted(counts.items()):
            print(item)
