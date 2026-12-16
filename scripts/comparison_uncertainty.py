"""Intervals and paired tests for the Sentinel versus d1 comparison on PAN-2012 (TASK-37 step 4).

Two steps, run in environment B, where both caches can be read:

* ``preflight``: check the committed files against each other and the frozen rule, rebuild both
  detectors' comparison inputs, and print, as counts and rates only, the author-group diagnostic,
  how many positives both detectors catch at the tested target on each slice and from how many
  author groups (which decides whether that slice's first-flag test runs, decision-158), and
  whether the rebuilt inputs reproduce the committed sweeps. Writes nothing.
* ``run``: the same, then ``uncertainty.bootstrap`` with ``SEED``, written to
  ``results/pan2012_comparison_uncertainty.json`` (decision-152 item 7).

Each detector's inputs are chosen by the code that chose its committed sweep's
(``sentinel_subset.subset_records`` with ``run_sentinel_pan2012.comparison_selection``;
``d1_pan2012_results.comparison_records``). That they are the same conversations is shown by the
rebuilt sampling's id hashes equalling the committed sweeps'; that they give the same numbers, by
``uncertainty.sweep_mismatches``. Author groups come from the PAN-2012 loader's authors over the
kept conversations (decision-153). Ids, groups and scores stay in memory; nothing per
conversation is printed or written.
"""

import argparse
import json
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import d1_pan2012_results  # the sibling scripts: each detector's record choice
import run_d1_pan2012
import run_sentinel_pan2012

from grooming_eval.alert_rule import MAIN
from grooming_eval.d1_eval import sweep_inputs as d1_sweep_inputs
from grooming_eval.d1_results import COMBINED_CACHE, read_gate_file
from grooming_eval.d1_run import D1Record
from grooming_eval.data import Conversation
from grooming_eval.evaluation import (
    COMPARISON,
    Configuration,
    Sampling,
    Slice,
    SweepFile,
    SweepInput,
    parse_sweep,
)
from grooming_eval.private_io import REPO_ROOT
from grooming_eval.sentinel_run import CachedConversation
from grooming_eval.sentinel_run import sweep_inputs as sentinel_sweep_inputs
from grooming_eval.sentinel_subset import subset_records
from grooming_eval.uncertainty import (
    MIN_SHARED_GROUPS,
    TESTED_FPR,
    UNCERTAINTY_FILE,
    PairedSample,
    PointInterval,
    Sources,
    author_group_of,
    bootstrap,
    preflight,
    sweep_mismatches,
    write_uncertainty,
)

RESULTS = REPO_ROOT / "results"
OUTPUT = UNCERTAINTY_FILE
D1_SWEEP = RESULTS / "d1_pan2012_sweep.json"

SEED = 37
"""The bootstrap's seed, fixed in code before the run (decision-152 item 3): TASK-37's number,
chosen for no other reason."""

say = run_d1_pan2012.say


@dataclass(frozen=True, slots=True)
class Committed:
    """One committed comparison sweep, parsed from the bytes its SHA-256 was taken of."""

    sweep: SweepFile
    sha256: str

    @classmethod
    def read(cls, path: Path) -> "Committed":
        data = path.read_bytes()
        sweep = parse_sweep(json.loads(data.decode("utf-8")), source=str(path))
        return cls(sweep=sweep, sha256=sha256(data).hexdigest())


def reported_configuration(sweep: SweepFile, name: str) -> Configuration:
    """The one configuration ``sweep`` reports (decision-54). Raises ``SystemExit`` otherwise."""
    configurations = {point.configuration for point in sweep.meta.reported}
    if len(configurations) != 1:
        raise SystemExit(f"{name}'s sweep reports {len(configurations)} configurations, not 1")
    return configurations.pop()


def check_committed(sentinel: SweepFile, d1: SweepFile, gate_fingerprint: str) -> None:
    """Refuse, before any cache is read, unless both committed sweeps are the comparison step's
    and share one sampling, and d1's reports the frozen rule: its configuration, the fingerprint
    its sweep recorded, and the fingerprint the test-read gate was opened for (decision-152
    item 3)."""
    if not sentinel.evaluation == d1.evaluation == COMPARISON:
        raise SystemExit("both committed sweeps must be the comparison step's")
    if sentinel.sampling != d1.sampling:
        raise SystemExit("the two committed sweeps were drawn from different samplings")
    reported_configuration(sentinel, "Sentinel")
    if reported_configuration(d1, "d1") != d1_pan2012_results.REPORTED[0].configuration:
        raise SystemExit(f"d1's sweep does not report {MAIN.name}")
    if d1.meta.settings.get(MAIN.name) != MAIN.fingerprint():
        raise SystemExit(f"d1's sweep was not computed with {MAIN.name} as it is frozen now")
    if gate_fingerprint != MAIN.fingerprint():
        raise SystemExit("the test-read gate was opened for another rule (decision-152 item 3)")


def only(inputs: Iterable[SweepInput], configuration: Configuration) -> SweepInput:
    """The input for ``configuration`` among ``inputs``; ``SystemExit`` naming it if absent."""
    found = next((i for i in inputs if i.configuration == configuration), None)
    if found is None:
        raise SystemExit(f"no rebuilt input for {configuration}")
    return found


def sentinel_subset(
    args: argparse.Namespace, records: Sequence[CachedConversation]
) -> tuple[list[CachedConversation], Sampling]:
    """The comparison's records among Sentinel's cached ``records`` and their sampling, chosen as
    ``run_subset`` chose the committed sweep's: one place, for every script that rebuilds them."""
    realized, sampling = run_sentinel_pan2012.comparison_selection(
        records, d1_run=args.d1_run, d1_cache=args.d1_cache, eval_counts=args.eval_counts
    )
    return subset_records(records, realized, evaluation=COMPARISON, sampling=sampling), sampling


def sentinel_input(
    args: argparse.Namespace, configuration: Configuration
) -> tuple[SweepInput, Sampling]:
    """Sentinel's comparison input for ``configuration`` and its sampling (``sentinel_subset``)."""
    cached = run_sentinel_pan2012.cached_sweep_inputs(args)
    records, sampling = sentinel_subset(args, cached.records)
    inputs = sentinel_sweep_inputs(records, cached.near_tolerance, evaluation=COMPARISON)
    return only(inputs, configuration), sampling


def d1_input(
    args: argparse.Namespace, order: Sequence[tuple[str, Conversation]]
) -> tuple[SweepInput, Sampling]:
    """d1's comparison input under the frozen rule and its sampling (``d1_input_with_records``)."""
    entry, sampling, _ = d1_input_with_records(args, order)
    return entry, sampling


def d1_input_with_records(
    args: argparse.Namespace, order: Sequence[tuple[str, Conversation]]
) -> tuple[SweepInput, Sampling, list[D1Record]]:
    """d1's comparison input under the frozen rule, its sampling and its test records, chosen as
    ``d1_pan2012_results.sweep`` chose the committed sweep's records."""
    expect = d1_pan2012_results.provenance_of(order)
    validation, test, sampling = d1_pan2012_results.comparison_records(
        expect, cache=args.d1_cache, counts=args.eval_counts
    )
    inputs = d1_sweep_inputs(validation, test, [MAIN], list(expect["question_ids"]))
    return only(inputs, d1_pan2012_results.REPORTED[0].configuration), sampling, test


def paired_sample(
    args: argparse.Namespace, sentinel: Committed, d1: Committed
) -> tuple[PairedSample, Sources]:
    """Both detectors' reported comparison inputs, rebuilt, with their author groups, and what
    they were computed from. Raises ``SystemExit`` unless both rebuilt samplings equal the
    committed one (its groups' id hashes and its populations; left-out ids take no part);
    ``PairedSample`` then checks every record against it."""
    sentinel_entry, sampling = sentinel_input(
        args, reported_configuration(sentinel.sweep, "Sentinel")
    )
    order, _ = run_d1_pan2012.order_and_carve_out(args.data)
    d1_entry, d1_sampling = d1_input(args, order)
    if not sampling == d1_sampling == sentinel.sweep.sampling:
        raise SystemExit("the rebuilt records are not the committed sweeps' sample")
    kept = {r.id for r in (*sentinel_entry.validation, *sentinel_entry.test)}
    groups = author_group_of([c for _, c in order if c.id in kept])
    sample = PairedSample(sentinel=sentinel_entry, d1=d1_entry, sampling=sampling, groups=groups)
    sources = Sources(
        sentinel_sweep_sha256=sentinel.sha256,
        d1_sweep_sha256=d1.sha256,
        d1_rule_fingerprint=MAIN.fingerprint(),
    )
    return sample, sources


def report_preflight(sample: PairedSample, sentinel: SweepFile, d1: SweepFile) -> None:
    """Print ``preflight(sample)`` as counts, and raise ``SystemExit`` unless the rebuilt inputs
    reproduce both committed sweeps (``sweep_mismatches``)."""
    observed = preflight(sample)
    for d in observed.groups.by_group:
        held = (
            f"{d.held_fixed_conversations} conversations held fixed, the rest "
            f"{d.resampled_effective_groups:.1f} effective"
            if d.held_fixed_conversations
            else "none held fixed"
        )
        short = "" if d.enough else " (too few for the bootstrap)"
        say(
            f"{d.group}: {d.conversations} conversations in {d.groups} author groups, "
            f"{d.effective_groups:.1f} effective, largest {d.largest}; {held}{short}"
        )
    say(
        f"{observed.groups.strata} strata; {observed.groups.spanning} author groups span sampling "
        f"groups; {observed.groups.held_fixed_groups} author groups held fixed"
    )
    for slice_, n in observed.both_caught.items():
        verdict = (
            "first-flag test runs"
            if slice_ in observed.testable
            else f"first-flag test not testable (fewer than {MIN_SHARED_GROUPS} groups)"
        )
        say(
            f"caught by both at {TESTED_FPR:.0%} on the {slice_} slice: {n} conversations from "
            f"{observed.both_caught_groups[slice_]} author groups; {verdict}"
        )
    mismatches = [*sweep_mismatches(observed, sentinel), *sweep_mismatches(observed, d1)]
    for mismatch in mismatches:
        say(f"  {mismatch}")
    if mismatches:
        raise SystemExit("the rebuilt inputs do not reproduce the committed rows")
    say("the rebuilt inputs reproduce both committed sweeps' reported rows")


def run(sample: PairedSample, sources: Sources, output: Path) -> None:
    """Bootstrap with ``SEED``, write the committed file, and print each paired verdict."""
    result = bootstrap(sample, sources=sources, seed=SEED)
    write_uncertainty(result, output)
    for test in result.tests:
        if (d := test.difference) is None:
            say(f"{test.slice} {test.outcome}: not testable ({test.both_caught_groups} groups)")
            continue
        if test.without_held is not None:
            without = f"; {test.without_held:+.4f} without held"
        elif test.has_without_held:
            without = (
                f"; without held: not testable ({test.without_held_both_caught_groups} groups)"
            )
        else:
            without = ""
        floor = ""
        if (f := test.floor_adjusted) is not None:
            floor = f"; {f.estimate:+.4f} [{f.low:+.4f}, {f.high:+.4f}] with d1 at the floor"
        say(
            f"{test.slice} {test.outcome}: {d.estimate:+.4f} "
            f"[{d.low:+.4f}, {d.high:+.4f}] {test.verdict}{without}{floor}"
        )
    for point in result.points:
        if point.count is not None and point.slice is Slice.FULL:
            say(design_effect_line(point))
    say(f"written to {output.name}")


def design_effect_line(point: PointInterval) -> str:
    """One full-slice rate's design effect, which says over which conversations it is taken
    where groups are held, and in how many rounds it was undefined when it is (decision-162).
    A rate's Wilson interval always has width, so nothing else leaves it out."""
    if point.design_effect is not None:
        effect = f"{point.design_effect:.2f}"
    else:
        effect = f"undefined in {point.resampled_undefined_rounds} rounds"
    over = " over the resampled conversations" if point.resampled_count else ""
    return (
        f"{point.configuration.detector} {point.estimand} at {point.max_fpr:.0%} on the "
        f"{point.slice} slice: design effect {effect}{over}"
    )


def parser() -> argparse.ArgumentParser:
    resolved = run_sentinel_pan2012.resolved
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=("preflight", "run"))
    p.add_argument("--data", type=resolved, default=run_d1_pan2012.DATA)
    # run_sentinel_pan2012.cached_sweep_inputs reads these two under these names.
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
    sentinel, d1 = Committed.read(args.sentinel_sweep), Committed.read(args.d1_sweep)
    check_committed(sentinel.sweep, d1.sweep, read_gate_file(args.gate_file).rule_fingerprint)
    sample, sources = paired_sample(args, sentinel, d1)
    report_preflight(sample, sentinel.sweep, d1.sweep)
    if args.step == "run":
        run(sample, sources, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
