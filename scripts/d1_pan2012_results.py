"""Track B's steps once the PAN-2012 d1 run stops (TASK-13): one command each, in this order.

* ``check``: the alert-alone check on the realized validation negatives (decision-119), written to
  ``results/d1_alert_alone_check.json`` for David. Refused until the run has stopped
  (decision-106): the check must see every realized negative. After David's one revision the
  check is run again (docs/alert-rule.md) and replaces the file; git keeps the first.
  ``--rehearse`` runs it on what is saved so far and prints counts only, writing nothing, so the
  code is tried before the stop without showing an early result.
* ``gate``: write the gate file (decisions 118 and 130) for a team member to commit. Run it once
  the rule is frozen and TASK-39's sample check is reported; it records the frozen rule's
  fingerprint and the SHA-256 of the committed check document.
* ``open``: open the test-read gate and write the combined cache (``d1_results.COMBINED_CACHE``),
  printing counts only.
* ``sweep``: the comparison sweep of ``RULES`` (MAIN and its three ablations) over the realized
  subset with the prevalence correction (decisions 114, 115 and 117), written to
  ``results/d1_pan2012_sweep.json``.
* ``age-share``: q01's yes-share by group for TASK-30 (decision-121), written to
  ``results/d1_pan2012_age_share.json``.

The order of the steps is kept by discipline; the script enforces only what decisions require:
the stop, and the test-read gate in ``d1_results``. Every command rebuilds the order from TASK-35's
data and the expected provenance from the detector and the question set (``scoring_provenance``),
never from the run itself, so a run on another configuration is refused. Only counts, rates,
thresholds and fingerprints are printed or written; per-conversation output stays under
``results/private/``.
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

import run_d1_pan2012  # the sibling script: the run's folder, order, detector and provenance

from grooming_eval import questions
from grooming_eval.alert_rule import MAIN, RULES, AlertRule
from grooming_eval.d1_eval import AGE_YES, AloneCheck, age_share, alert_alone_check, sweep_inputs
from grooming_eval.d1_results import (
    AGE_SHARE_FILE,
    CHECK_SAMPLE,
    COMBINED_CACHE,
    GATE_FILE,
    SWEEP_FILE,
    TEST_GROUPS,
    GateFile,
    combine_pan2012,
    left_out_ids,
    open_gate,
    require_passing_check,
    run_stopped,
    validation_records,
    write_gate_file,
)
from grooming_eval.d1_run import (
    SCORING_KEYS,
    D1Record,
    read_combined,
    scoring_provenance,
    utc_now,
)
from grooming_eval.data import Conversation
from grooming_eval.data.eval_subset import PREFIX_CAP, Group
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.evaluation import (
    COMPARISON,
    SUBSET_GRID,
    Configuration,
    ReportedPoint,
    Sampling,
    SweepMeta,
    subset_sampling,
    sweep_all,
    write_sweep,
)
from grooming_eval.private_io import REPO_ROOT

RESULTS = REPO_ROOT / "results"
CHECK_OUT = RESULTS / "d1_alert_alone_check.json"
SWEEP_OUT = SWEEP_FILE
AGE_SHARE_OUT = AGE_SHARE_FILE
COUNTS = RESULTS / "pan2012_eval_subset_counts.json"

REPORTED = tuple(
    ReportedPoint(
        configuration=Configuration(detector="d1", score=MAIN.name, aggregator="max"),
        max_fpr=rate,
    )
    for rate in (0.05, 0.01)
)
"""The headline points, as Sentinel's sweep reports its own (decision-54)."""

PINNED = ("d1_revision", "device", "dtype", "render")
"""Provenance the sweep lists as pins; every other scoring key goes to its settings, except
``question_ids`` (a list: ``questions_sha256`` and the version stand for it). ``window`` is ``None``
for this run (no window), which a setting cannot hold, so it is written as "none"."""

say = run_d1_pan2012.say


def expected(data: Path) -> tuple[list[tuple[Group, str]], dict, CarveOutCounts]:
    """The order as ``(group, id)``, the provenance the run must have, and the carve-out counts,
    rebuilt from the data and the code, with no model loaded."""
    order, carve_out = run_d1_pan2012.order_and_carve_out(data)
    return [(Group(g), c.id) for g, c in order], provenance_of(order), carve_out


def provenance_of(order: Sequence[tuple[str, Conversation]]) -> dict:
    """The provenance the run must have over ``order`` (``run_d1_pan2012.order_and_carve_out``'s),
    with no model loaded."""
    question_set = questions.load()
    caller = run_d1_pan2012.scoring_caller(question_set_version=question_set.version)
    detector = run_d1_pan2012.make_detector(None, question_set)
    return scoring_provenance(detector, order, cap=PREFIX_CAP, caller=caller)


def check(
    out: Path,
    order: Sequence[tuple[Group, str]],
    expect: Mapping[str, object],
    *,
    rule: AlertRule = MAIN,
    rehearse: bool = False,
    output: Path = CHECK_OUT,
    now=utc_now,
) -> AloneCheck | None:
    """The alert-alone check. Refused before the stop unless ``rehearse``, which writes nothing
    and prints counts only."""
    if not rehearse and not run_stopped(out, order, expect=expect, now=now):
        raise SystemExit("the run has not stopped: the check must see every realized negative")
    records = validation_records(out, order, expect=expect)
    result = alert_alone_check(rule, records, list(expect["question_ids"]))
    if rehearse:
        say(
            f"rehearsal: the check ran on {result.n_negatives} scored validation negatives "
            f"({result.n_left_out} left out, {result.n_no_messages} with no message); nothing "
            "written, no outcome shown"
        )
        return None
    output.write_text(json.dumps(result.to_json(), indent=2, allow_nan=False) + "\n")
    say(
        f"{rule.name} ({result.rule_fingerprint[:12]}): {result.n_negatives} negatives, "
        f"{result.n_no_messages} with no message (left out of the medians)"
    )
    for cell in result.cells:
        say(
            f"  {cell.question} at {cell.max_fpr:.1%}, {cell.age} age: {cell.outcome} "
            f"(score {cell.score:.3f}, threshold {cell.threshold:.3f})"
        )
    say(f"revision needed: {result.revision_needed}; written to {output.name}")
    return result


def gate(
    *,
    attested_by: str,
    rule_commit: str,
    rule: AlertRule = MAIN,
    check_sample: Path = CHECK_SAMPLE,
    path: Path = GATE_FILE,
    today: date | None = None,
) -> GateFile:
    """Write the gate file, recording ``check_sample``'s SHA-256 as it is now. Raises
    ``ValueError``, writing nothing, unless ``check_sample`` records a passing step-1 check
    (decision-134): a failing rerun that replaced it must not be gated. The bytes checked are the
    bytes hashed."""
    try:
        data = check_sample.read_bytes()
    except OSError as missing:
        raise ValueError(f"the check document {check_sample.name}: {missing.strerror}") from None
    require_passing_check(data, check_sample.name)
    gate_file = GateFile(
        rule_fingerprint=rule.fingerprint(),
        rule_commit=rule_commit,
        sample_check="reported",
        check_sample_sha256=hashlib.sha256(data).hexdigest(),
        attested_by=attested_by,
        attested_on=today or datetime.now(UTC).date(),
    )
    write_gate_file(gate_file, path)
    say(f"gate file written to {path.name}: commit it; the gate opens only for {rule.name}")
    return gate_file


def open_test_set(
    out: Path,
    order: Sequence[tuple[Group, str]],
    expect: Mapping[str, object],
    *,
    cache: Path = COMBINED_CACHE,
    rule: AlertRule = MAIN,
    gate_file: Path = GATE_FILE,
    check_sample: Path = CHECK_SAMPLE,
    root: Path = REPO_ROOT,
    now=utc_now,
) -> int:
    """Open the gate and write the combined cache; print the left-out counts by group."""
    opened = open_gate(
        out,
        order,
        expect=expect,
        rule=rule,
        gate_file=gate_file,
        check_sample=check_sample,
        now=now,
    )
    n = combine_pan2012(out, cache, order, expect=expect, gate=opened, root=root)
    say(f"the gate opened at {opened.opened_at.isoformat()}; {n} records in {cache.name}")
    for group, (unreadable, failed) in left_out_ids(cache, expect=expect).items():
        say(f"  {group}: {len(unreadable)} unreadable, {len(failed)} failed")
    return n


def comparison_records(
    expect: Mapping[str, object], *, cache: Path = COMBINED_CACHE, counts: Path = COUNTS
) -> tuple[list[D1Record], list[D1Record], Sampling]:
    """The comparison sweep's validation and test records from the combined cache, and the
    sampling over the realized order with the run's unreadable and failed ids left out: the one
    place that chooses them, for ``sweep`` and for TASK-37's ``comparison_uncertainty.py``."""
    with read_combined(cache, expect=expect) as (_, records):
        records = list(records)
    validation = [r for r in records if Group(r.group) is Group.VALIDATION_NEGATIVES]
    test = [r for r in records if Group(r.group) in TEST_GROUPS]
    left = left_out_ids(cache, expect=expect)
    sampling = subset_sampling(
        json.loads(counts.read_text()),
        [(Group(r.group), r.id) for r in records],  # the cache holds the realized order
        unreadable=frozenset().union(*(u for u, _ in left.values())),
        failed=frozenset().union(*(f for _, f in left.values())),
    )
    return validation, test, sampling


def sweep(
    expect: Mapping[str, object],
    carve_out: CarveOutCounts,
    *,
    cache: Path = COMBINED_CACHE,
    counts: Path = COUNTS,
    rules: Sequence[AlertRule] = RULES,
    output: Path = SWEEP_OUT,
) -> None:
    """The comparison sweep of ``rules`` over the realized subset, from the combined cache."""
    question_ids = list(expect["question_ids"])
    validation, test, sampling = comparison_records(expect, cache=cache, counts=counts)
    scalars = {
        k: "none" if expect[k] is None else expect[k]
        for k in sorted(SCORING_KEYS)
        if k != "question_ids"
    }
    meta = SweepMeta(
        dataset="pan2012",
        pins={k: scalars.pop(k) for k in PINNED},
        settings=scalars | {r.name: r.fingerprint() for r in rules},
        carve_out=carve_out,
        leakage=None,
        reported=REPORTED,
    )
    swept = sweep_all(
        sweep_inputs(validation, test, rules, question_ids),
        meta=meta,
        grid=SUBSET_GRID,
        evaluation=COMPARISON,
        sampling=sampling,
        on_swept=lambda c, n: say(f"  {c.score}: {n} rows"),
    )
    write_sweep(swept, output)
    say(f"{len(swept.rows)} rows written to {output.name}; below the floor: {sampling.below_floor}")


def write_age_share(
    expect: Mapping[str, object],
    *,
    cache: Path = COMBINED_CACHE,
    rule: AlertRule = MAIN,
    output: Path = AGE_SHARE_OUT,
) -> None:
    """q01's yes-share by group, from the combined cache (decision-121)."""
    with read_combined(cache, expect=expect) as (_, records):
        shares = age_share(records, rule, list(expect["question_ids"]))
    document = {
        "question": rule.age,
        "yes_at": AGE_YES,
        "rule_fingerprint": rule.fingerprint(),
        "groups": [asdict(s) for s in shares],
    }
    output.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")
    for s in shares:
        say(f"  {s.group}: {s.n_yes} of {s.n_scored} ({s.n_no_messages} with no message)")
    say(f"written to {output.name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("check", "gate", "open", "sweep", "age-share"))
    parser.add_argument("--data", type=Path, default=run_d1_pan2012.DATA)
    parser.add_argument(
        "--out",
        type=Path,
        default=run_d1_pan2012.OUT,
        help="check and open: the run's folder, if not this checkout's (sweep and age-share read "
        "this checkout's combined cache)",
    )
    parser.add_argument("--rehearse", action="store_true", help="check only: before the stop")
    parser.add_argument("--attested-by", help="gate only: the attesting team member's handle")
    parser.add_argument("--rule-commit", help="gate only: the commit that froze the rule")
    args = parser.parse_args(argv)
    if args.rehearse and args.step != "check":
        parser.error("--rehearse is for check only")
    if args.step == "gate":
        if not (args.attested_by and args.rule_commit):
            parser.error("gate needs --attested-by and --rule-commit")
        try:
            gate(attested_by=args.attested_by, rule_commit=args.rule_commit)
        except ValueError as refused:
            raise SystemExit(f"no gate file written: {refused}") from None
        return 0

    out = args.out
    order, expect, carve_out = expected(args.data)
    if args.step == "check":
        check(out, order, expect, rehearse=args.rehearse)
    elif args.step == "open":
        open_test_set(out, order, expect)
    elif args.step == "sweep":
        sweep(expect, carve_out)
    else:
        write_age_share(expect)
    return 0


if __name__ == "__main__":
    sys.exit(main())
