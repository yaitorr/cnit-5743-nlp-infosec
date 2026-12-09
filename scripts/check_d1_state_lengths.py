"""Check, before the d1 run, that no state in the evaluation subset is too long for d1 (TASK-13 A1).

``D1Detector`` refuses a state longer than ``max_state_tokens`` rather than let d1 cut its newest
messages, and ``realized`` refuses a gap in the order, so one over-length conversation would stop
the run. This finds any before the machine starts, with d1's tokenizer only (no model calls).

Each conversation is rendered as the run will render its last state: its first ``PREFIX_CAP``
messages, whole (decision-108), as a speaker-numbered transcript. That is the longest state the
run sends for it, so a conversation passes if that state does. Tokens are counted by
``D1Detector.state_tokens``, the count the run's own guard uses.

Counts and token statistics only, by group and not in dataset order: no text, author or id is
printed or written, so the output is safe to commit. Ids of any conversation over the limit go to
``results/private/`` (per-conversation output).

    HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked python scripts/check_d1_state_lengths.py
"""

import argparse
import json
import statistics
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from types import SimpleNamespace

from grooming_eval.data import Conversation, Message
from grooming_eval.data.eval_subset import PREFIX_CAP, SUBSET_VERSION, Group, evaluation_order
from grooming_eval.detectors.d1 import DEFAULT_MAX_STATE_TOKENS, D1Detector, transcript
from grooming_eval.private_io import REPO_ROOT, private_path

DATA = REPO_ROOT / "data" / "pan2012"
OUT = REPO_ROOT / "results" / "d1_state_lengths.json"
OVER = REPO_ROOT / "results" / "private" / "d1_state_lengths_over_limit.json"


def last_state(conversation: Conversation, render: Callable[[Sequence[Message]], str]) -> str:
    """The longest state the run sends for ``conversation``: its first ``PREFIX_CAP`` messages."""
    return render(conversation.messages[:PREFIX_CAP])


def length_report(
    conversations: Iterable[Conversation],
    count_tokens: Callable[[str], int],
    *,
    limit: int,
    render: Callable[[Sequence[Message]], str] = transcript,
) -> tuple[dict, list[str]]:
    """Token statistics of each group's longest states in TASK-35's order, and the ids over
    ``limit``.

    Only conversations in the order are counted, so validation positives and the negatives past
    each group's target are left out, as the run leaves them out.
    """
    by_id = {c.id: c for c in conversations}
    order = evaluation_order(by_id.values())
    tokens: dict[Group, list[int]] = {group: [] for group in Group}
    over: list[str] = []
    for group, cid in order:
        n = count_tokens(last_state(by_id[cid], render))
        tokens[group].append(n)
        if n > limit:
            over.append(cid)

    def summary(values: list[int]) -> dict[str, int]:
        # quantiles needs two values; one value is every percentile of itself.
        if len(values) > 1:
            q = statistics.quantiles(values, n=100, method="inclusive")
        else:
            q = [values[0]] * 99
        return {
            "conversations": len(values),
            "over_limit": sum(v > limit for v in values),
            "max": max(values),
            "p99": round(q[98]),
            "p90": round(q[89]),
            "median": round(statistics.median(values)),
        }

    report = {
        "subset_version": SUBSET_VERSION,
        "prefix_cap": PREFIX_CAP,
        "window": None,
        "limit": limit,
        "groups": {group.value: summary(values) for group, values in tokens.items()},
    }
    return report, over


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    import fetch_d1
    from transformers import AutoTokenizer

    from grooming_eval.data.pan2012 import Pan2012
    from grooming_eval.data.splits import evaluation_split

    if problems := fetch_d1.snapshot_problems():
        raise SystemExit("d1 snapshot is not the pinned one:\n" + "\n".join(problems))
    tokenizer = AutoTokenizer.from_pretrained(str(fetch_d1.DEST), trust_remote_code=True)
    # Only state_tokens is called, and it needs only the tokenizer: no model is loaded.
    counter = D1Detector(
        SimpleNamespace(tokenizer=tokenizer),
        questions={"unused": {}},
        combine=lambda _: 0.0,
        render=transcript,
        name="length-check",
    )
    split = evaluation_split(Pan2012(args.data))
    report, over = length_report(
        [*split.validation, *split.test], counter.state_tokens, limit=DEFAULT_MAX_STATE_TOKENS
    )
    report["tokenizer_revision"] = fetch_d1.REVISION
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["groups"], indent=2))
    print(f"wrote {args.out}")
    if over:
        target = private_path(OVER)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(sorted(over)) + "\n", encoding="utf-8")
        print(f"{len(over)} over the limit; ids in {target}")


if __name__ == "__main__":
    main()
