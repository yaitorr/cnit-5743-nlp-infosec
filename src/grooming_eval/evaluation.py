"""From scored conversations to the committed sweep: the glue between the harness and the metrics.

The metrics take plain values (decision-42); this module maps ``ScoredConversation`` records to
them, for every detector (Sentinel in TASK-11, d1 in TASK-13, the cascade in TASK-18):

* ``selection_negatives``: the negatives' score sequences a threshold is chosen on. It refuses any
  record that is not ``Split.VALIDATION`` (TASK-11 AC #3, decision-72).
* ``flag_positions``: labels and first-flag positions at a threshold (``harness.first_flag``).
* ``SLICES``: which conversations a row covers; the flagged slice is at least 6 non-empty messages
  and at least two authors (decision-56).
* ``sweep``: one configuration's rows and curves over a grid fixed before the run (decision-39).
* ``SweepFile`` with ``write_sweep`` / ``read_sweep``: the committed file TASK-13 and TASK-18 reuse.

Nothing here reads text, and nothing written from it carries ids or dataset order (decision-40).
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from grooming_eval.harness import ScoredConversation

SWEEP_SCHEMA = 1


class Slice(StrEnum):
    """Which conversations a row is computed on (decision-56)."""

    FULL = "full"
    FLAGGED = "flagged"


def in_flagged_slice(record: ScoredConversation) -> bool:
    """At least ``MIN_MESSAGES`` non-empty messages and at least ``MIN_AUTHORS`` authors."""
    raise NotImplementedError


SLICES: Mapping[Slice, Callable[[ScoredConversation], bool]]
"""Each slice's membership test. A new grouping (TASK-15's slang vs standard English) adds an entry
here, not a branch in ``sweep``."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Configuration:
    """Labels of one detector setting. The notebook filters every detector's rows on these keys.

    For example ``Configuration(detector="sentinel", score="clipped", aggregator="skewness")``; d1
    and the cascade fill ``score`` and ``aggregator`` with their own names (TASK-13, TASK-18).
    """

    detector: str
    score: str
    aggregator: str


def selection_negatives(records: Iterable[ScoredConversation]) -> list[tuple[float, ...]]:
    """The score sequences of the negatives among ``records``, for ``threshold_at_fpr``.

    Raises ``ValueError`` on the first record that is not ``Split.VALIDATION``: train records score
    too high against an index built from train, and test is never used to choose (AC #3).
    """
    raise NotImplementedError


def flag_positions(
    records: Sequence[ScoredConversation], threshold: float
) -> tuple[list[bool], list[int | None]]:
    """Each record's label and ``first_flag`` position at ``threshold``, in input order."""
    raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class Grid:
    """Sweep values fixed before the run (TASK-11 AC #5); every detector uses the same grid.

    The latency penalty is given by its anchor ``m`` (the message at which a flag earns half
    credit), and ``p = p_from_anchor(m)``: 15 is decision-53's, 90 is Vogt's ``ln(3)/89``.
    ``near_tolerance`` is how close a conversation's highest score may sit to the threshold before
    its flag is counted as decided by batch noise (10 x noise_floor, decision-35).
    """

    max_fprs: tuple[float, ...]
    p_anchors: tuple[int, ...]
    max_messages: int
    slices: tuple[Slice, ...]
    near_tolerance: float


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepRow:
    """One grid cell for one configuration: every rate with its numerator and denominator.

    The threshold is chosen on all validation negatives (decision-75): ``selection_*`` are those
    counts, the same on every slice. ``validation_*`` are the counts on the row's slice of
    validation, whose rate can exceed ``max_fpr``. ``tp``..``f_latency`` are ``latency_f1`` on the
    row's slice of test.
    """

    configuration: Configuration
    max_fpr: float
    p_anchor: int
    p: float
    slice: Slice
    threshold: float
    selection_n_flagged: int
    selection_n_negatives: int
    validation_n_flagged: int
    validation_n_negatives: int
    tp: int
    fp: int
    fn: int
    tn: int
    precision: float
    recall: float
    f1: float
    speed: float | None
    f_latency: float
    n_near_positives: int  # test positives whose highest score is within near_tolerance
    n_near_negatives: int  # test negatives likewise


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepCurve:
    """Detection-rate curve counts (``FlagRates``) for one configuration, target rate and slice."""

    configuration: Configuration
    max_fpr: float
    slice: Slice
    messages_seen: tuple[int, ...]
    positives_flagged: tuple[int, ...]
    n_positives: int
    negatives_flagged: tuple[int, ...]
    n_negatives: int


def sweep(
    configuration: Configuration,
    validation: Sequence[ScoredConversation],
    test: Sequence[ScoredConversation],
    grid: Grid,
) -> tuple[list[SweepRow], list[SweepCurve]]:
    """Every row and curve of ``grid`` for one configuration.

    For each ``max_fpr``: one threshold from ``threshold_at_fpr(selection_negatives(validation))``,
    applied unchanged to every slice of ``test`` (decision-75); ``latency_f1`` at each anchor's
    ``p``; ``detection_curve`` up to ``grid.max_messages``. Raises ``ValueError`` unless every
    ``test`` record is ``Split.TEST``. Rows come out in grid order, never in conversation order.
    """
    raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepFile:
    """The committed sweep (decision-39): counts and rates only, no ids, no text.

    ``meta`` holds what a reader needs to trust and reproduce it: dataset, environment and pins,
    the scoring settings, carve-out and leakage counts, index sizes, and ``reported``, the
    operating points the report quotes (for example clipped skewness at 5%, with 1% alongside).
    Format documented in ``docs/sweep-format.md``.
    """

    schema: int
    grid: Grid
    meta: Mapping[str, object]
    rows: tuple[SweepRow, ...]
    curves: tuple[SweepCurve, ...]


def write_sweep(sweep_file: SweepFile, path: Path) -> None:
    """Write ``sweep_file`` as indented JSON with ``allow_nan=False``. Refuses a path under
    ``results/private/`` (it is meant to be committed) and any id-like key in ``meta``."""
    raise NotImplementedError


def read_sweep(path: Path) -> SweepFile:
    """Read a file written by ``write_sweep``; raises on an unknown schema. The notebook and later
    detectors' runs read sweeps through this."""
    raise NotImplementedError
