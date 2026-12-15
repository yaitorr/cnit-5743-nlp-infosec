"""Intervals and paired tests for the Sentinel versus d1 comparison on PAN-2012 (TASK-37 step 4).

Two steps, run in environment B, where both caches can be read:

* ``preflight``: rebuild both detectors' comparison inputs and print, as counts only, the
  author-group diagnostic, how many positives both detectors catch at the tested target on each
  slice, and whether the rebuilt inputs reproduce the committed sweeps' reported rows. Writes
  nothing. Read it before ``run``: a slice with few shared catches makes a bootstrap round that
  draws none of them likely, and such a round stops the run (decision-155).
* ``run``: the same checks, then ``uncertainty.bootstrap`` with ``SEED``, written to
  ``results/pan2012_comparison_uncertainty.json`` (decision-152 item 7).

Each detector's inputs are chosen by the code that chose its committed sweep's
(``sentinel_subset.subset_records`` with ``run_sentinel_pan2012.comparison_selection``;
``d1_pan2012_results.comparison_records``), and ``preflight``'s row check shows they agree. Author
groups come from the PAN-2012 loader's authors over the kept conversations (decision-153). Ids,
groups and scores stay in memory; nothing per conversation is printed or written.
"""

import argparse
import sys
from hashlib import sha256

import d1_pan2012_results  # the sibling scripts: each detector's record choice
import run_d1_pan2012
import run_sentinel_pan2012

from grooming_eval.alert_rule import MAIN
from grooming_eval.d1_eval import sweep_inputs as d1_sweep_inputs
from grooming_eval.d1_results import COMBINED_CACHE, read_gate_file
from grooming_eval.evaluation import (
    COMPARISON,
    Configuration,
    Sampling,
    SweepFile,
    SweepInput,
    read_sweep,
)
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.sentinel_run import sweep_inputs as sentinel_sweep_inputs
from grooming_eval.sentinel_subset import subset_records
from grooming_eval.uncertainty import (
    TESTED_FPR,
    PairedSample,
    Preflight,
    Sources,
    author_group_of,
    bootstrap,
    preflight,
    sweep_mismatches,
    write_uncertainty,
)

RESULTS = REPO_ROOT / "results"
OUTPUT = RESULTS / "pan2012_comparison_uncertainty.json"
D1_SWEEP = RESULTS / "d1_pan2012_sweep.json"

SEED = 37
"""The bootstrap's seed, fixed in code before the run (decision-152 item 3): TASK-37's number,
chosen for no other reason."""

say = run_d1_pan2012.say


def reported_configuration(sweep: SweepFile, name: str) -> Configuration:
    """The one configuration ``sweep`` reports (decision-54). Raises ``SystemExit`` otherwise."""
    configurations = {point.configuration for point in sweep.meta.reported}
    if len(configurations) != 1:
        raise SystemExit(f"{name}'s sweep reports {len(configurations)} configurations, not 1")
    return configurations.pop()


def sentinel_input(args: argparse.Namespace, sweep: SweepFile) -> tuple[SweepInput, Sampling]:
    """Sentinel's reported comparison input and its sampling, chosen as ``run_subset`` chose the
    committed sweep's records."""
    configuration = reported_configuration(sweep, "Sentinel")
    cached = run_sentinel_pan2012.cached_sweep_inputs(args)
    realized, sampling = run_sentinel_pan2012.comparison_selection(cached.records, args)
    records = subset_records(cached.records, realized, evaluation=COMPARISON, sampling=sampling)
    inputs = sentinel_sweep_inputs(records, cached.near_tolerance, evaluation=COMPARISON)
    return next(i for i in inputs if i.configuration == configuration), sampling


def paired_sample(args: argparse.Namespace) -> tuple[PairedSample, Sources]:
    """Both detectors' reported comparison inputs, their shared sampling and author groups, and
    what they were computed from. Raises ``SystemExit`` when the committed files disagree with
    each other or with the frozen rule; ``PairedSample`` raises ``ValueError`` when the inputs do
    not pair."""
    sentinel_sweep, d1_sweep = read_sweep(args.sentinel_sweep), read_sweep(args.d1_sweep)
    if sentinel_sweep.sampling != d1_sweep.sampling:
        raise SystemExit("the two committed sweeps were drawn from different samplings")
    if reported_configuration(d1_sweep, "d1").score != MAIN.name:
        raise SystemExit(f"d1's sweep does not report {MAIN.name}")
    if read_gate_file(args.gate_file).rule_fingerprint != MAIN.fingerprint():
        raise SystemExit("the test-read gate was opened for another rule (decision-152 item 3)")

    sentinel, sampling = sentinel_input(args, sentinel_sweep)
    order, _ = run_d1_pan2012.order_and_carve_out(args.data)
    expect = d1_pan2012_results.provenance_of(order)
    validation, test, d1_sampling = d1_pan2012_results.comparison_records(
        expect, cache=args.d1_cache, counts=args.eval_counts
    )
    if d1_sampling != sampling:
        raise SystemExit("d1's records and Sentinel's were chosen under different samplings")
    d1 = next(d1_sweep_inputs(validation, test, [MAIN], list(expect["question_ids"])))

    kept = {r.id for r in (*sentinel.validation, *sentinel.test)}
    groups = author_group_of([c for _, c in order if c.id in kept])
    sources = Sources(
        sentinel_sweep_sha256=sha256(args.sentinel_sweep.read_bytes()).hexdigest(),
        d1_sweep_sha256=sha256(args.d1_sweep.read_bytes()).hexdigest(),
        d1_rule_fingerprint=MAIN.fingerprint(),
    )
    sample = PairedSample(sentinel=sentinel, d1=d1, sampling=sampling, groups=groups)
    return sample, sources


def checked(args: argparse.Namespace, sample: PairedSample) -> Preflight:
    """``preflight``, reported as counts, with the rebuilt inputs checked against both committed
    sweeps. Raises ``SystemExit`` on any mismatch."""
    observed = preflight(sample)
    for d in observed.groups.by_group:
        say(
            f"{d.group}: {d.conversations} conversations in {d.groups} author groups, "
            f"{d.effective_groups:.1f} effective, largest {d.largest}"
            + ("" if d.enough else " (too few for the bootstrap)")
        )
    say(f"{observed.groups.strata} strata; {observed.groups.spanning} groups span sampling groups")
    for slice_, n in observed.both_caught.items():
        say(f"caught by both at {TESTED_FPR:.0%} on the {slice_} slice: {n}")
    mismatches = [
        *sweep_mismatches(observed, "sentinel", read_sweep(args.sentinel_sweep)),
        *sweep_mismatches(observed, "d1", read_sweep(args.d1_sweep)),
    ]
    for mismatch in mismatches:
        say(f"  {mismatch}")
    if mismatches:
        raise SystemExit("the rebuilt inputs do not reproduce the committed rows")
    say("the rebuilt inputs reproduce both committed sweeps' reported rows")
    return observed


def run(args: argparse.Namespace, sample: PairedSample, sources: Sources) -> None:
    result = bootstrap(sample, sources=sources, seed=SEED)
    write_uncertainty(result, args.output)
    for test in result.tests:
        d = test.difference
        say(
            f"{test.slice} {test.outcome}: {d.estimate:+.4f} [{d.low:+.4f}, {d.high:+.4f}] "
            + ("beyond chance" if test.beyond_chance else "within chance")
        )
    say(f"written to {args.output.name}")


def parser() -> argparse.ArgumentParser:
    resolved = run_sentinel_pan2012.resolved
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=("preflight", "run"))
    p.add_argument("--data", type=resolved, default=run_d1_pan2012.DATA)
    p.add_argument("--cache", type=resolved, default=run_sentinel_pan2012.CACHE)
    p.add_argument("--noise-floor", type=resolved, default=run_sentinel_pan2012.NOISE_FLOOR)
    p.add_argument("--d1-run", type=resolved, default=run_sentinel_pan2012.D1_RUN)
    p.add_argument("--d1-cache", type=resolved, default=COMBINED_CACHE)
    p.add_argument("--eval-counts", type=resolved, default=run_sentinel_pan2012.EVAL_COUNTS)
    p.add_argument("--sentinel-sweep", type=resolved, default=run_sentinel_pan2012.COMPARISON_SWEEP)
    p.add_argument("--d1-sweep", type=resolved, default=D1_SWEEP)
    p.add_argument("--gate-file", type=resolved, default=d1_pan2012_results.GATE_FILE)
    p.add_argument("--output", type=resolved, default=OUTPUT)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    sample, sources = paired_sample(args)
    checked(args, sample)
    if args.step == "run":
        run(args, sample, sources)
    return 0


if __name__ == "__main__":
    sys.exit(main())
