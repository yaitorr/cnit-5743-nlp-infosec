#!/usr/bin/env python3
"""Run d1 on PAN-2012 (TASK-13): a throwaway smoke run, then the resumable run.

Both run in environment B, offline, with the pinned d1 snapshot fetched (``scripts/fetch_d1.py``):

    HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked python scripts/run_d1_pan2012.py smoke
    caffeinate -dims scripts/supervise_d1_pan2012.sh

* ``smoke``: the first ``SMOKE_SIZE`` validation negatives in their hash order, into a folder of
  their own, then aggregates of what was saved (decision-112). ``--stop-in MINUTES`` stops it
  early, so running it twice tests a resume. Never test conversations, so its scores may be read.
* ``run``: TASK-35's whole order (decision-77) until it ends or ``STOP_AT`` (decision-106), in
  sessions of at most ``SESSION_HOURS`` (decision-126). Refuses to start unless the checkout is
  clean, so the commit it records is the code that ran (decision-112). A session that ends on its
  own window exits with ``SESSION_ENDED``, and the supervisor starts a fresh process, which
  retries the failed conversations first and resumes from what is saved.

The settings are fixed by decisions, not flags: MPS float16 (decision-20), batch size 1 and the
50-message cap (decision-77), question-set version 4 (decision-107), whole prefixes with no window
(decision-108), states over d1's context recorded as unreadable (decision-110). The runner itself
is ``grooming_eval.d1_run`` (decisions 109 and 111). Output is counts, rates and times: never an
id, a score of a test conversation or any text.
"""

from __future__ import annotations

import argparse
import gc
import inspect
import statistics
import subprocess
import sys
import time
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import fetch_d1  # the sibling script: the pinned snapshot's path and its integrity checks

from grooming_eval import questions
from grooming_eval.d1_results import STOP_AT  # decision-106
from grooming_eval.d1_run import StopReason, read_run, run, scoring_provenance
from grooming_eval.data import Conversation
from grooming_eval.data.eval_subset import PREFIX_CAP, SUBSET_VERSION, Group, evaluation_order
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.detectors.d1 import DEFAULT_MAX_STATE_TOKENS, D1Detector, transcript
from grooming_eval.pins import environment_pins
from grooming_eval.private_io import REPO_ROOT

DATA = REPO_ROOT / "data" / "pan2012"
OUT = REPO_ROOT / "results" / "private" / "d1_pan2012"
SMOKE_OUT = REPO_ROOT / "results" / "private" / "d1_pan2012_smoke"

SMOKE_SIZE = 20  # decision-112
DEVICE, DTYPE = "mps", "float16"  # decision-20
BATCH_SIZE = 1  # decision-77, point 6
SESSION_HOURS = 2  # a fresh process at least this often: MPS memory grows (decision-126)
SESSION_ENDED = 75  # exit code (EX_TEMPFAIL): this session's window ended, start a fresh one
FAILURE_STREAK = 76  # exit code: 5 failures in a row; the supervisor tries one fresh process
MS_PER_TOKEN_PER_QUESTION = 0.325  # TASK-35's fit on MPS float16, to compare the smoke run with
PACKAGES = ("torch", "transformers", "numpy")


def attach(
    order: Iterable[tuple[Group, str]], conversations: Iterable[Conversation]
) -> list[tuple[str, Conversation]]:
    """The runner's order: each ``(group, id)`` with its conversation, the group as a string."""
    by_id = {c.id: c for c in conversations}
    return [(group.value, by_id[cid]) for group, cid in order]


def smoke_order(
    order: Sequence[tuple[str, Conversation]], n: int = SMOKE_SIZE
) -> list[tuple[str, Conversation]]:
    """The first ``n`` validation negatives of ``order``: the start of that group's hash order."""
    negatives = [item for item in order if item[0] == Group.VALIDATION_NEGATIVES.value]
    if len(negatives) < n:
        raise ValueError(f"only {len(negatives)} validation negatives, not {n}")
    return negatives[:n]


def commit_of(root: Path = REPO_ROOT, *, require_clean: bool) -> str:
    """HEAD's commit. With ``require_clean``, refused if git reports any change or untracked file
    (decision-112); otherwise marked ``-dirty`` when there are any."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()

    head, dirty = git("rev-parse", "HEAD"), bool(git("status", "--porcelain"))
    if dirty and require_clean:
        raise SystemExit("the checkout has uncommitted or untracked files: commit them first")
    return f"{head}-dirty" if dirty else head


def scoring_caller(*, question_set_version: int) -> dict:
    """The ``CALLER_KEYS`` the run records: what a reader needs to rebuild the run's expected
    provenance, without the environment's pins (which would import torch)."""
    return {
        "question_set_version": question_set_version,
        "d1_revision": fetch_d1.REVISION,
        "device": DEVICE,
        "dtype": DTYPE,
        "render": transcript.__name__,
    }


def caller_provenance(*, question_set_version: int, commit: str, purpose: str) -> dict:
    """What the run records beyond what ``scoring_provenance`` derives from the detector."""
    return {
        **scoring_caller(question_set_version=question_set_version),
        "dataset": "pan2012",
        "subset_version": SUBSET_VERSION,
        "purpose": purpose,
        "commit": commit,
        **environment_pins(PACKAGES),
    }


def alert_rule_not_frozen(answers):
    """The run saves P(yes) only; the rule that combines them is frozen later (Track B)."""
    raise RuntimeError("the d1 run saves answers; no alert rule is applied while it runs")


def make_detector(model, question_set) -> D1Detector:
    return D1Detector(
        model,
        questions=question_set.d1_specs(),
        combine=alert_rule_not_frozen,
        render=transcript,
        name="d1-pan2012",
        batch_size=BATCH_SIZE,
        window=None,
        max_state_tokens=DEFAULT_MAX_STATE_TOKENS,
    )


def load_model():
    """The pinned snapshot on MPS float16, refused unless its files and the code transformers
    executes are the reviewed ones."""
    import torch
    from transformers import AutoModel

    if problems := fetch_d1.snapshot_problems():
        raise SystemExit("d1 snapshot is not the pinned one:\n" + "\n".join(problems))
    model = AutoModel.from_pretrained(
        str(fetch_d1.DEST), trust_remote_code=True, dtype=getattr(torch, DTYPE)
    )
    model = model.to(DEVICE).eval()
    # transformers runs a copy of the code from its own cache: check that copy too.
    if changed := fetch_d1.code_files_changed(Path(inspect.getfile(type(model))).parent):
        raise SystemExit(f"the code transformers executes differs from the reviewed: {changed}")
    return model


def session_stop(now: datetime, hours: float = SESSION_HOURS) -> datetime:
    """When this session stops: after ``hours``, or at the run's own stop if that comes first."""
    return min(STOP_AT, now + timedelta(hours=hours))


def exit_code(stop: StopReason, now: datetime) -> int:
    """What the supervisor does next (decision-126): ``SESSION_ENDED`` when only this session's
    window stopped the run (start a fresh process), ``FAILURE_STREAK`` after five failures in a
    row (one fresh process, then stop), ``0`` when the run is over (its end or its clock)."""
    if stop is StopReason.CONSECUTIVE_FAILURES:
        return FAILURE_STREAK
    return SESSION_ENDED if stop is StopReason.CLOCK and now < STOP_AT else 0


def free_mps_memory() -> None:
    """After every attempt: drop Python's references, then MPS's cached blocks (decision-126)."""
    import torch

    gc.collect()
    torch.mps.empty_cache()


def say(message: str) -> None:
    print(f"{datetime.now(UTC):%Y-%m-%d %H:%M}Z {message}", file=sys.stderr, flush=True)


def full_order(data: Path) -> list[tuple[str, Conversation]]:
    return order_and_carve_out(data)[0]


def order_and_carve_out(data: Path) -> tuple[list[tuple[str, Conversation]], CarveOutCounts]:
    """The runner's order over the held-out conversations, and the carve-out's counts."""
    from grooming_eval.data.pan2012 import Pan2012
    from grooming_eval.data.splits import evaluation_split

    split = evaluation_split(Pan2012(data))
    held_out = [*split.validation, *split.test]
    return attach(evaluation_order(held_out), held_out), split.carve_out_counts


def smoke_report(out: Path, expect: dict, seconds: float, question_ids: Sequence[str]) -> str:
    """Aggregates of a smoke run's records: validation negatives only, so scores may be read."""
    with read_run(out, expect=expect) as (_, records):
        records = list(records)
    status = {s: sum(r.status == s for r in records) for s in {r.status for r in records}}
    scored = [r for r in records if r.p_yes]
    tokens = sum(sum(r.input_tokens) for r in scored)
    lines = [
        f"records: {len(records)} {dict(sorted(status.items()))}",
        f"prefixes scored: {sum(len(r.p_yes) for r in scored)}",
        f"this session took {seconds:.0f} s; TASK-35's fit predicts "
        f"{tokens * MS_PER_TOKEN_PER_QUESTION / 1000:.0f} s for every saved record, "
        "earlier sessions' included",
    ]
    for i, qid in enumerate(question_ids):
        values = [row[i] for r in scored for row in r.p_yes]
        if values:
            q = statistics.quantiles(values, n=10) if len(values) > 1 else [values[0]] * 9
            lines.append(
                f"{qid}: P(yes) min {min(values):.3f}, median {statistics.median(values):.3f}, "
                f"p90 {q[8]:.3f}, max {max(values):.3f}"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("smoke", "run"))
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument(
        "--stop-in", type=float, metavar="MINUTES", help="smoke only: stop after this long"
    )
    args = parser.parse_args(argv)
    if args.stop_in is not None and args.step != "smoke":
        parser.error("--stop-in is for the smoke run only")

    smoke = args.step == "smoke"
    commit = commit_of(require_clean=not smoke)
    question_set = questions.load()
    order = full_order(args.data)
    if smoke:
        order = smoke_order(order)
    out = SMOKE_OUT if smoke else OUT
    stop_at = session_stop(datetime.now(UTC))
    if args.stop_in is not None:
        stop_at = min(stop_at, datetime.now(UTC) + timedelta(minutes=args.stop_in))

    say(f"loading d1 on {DEVICE} {DTYPE}; {len(order):,} conversations in the order")
    detector = make_detector(load_model(), question_set)
    provenance = caller_provenance(
        question_set_version=question_set.version,
        commit=commit,
        purpose=args.step,
    )
    start = time.perf_counter()
    summary = run(
        order,
        detector,
        out,
        provenance=provenance,
        stop_at=stop_at,
        log=say,
        cleanup=free_mps_memory,
    )
    seconds = time.perf_counter() - start
    say(f"{summary}")
    if smoke:
        expect = scoring_provenance(detector, order, cap=PREFIX_CAP, caller=provenance)
        say(
            "smoke run aggregates:\n" + smoke_report(out, expect, seconds, list(detector.questions))
        )
        return 0
    return exit_code(summary.stop, datetime.now(UTC))


if __name__ == "__main__":
    sys.exit(main())
