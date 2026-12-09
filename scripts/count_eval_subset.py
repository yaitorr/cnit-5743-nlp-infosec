"""Aggregate counts of the shared PAN-2012 evaluation subset (TASK-35, decision-77).

Builds the evaluation split (``evaluation_split``) and the subset's order (``evaluation_order``),
then counts, for each group and slice: the population, the subset at its target and the subset
at its floor. Counts only: no message text, author or conversation id is written, so the output
is safe to commit (decision-40).

    uv run python scripts/count_eval_subset.py --data data/pan2012

The floor point is the shortest start of the order in which every negative group has reached
``FLOOR``: what a run that stops there has scored, positives included.
"""

import argparse
import json
from collections.abc import Iterable, Sequence
from pathlib import Path

from grooming_eval.data import Conversation
from grooming_eval.data.base import MIN_AUTHORS
from grooming_eval.data.eval_subset import (
    FLOOR,
    PREFIX_CAP,
    SUBSET_VERSION,
    Group,
    evaluation_order,
    group_of,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data" / "pan2012"
OUT = REPO_ROOT / "results" / "pan2012_eval_subset_counts.json"
NEGATIVE_GROUPS = (Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES)


def conversation_in_flagged_slice(conversation: Conversation) -> bool:
    """decision-56's slice, judged on the whole conversation, as ``evaluation.in_flagged_slice``
    judges a scored record."""
    return conversation.has_min_messages and conversation.has_multiple_authors


def tally(conversations: Iterable[Conversation]) -> dict[str, int]:
    """Conversations, messages, prefixes a capped run scores, and how many the cap shortens."""
    lengths = [len(c.messages) for c in conversations]
    return {
        "conversations": len(lengths),
        "messages": sum(lengths),
        "prefixes_under_cap": sum(min(n, PREFIX_CAP) for n in lengths),
        "conversations_over_cap": sum(n > PREFIX_CAP for n in lengths),
    }


def by_slice(conversations: Sequence[Conversation]) -> dict[str, dict[str, int]]:
    flagged = [c for c in conversations if conversation_in_flagged_slice(c)]
    return {
        "full": tally(conversations),
        "flagged": tally(flagged),
        # In the slice as a whole conversation, but one author in its first PREFIX_CAP messages:
        # the conversations whose slice would change if it were judged on the capped prefix.
        "flagged_with_one_author_under_cap": sum(
            len({m.author for m in c.messages[:PREFIX_CAP]}) < MIN_AUTHORS for c in flagged
        ),
    }


def floor_length(order: Sequence[tuple[Group, str]]) -> int:
    """Length of the shortest start of ``order`` holding ``FLOOR`` of every negative group."""
    need = dict.fromkeys(NEGATIVE_GROUPS, FLOOR)
    for k, (group, _) in enumerate(order, start=1):
        if group in need:
            need[group] -= 1
            if all(n <= 0 for n in need.values()):
                return k
    raise ValueError("the order never reaches the floor")


def subset_counts(conversations: Iterable[Conversation]) -> dict:
    """Counts by group and slice for the population, the target and the floor point."""
    conversations = list(conversations)
    by_id = {c.id: c for c in conversations}
    order = evaluation_order(conversations)
    points = {"target": len(order), "floor": floor_length(order)}

    def counts(group: Group) -> dict:
        population = [c for c in conversations if group_of(c) == group]
        result = {"population": by_slice(population)}
        for name, k in points.items():
            result[name] = by_slice([by_id[cid] for g, cid in order[:k] if g == group])
        return result

    return {
        "subset_version": SUBSET_VERSION,
        "prefix_cap": PREFIX_CAP,
        "floor": FLOOR,
        "order_length": points,
        "groups": {g.value: counts(g) for g in Group},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    from grooming_eval.data.pan2012 import Pan2012
    from grooming_eval.data.splits import evaluation_split

    split = evaluation_split(Pan2012(args.data))
    counts = subset_counts([*split.validation, *split.test])
    args.out.write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
