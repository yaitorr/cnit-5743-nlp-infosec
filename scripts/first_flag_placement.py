"""Where Sentinel's and d1's first flags land on PAN-2012, against chance (TASK-28 step 3).

Two steps, run in environment B, where both caches can be read:

* ``preflight``: check the committed sweeps against each other and the frozen rule, rebuild each
  reported configuration's test records as its committed sweep chose them, recompute every
  reported point's first flags on both slices, and print the placement counts. Refuses unless the
  recomputed true positives equal every committed row's. Writes nothing.
* ``run``: the same, then write ``results/first_flag_placement.json`` (``placement_results``).

Three evaluations: Sentinel on the full test split (no cap), and Sentinel and d1 on the shared
subset (capped at 50 messages, decision-78). Each detector's earliest possible flag is its own
(decision-174): message 10 for Sentinel's skewness, message 1 for d1. First suspicious messages,
lengths and author groups come from the PAN-2012 loader; author groups are built over each
evaluation's kept validation and test conversations together (decision-177, as decision-153).
Ids, groups and flags stay in memory; nothing per conversation is printed or written.
"""

import argparse
import sys

import d1_pan2012_results  # the sibling scripts: how each committed sweep chose its records
import run_d1_pan2012
import run_sentinel_pan2012
from comparison_uncertainty import (
    D1_SWEEP,
    Committed,
    check_committed,
    d1_input_with_records,
    only,
    reported_configuration,
    sentinel_subset,
)

from grooming_eval.d1_results import COMBINED_CACHE, read_gate_file
from grooming_eval.data.eval_subset import evaluation_order
from grooming_eval.data.pan2012 import Pan2012
from grooming_eval.data.splits import evaluation_split
from grooming_eval.evaluation import COMPARISON, FULL_SPLIT, Sampling, SweepInput
from grooming_eval.placement_results import (
    PLACEMENT_FILE,
    PLACEMENT_SCHEMA,
    PlacementFile,
    PlacementRow,
    check_recorded,
    placement_inputs,
    placement_rows,
    write_placement,
)
from grooming_eval.sentinel_run import sweep_inputs as sentinel_sweep_inputs
from grooming_eval.subset_check import sweep_digest

say = run_d1_pan2012.say


def sentinel_entries(
    args: argparse.Namespace, full: Committed, subset: Committed
) -> tuple[SweepInput, SweepInput, Sampling, dict[str, int | None]]:
    """Sentinel's reported input on the full split and on the subset, the subset's sampling, and
    each cached record's first suspicious message, from one read of the cache
    (``sentinel_subset`` chooses the subset)."""
    configurations = (
        reported_configuration(full.sweep, "Sentinel (full split)"),
        reported_configuration(subset.sweep, "Sentinel (subset)"),
    )
    cached = run_sentinel_pan2012.cached_sweep_inputs(args)
    chosen, sampling = sentinel_subset(args, cached.records)
    full_entry = only(
        sentinel_sweep_inputs(cached.records, cached.near_tolerance, evaluation=FULL_SPLIT),
        configurations[0],
    )
    subset_entry = only(
        sentinel_sweep_inputs(chosen, cached.near_tolerance, evaluation=COMPARISON),
        configurations[1],
    )
    recorded = {r.id: r.first_suspicious for r in cached.records}
    return full_entry, subset_entry, sampling, recorded


def describe(row: PlacementRow) -> str:
    """One row as counts and shares: no ids, no per-conversation values."""
    p = row.placement
    cap = "no cap" if p.prefix_cap is None else f"cap {p.prefix_cap}"
    if p.n_measured:
        measured = (
            f"{p.n_at_or_after}/{p.n_measured} at or after ({p.share:.1%}, chance "
            f"{p.baseline:.1%}), {p.n_forced} forced"
        )
        if p.unforced_share is not None:
            measured += f", unforced {p.unforced_share:.1%} vs {p.unforced_baseline:.1%}"
        measured += f", {p.n_groups_measured} author groups; " + (
            f"median first flag {p.median_first_flag_measured:g}, first marked line "
            f"{p.median_first_suspicious_measured:g}"
            if p.median_first_flag_measured is not None
            else "medians withheld"
        )
    else:
        measured = "nothing measured"
    return (
        f"{row.configuration.detector} {row.evaluation.evaluation_set} ({cap}) at "
        f"{row.max_fpr:.0%} on the {row.slice} slice: {row.n_positives_marked}/{row.n_positives} "
        f"positives marked; tp {p.tp}, {p.n_unmarked} unmarked, "
        f"{p.n_beyond_reach} beyond reach; {measured}"
    )


def parser() -> argparse.ArgumentParser:
    resolved = run_sentinel_pan2012.resolved
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=("preflight", "run"))
    p.add_argument("--data", type=resolved, default=run_d1_pan2012.DATA)
    # run_sentinel_pan2012 and comparison_uncertainty read these under these names.
    p.add_argument("--cache", type=resolved, default=run_sentinel_pan2012.CACHE)
    p.add_argument("--noise-floor", type=resolved, default=run_sentinel_pan2012.NOISE_FLOOR)
    p.add_argument("--d1-run", type=resolved, default=run_sentinel_pan2012.D1_RUN)
    p.add_argument("--d1-cache", type=resolved, default=COMBINED_CACHE)
    p.add_argument("--eval-counts", type=resolved, default=run_sentinel_pan2012.EVAL_COUNTS)
    p.add_argument("--sentinel-full-sweep", type=resolved, default=run_sentinel_pan2012.SWEEP)
    p.add_argument(
        "--sentinel-subset-sweep", type=resolved, default=run_sentinel_pan2012.COMPARISON_SWEEP
    )
    p.add_argument("--d1-sweep", type=resolved, default=D1_SWEEP)
    p.add_argument("--gate-file", type=resolved, default=d1_pan2012_results.GATE_FILE)
    p.add_argument("--output", type=resolved, default=PLACEMENT_FILE)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    full = Committed.read(args.sentinel_full_sweep)
    subset, d1 = Committed.read(args.sentinel_subset_sweep), Committed.read(args.d1_sweep)
    for committed in (full, subset, d1):  # the rows' sweep_sha256 is then the file's
        if sweep_digest(committed.sweep) != committed.sha256:
            raise SystemExit("a committed sweep does not round-trip to its own bytes")
    if full.sweep.evaluation != FULL_SPLIT:
        raise SystemExit("the Sentinel full-split sweep is not the full split's")
    check_committed(subset.sweep, d1.sweep, read_gate_file(args.gate_file).rule_fingerprint)
    split = evaluation_split(Pan2012(args.data))
    held_out = [*split.validation, *split.test]
    # d1's order covers the subset sample only; the full split needs every held-out conversation.
    conversations = {c.id: c for c in held_out}
    order = run_d1_pan2012.attach(evaluation_order(held_out), held_out)
    full_entry, subset_entry, sampling, sentinel_recorded = sentinel_entries(args, full, subset)
    d1_entry, d1_sampling, d1_records = d1_input_with_records(args, order)
    d1_recorded = {r.id: r.first_suspicious for r in d1_records}
    if not sampling == d1_sampling == subset.sweep.sampling:  # check_committed: == d1's sweep's
        raise SystemExit("the rebuilt records are not the committed sweeps' sample")
    rows = []
    for entry, committed, recorded in (
        (full_entry, full, sentinel_recorded),
        (subset_entry, subset, sentinel_recorded),
        (d1_entry, d1, d1_recorded),
    ):
        inputs = placement_inputs(entry, conversations)
        check_recorded(inputs, recorded)
        rows += placement_rows(entry, committed.sweep, inputs)
    for row in rows:
        say(describe(row))
    say(
        "every recomputed (tp, fp, fn, tn) equals its committed row's, and every run recorded "
        "the loader's first suspicious messages"
    )
    if args.step == "run":
        write_placement(PlacementFile(schema=PLACEMENT_SCHEMA, rows=tuple(rows)), args.output)
        say(f"written to {args.output.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
