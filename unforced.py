"""Exploratory client-synchronized follow-up: faulty references, no internal barrier."""
import asyncio
import collections
import csv
import json
import random
from pilot import SCENARIOS, REPS, OUT, trial

async def main():
    configurations = [(s, "faulty", "concurrent_unforced", w, n, r)
                      for s in SCENARIOS for w in ("contended", "sufficient")
                      for n in (2, 8) for r in range(REPS)]
    random.Random(1730).shuffle(configurations)
    rows = []
    OUT.mkdir(exist_ok=True)
    with (OUT / "unforced_trials.jsonl").open("w") as f:
        for args in configurations:
            row = await trial(*args)
            rows.append(row)
            f.write(json.dumps(row, sort_keys=True) + "\n")
    groups = collections.defaultdict(list)
    for row in rows:
        groups[(row["scenario"], row["workload"], row["width"])].append(row)
    with (OUT / "unforced_summary.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["scenario", "workload", "width", "trials",
                         "violations", "passes", "progress_failures",
                         "indeterminate", "unexpected"])
        for key, group in sorted(groups.items()):
            c = collections.Counter(x["classification"] for x in group)
            result = (*key, len(group), c["violation"], c["pass"],
                      c["progress_failure"], c["indeterminate"],
                      sum(x["unexpected"] for x in group))
            writer.writerow(result)
            print(result)
    print("Total", len(rows), "requests",
          sum(len(x["requests"]) for x in rows),
          dict(collections.Counter(x["classification"] for x in rows)))

if __name__ == "__main__":
    asyncio.run(main())
