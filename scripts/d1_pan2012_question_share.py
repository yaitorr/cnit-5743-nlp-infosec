"""Post-hoc diagnostic: how often each d1 question answers yes, by group, on PAN-2012.

Run after the test read (TASK-13), to tell a pipeline bug from a real failure; it changes nothing in
the frozen alert rule. For each question and group (test positives, test negatives, validation
negatives) it writes the share of scored conversations whose highest P(yes) over their prefixes
reaches 0.5, the share whose last-prefix P(yes) does, and the median highest P(yes). Aggregates
only, in ``results/d1_pan2012_question_share.json``; it reads this checkout's combined cache.

    uv run python scripts/d1_pan2012_question_share.py [--data PATH]
"""

import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import d1_pan2012_results as results
import run_d1_pan2012

from grooming_eval.d1_results import COMBINED_CACHE
from grooming_eval.d1_run import Status, read_combined
from grooming_eval.private_io import REPO_ROOT

OUT = REPO_ROOT / "results" / "d1_pan2012_question_share.json"
YES_AT = 0.5


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=run_d1_pan2012.DATA)
    args = parser.parse_args(argv)
    _, expect, _ = results.expected(args.data)
    question_ids = list(expect["question_ids"])
    highest: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    last: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    labels: dict[str, Counter[bool]] = defaultdict(Counter)
    with read_combined(COMBINED_CACHE, expect=expect) as (_, records):
        for r in records:
            labels[r.group][r.label] += 1
            if r.status is not Status.SCORED or not r.p_yes:
                continue
            for i, q in enumerate(question_ids):
                column = [row[i] for row in r.p_yes]
                highest[q][r.group].append(max(column))
                last[q][r.group].append(column[-1])
    document = {
        "post_hoc": True,
        "yes_at": YES_AT,
        "labels": {g: {str(k).lower(): n for k, n in c.items()} for g, c in labels.items()},
        "questions": {
            q: {
                group: {
                    "n_scored": len(values),
                    "share_highest_yes": round(sum(p >= YES_AT for p in values) / len(values), 4),
                    "share_last_yes": round(
                        sum(p >= YES_AT for p in last[q][group]) / len(values), 4
                    ),
                    "median_highest": round(statistics.median(values), 3),
                }
                for group, values in by_group.items()
            }
            for q, by_group in highest.items()
        },
    }
    OUT.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")
    print(f"written to {OUT.name}")


if __name__ == "__main__":
    main()
