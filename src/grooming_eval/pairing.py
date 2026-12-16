"""Which committed results describe one Sentinel versus d1 comparison (TASK-42 AC #3).

The results page and the report figures read several files that each claim to come from the same
two comparison sweeps: the uncertainty result (TASK-37), the full-versus-subset check (TASK-39) and
the first-flag placement (TASK-28). ``check_sources`` refuses a set of files that do not, so a
stale file cannot sit beside fresh ones unnoticed, and a file passed in the wrong role cannot
label one detector's numbers with the other's name.

Digests are of file bytes (``evaluation.Committed``), as the uncertainty script took them; the
check and the placement stored ``subset_check.sweep_digest``, equal while ``write_sweep`` writes
``sweep_text`` byte for byte (pinned by a test on the committed files).

``SOURCES`` names the committed files, so the page, the report figures and the tests read the same
ones; ``by_detector`` orders comparison sweeps by the detector each holds, so whatever draws them
names each from its own contents.

Reads committed aggregates only; problems name files, groups and points, never an id.
"""

from collections.abc import Iterator, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

from grooming_eval.d1_results import SWEEP_FILE as D1_SWEEP_FILE
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    FULL_SPLIT,
    Committed,
    NotPaired,
    SweepFile,
    describe,
    paired_problems,
)
from grooming_eval.placement_results import PLACEMENT_FILE, PlacementFile, read_placement
from grooming_eval.report import DETECTOR_NAMES
from grooming_eval.sentinel_run import (
    CHECK_CAP_SWEEP_FILE,
    CHECK_SAMPLE_SWEEP_FILE,
    SUBSET_SWEEP_FILE,
    SWEEP_FILE,
)
from grooming_eval.subset_check import SUBSET_CHECK_FILE, SampleCheck, SubsetCheck, read_check
from grooming_eval.uncertainty import UNCERTAINTY_FILE, ComparisonUncertainty, read_uncertainty

SOURCES: Mapping[str, str] = MappingProxyType(
    {
        "full": SWEEP_FILE,
        "sentinel": SUBSET_SWEEP_FILE,
        "d1": D1_SWEEP_FILE.name,
        "uncertainty": UNCERTAINTY_FILE.name,
        "check": SUBSET_CHECK_FILE,
        "check_sample_sweep": CHECK_SAMPLE_SWEEP_FILE,
        "check_cap_sweep": CHECK_CAP_SWEEP_FILE,
        "placement": PLACEMENT_FILE.name,
    }
)
"""Each ``check_sources`` keyword's committed file, by its name under ``results/``."""

_READERS = {
    "full": Committed.read,
    "sentinel": Committed.read,
    "d1": Committed.read,
    "uncertainty": read_uncertainty,
    "check": read_check,
    "check_sample_sweep": Committed.read,
    "check_cap_sweep": Committed.read,
    "placement": read_placement,
}


def read_sources(results: Path) -> dict[str, Any] | None:
    """``check_sources``' keyword arguments, read from ``SOURCES`` under ``results``, with a
    dependent file that is not there yet as ``None``. ``None`` while any of the three sweeps is
    missing: there is no comparison to check."""
    paths = {role: results / name for role, name in SOURCES.items()}
    if not all(paths[role].exists() for role in ("full", "sentinel", "d1")):
        return None
    return {role: _READERS[role](path) if path.exists() else None for role, path in paths.items()}


def detectors(sweep: SweepFile) -> set[str]:
    """The detectors a sweep holds, in its rows and its reported points."""
    return {row.configuration.detector for row in sweep.rows} | {
        point.configuration.detector for point in sweep.meta.reported
    }


def detector_of(sweep: SweepFile) -> str:
    """The one known detector ``sweep`` holds, which reports one configuration. Raises
    ``ValueError`` otherwise: a figure labels a reported point by its target alone."""
    found = detectors(sweep)
    if len(found) != 1 or not found <= DETECTOR_NAMES.keys():
        raise ValueError(f"a comparison sweep holds one known detector, not {sorted(found)}")
    if len({point.configuration for point in sweep.meta.reported}) != 1:
        raise ValueError("a comparison sweep reports one configuration")
    return found.pop()


def by_detector(*sweeps: SweepFile) -> list[tuple[str, SweepFile]]:
    """Two or more comparison sweeps in ``DETECTOR_NAMES`` order, each with its ``detector_of``.
    Raises ``NotPaired`` unless each pairs with the first (``evaluation.paired_problems``), and
    ``ValueError`` on fewer than two or one detector twice. Whatever draws them names and
    colours each from its own file, so passing them in another order changes nothing."""
    if len(sweeps) < 2:
        raise ValueError("a comparison sets two or more sweeps side by side")
    first, *rest = sweeps
    if problems := [problem for sweep in rest for problem in paired_problems(first, sweep)]:
        raise NotPaired(problems)
    found: dict[str, SweepFile] = {}
    for sweep in sweeps:
        if (detector := detector_of(sweep)) in found:
            raise ValueError(f"two sweeps of {detector}")
        found[detector] = sweep
    return [(detector, found[detector]) for detector in DETECTOR_NAMES if detector in found]


def check_sources(
    *,
    full: Committed,
    sentinel: Committed,
    d1: Committed,
    uncertainty: ComparisonUncertainty | None = None,
    check: SampleCheck | SubsetCheck | None = None,
    check_sample_sweep: Committed | None = None,
    check_cap_sweep: Committed | None = None,
    placement: PlacementFile | None = None,
) -> None:
    """Raise ``NotPaired``, with every problem, unless the files describe one comparison:

    * ``sentinel`` and ``d1`` pass ``evaluation.check_paired``, and each holds only its role's
      detector, in its rows and its reported points;
    * ``full`` is Sentinel's whole-test-set sweep of PAN-2012;
    * the uncertainty result names ``sentinel`` and ``d1`` as its sources;
    * the check is the whole check (all three steps, not step 1 alone), starting at ``full`` and
      ending at ``sentinel``, on ``sentinel``'s sample (each group's realized count and id hash);
    * with the whole check, ``check_sample_sweep`` and ``check_cap_sweep`` are there and are
      steps 1 and 2's sweeps, the very files it was computed from (it names their digests, so it
      cannot be verified without them); without a check they are not read;
    * each placement row reproduces the sweep of its evaluation and detector: ``full`` for
      Sentinel's whole-test-set rows, ``sentinel`` or ``d1`` for comparison rows.

    A dependent file passed as ``None`` is not checked: the caller passes what it shows."""
    problems = paired_problems(sentinel.sweep, d1.sweep)
    problems += _mismatches(full, sentinel, d1, uncertainty, check, placement)
    problems += _step_mismatches(check, check_sample_sweep, check_cap_sweep)
    if problems:
        raise NotPaired(problems)


def _mismatches(
    full: Committed,
    sentinel: Committed,
    d1: Committed,
    uncertainty: ComparisonUncertainty | None,
    check: SampleCheck | SubsetCheck | None,
    placement: PlacementFile | None,
) -> Iterator[str]:
    for role, committed in (("sentinel", full), ("sentinel", sentinel), ("d1", d1)):
        if (found := detectors(committed.sweep)) != {role}:
            yield f"a file passed as {role}'s holds {', '.join(sorted(found))}"
    if full.sweep.evaluation != FULL_SPLIT or full.sweep.meta.dataset != "pan2012":
        yield "the full sweep is not PAN-2012's whole test split"
    if uncertainty is not None:
        sources = uncertainty.sources
        if sources.sentinel_sweep_sha256 != sentinel.sha256:
            yield "the uncertainty result was not computed from Sentinel's comparison sweep"
        if sources.d1_sweep_sha256 != d1.sha256:
            yield "the uncertainty result was not computed from d1's comparison sweep"
    if isinstance(check, SampleCheck):
        yield "the check stops at step 1; the page shows all three steps"
    elif check is not None:
        yield from _check_mismatches(check, full, sentinel)
    if placement is not None:
        expected = {
            (FULL_SPLIT, "sentinel"): full.sha256,
            (COMPARISON, "sentinel"): sentinel.sha256,
            (COMPARISON, "d1"): d1.sha256,
        }
        for row in placement.rows:
            where = (
                f"the placement row for {row.configuration.detector} on "
                f"{describe(row.evaluation)} at {row.max_fpr:.0%}, {row.slice} slice"
            )
            key = (row.evaluation, row.configuration.detector)
            if key not in expected:
                yield f"{where} is on an evaluation the page does not pair"
            elif row.sweep_sha256 != expected[key]:
                yield f"{where} does not reproduce the committed sweep"


def _check_mismatches(check: SubsetCheck, full: Committed, sentinel: Committed) -> Iterator[str]:
    inputs = check.sample.inputs
    if inputs.full_sha256 != full.sha256:
        yield "the subset check does not start from the full sweep"
    if inputs.comparison_sha256 != sentinel.sha256:
        yield "the subset check does not end at Sentinel's comparison sweep"
    if sentinel.sweep.sampling is not None:
        for group, counts in sentinel.sweep.sampling.groups.items():
            if (inputs.realized[group], inputs.realized_ids_sha256[group]) != (
                counts.realized,
                counts.realized_ids_sha256,
            ):
                yield f"the subset check realized a different {group} sample"


def _step_mismatches(
    check: SampleCheck | SubsetCheck | None,
    check_sample_sweep: Committed | None,
    check_cap_sweep: Committed | None,
) -> Iterator[str]:
    if not isinstance(check, SubsetCheck):  # no check, or one stopping at step 1 (refused above)
        return
    inputs = check.sample.inputs
    for name, committed, evaluation, digest in (
        ("step 1", check_sample_sweep, CHECK_SAMPLE, inputs.sample_sha256),
        ("step 2", check_cap_sweep, CHECK_CAP, inputs.capped_sha256),
    ):
        if committed is None:
            yield f"the subset check's {name} sweep is missing"
        elif committed.sweep.evaluation != evaluation:
            yield f"the file passed as {name}'s sweep is {describe(committed.sweep.evaluation)}"
        elif committed.sha256 != digest:
            yield f"the subset check was not computed from the committed {name} sweep"
