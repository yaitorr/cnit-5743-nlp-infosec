"""Sentinel's subset sweeps and the full-versus-subset check (TASK-39 AC #1 and #3).

Sentinel's ``full-split`` and ``subset`` numbers differ for three reasons at once: the sample, the
50-message cap and the threshold. Its per-message log ratios are cached (TASK-11), so the three are
separated one change at a time without running Sentinel again (docs/evaluation-subset.md):

1. ``CHECK_SAMPLE``: the realized subset, uncapped, at the full split's thresholds, keeping every
   realized conversation (decision-116). Checked against the committed full-split rows
   (``sample_check``, decision-124). Runs before d1's test-read gate, from the run folder's file
   names alone (decision-123), and its report is what the gate file attests.
2. ``CHECK_CAP``: capped at 50 messages, still at the full split's thresholds, leaving out the
   conversations d1 could not read or failed on.
3. ``COMPARISON``: capped, at the threshold set on the realized validation negatives. The rows d1
   is compared with.

Steps 2 and 3 need d1's unreadable and failed ids, which only the gate may reveal (decisions 118
and 123): they read the combined run cache that ``d1_results.combine_pan2012`` writes once the gate
has opened, so both detectors leave out the one private list of a stopped run (decision-122).

Everything here returns sweep files and aggregates. Per-conversation inputs (the cache, the run's
ids) stay in memory; nothing here prints or writes an id.
"""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import (
    Configuration,
    Evaluation,
    Slice,
    SweepFile,
    SweepMeta,
)
from grooming_eval.sentinel_run import CachedConversation

# --- The three sweeps ---------------------------------------------------------------------------


def subset_order(
    records: Sequence[CachedConversation], *, order_sha256: str
) -> list[tuple[Group, str]]:
    """decision-77's whole order, rebuilt from the cached validation and test records
    (``evaluation_order``), and refused with ``ValueError`` unless it hashes
    (``d1_run.order_sha256``) to the run's recorded ``order_sha256``: the Sentinel sweeps must walk
    the order d1 walked, not a quietly different one (for example a cache from another carve-out).
    """
    raise NotImplementedError


def step_records(
    records: Sequence[CachedConversation],
    realized: Sequence[tuple[Group, str]],
    evaluation: Evaluation,
    *,
    left_out: Set[str],
) -> list[CachedConversation]:
    """The cached records one step sweeps, validation and test, in the cache's order.

    Test: the realized test positives and negatives, less ``left_out``. Validation: every cached
    validation record when ``evaluation.threshold_source`` is ``validation`` (the full split's
    thresholds; ``sweep`` checks all of them are there), otherwise the realized validation
    negatives less ``left_out``. Validation positives are dropped either way, since thresholds are
    set on negatives only. Raises ``ValueError`` for a realized id with no cached record, and for a
    ``left_out`` id that is not realized.
    """
    raise NotImplementedError


def subset_sweep(
    records: Sequence[CachedConversation],
    realized: Sequence[tuple[Group, str]],
    evaluation: Evaluation,
    *,
    counts: Mapping[str, object],
    unreadable: Set[str],
    failed: Set[str],
    meta: SweepMeta,
    near_tolerance: float,
) -> SweepFile:
    """One step's sweep over every Sentinel configuration (``sentinel_run.configurations``).

    The sampling is ``subset_sampling(counts, realized, unreadable=..., failed=...)``; the records
    are ``step_records`` with the same exclusions; the inputs are ``sentinel_run.sweep_inputs``
    with ``cap=evaluation.prefix_cap`` (decision-125); the grid is ``GRID`` uncapped and
    ``SUBSET_GRID`` capped. ``CHECK_SAMPLE`` must be called with empty ``unreadable`` and
    ``failed`` (decision-116) and steps 2 and 3 with the run's, and ``FULL_SPLIT`` is refused: each
    with ``ValueError``.
    """
    raise NotImplementedError


# --- Step 1: the sample check (decision-124) ---------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PointCheck:
    """One cell of step 1 against the full split: a configuration, ``max_fpr`` and slice (the
    rates do not depend on the anchor). Counts only.

    ``recall_in_interval`` and ``fpr_in_interval`` say whether the full split's rate lies inside
    the step-1 rate's 95% Wilson interval (``report.Rate.wilson``); ``tp_equal`` is ``None`` unless
    every positive was reached, when it says whether the true positives are equal. ``passed`` is
    the conjunction that applies. ``reported`` marks decision-76's points, which alone gate.
    """

    configuration: Configuration
    max_fpr: float
    slice: Slice
    reported: bool
    full_tp: int
    full_n_positives: int
    full_fp: int
    full_n_negatives: int
    sample_tp: int
    sample_n_positives: int
    sample_fp: int
    sample_n_negatives: int
    tp_equal: bool | None
    recall_in_interval: bool
    fpr_in_interval: bool
    full_precision: float
    sample_precision: float  # the population estimate (decision-115); reported, never gating
    passed: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class SampleCheck:
    """Step 1's verdict. ``settings_differ`` names every setting (thresholds, selection counts,
    near tolerance, near rule, per configuration and ``max_fpr``) on which step 1 differs from the
    full split, which a correct run never does; ``passed`` requires it empty and every reported
    point passed. ``below_floor`` is carried from the sampling (decision-106)."""

    all_positives_reached: bool
    settings_differ: tuple[str, ...]
    points: tuple[PointCheck, ...]
    below_floor: bool
    passed: bool


def sample_check(full: SweepFile, sample: SweepFile) -> SampleCheck:
    """Compare step 1 (``sample``, a ``CHECK_SAMPLE`` file) with the committed full split
    (``full``, a ``FULL_SPLIT`` file) cell by cell, at every ``max_fpr`` both hold and every slice.
    Raises ``ValueError`` if either file is not the evaluation named, or their configurations or
    rates differ."""
    raise NotImplementedError


# --- Steps 2 and 3: what each change costs ------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class StepChange:
    """From one step to the next, for one configuration, ``max_fpr`` and slice: the counts before
    and after, and the threshold before and after (equal from step 1 to 2). Counts only."""

    configuration: Configuration
    max_fpr: float
    slice: Slice
    threshold_before: float
    threshold_after: float
    tp_before: int
    tp_after: int
    n_positives_before: int
    n_positives_after: int
    fp_before: int
    fp_after: int
    n_negatives_before: int
    n_negatives_after: int


@dataclass(frozen=True, slots=True, kw_only=True)
class SubsetCheck:
    """The whole check: step 1's verdict, the change from step 1 to 2 (cap and exclusion
    together), the change from step 2 to 3 (threshold), and the exclusion's size per group
    (unreadable and failed, from the sampling)."""

    sample: SampleCheck
    cap: tuple[StepChange, ...]
    threshold: tuple[StepChange, ...]
    excluded: Mapping[Group, tuple[int, int]]  # (unreadable, failed)


def subset_check(
    full: SweepFile, sample: SweepFile, cap: SweepFile, comparison: SweepFile
) -> SubsetCheck:
    """``sample_check(full, sample)`` with steps 2 and 3's changes. Raises ``ValueError`` if a
    file is not the evaluation its position names, or ``cap`` and ``comparison`` describe
    different samplings (the left-out lists must be the same)."""
    raise NotImplementedError


def check_document(check: SampleCheck | SubsetCheck) -> dict[str, object]:
    """The check as the JSON document committed beside the sweeps (docs/evaluation-subset.md):
    a kind, a schema and the fields above, no id. ``check_from_document`` reads it back."""
    raise NotImplementedError


def check_from_document(document: Mapping[str, object]) -> SampleCheck | SubsetCheck:
    """Read ``check_document``'s output back; raises ``ValueError`` on another kind or schema."""
    raise NotImplementedError
