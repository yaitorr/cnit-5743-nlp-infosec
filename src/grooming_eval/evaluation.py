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

import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import NamedTuple

from grooming_eval.data import Split, only
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.harness import ScoredConversation, first_flag
from grooming_eval.metrics import detection_curve, latency_f1, p_from_anchor, threshold_at_fpr
from grooming_eval.private_io import is_private, replacing

SWEEP_SCHEMA = 1


class Slice(StrEnum):
    """Which conversations a row is computed on (decision-56)."""

    FULL = "full"
    FLAGGED = "flagged"


def in_flagged_slice(record: ScoredConversation) -> bool:
    """At least ``MIN_MESSAGES`` non-empty messages and at least ``MIN_AUTHORS`` authors."""
    return len(record.scores) >= MIN_MESSAGES and record.has_multiple_authors


SLICES: Mapping[Slice, Callable[[ScoredConversation], bool]] = MappingProxyType(
    {Slice.FULL: lambda _record: True, Slice.FLAGGED: in_flagged_slice}
)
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
    return [r.scores for r in only(Split.VALIDATION, records) if not r.label]


def flag_positions(
    records: Sequence[ScoredConversation], threshold: float
) -> tuple[list[bool], list[int | None]]:
    """Each record's label and ``first_flag`` position at ``threshold``, in input order."""
    return [r.label for r in records], [first_flag(r.scores, threshold) for r in records]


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

    def __post_init__(self) -> None:
        # A grid is fixed before the run; a malformed one would give silently odd rows.
        for name in ("max_fprs", "p_anchors", "slices"):
            values = getattr(self, name)
            if not values or len(set(values)) != len(values):
                raise ValueError(f"{name} must be non-empty without repeats, got {values}")
        if self.max_messages < 1:
            raise ValueError(f"max_messages must be at least 1, got {self.max_messages}")
        if not self.near_tolerance >= 0:  # also refuses NaN
            raise ValueError(f"near_tolerance must be at least 0, got {self.near_tolerance}")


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
    n_near_positives: int  # slice's test positives with |highest score - threshold| <= tolerance
    n_near_negatives: int  # the slice's test negatives likewise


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
    ``test`` record is ``Split.TEST``, and when a slice of ``test`` has no positives or no
    negatives (decision-79). Rows come out in grid order (``max_fpr``, then anchor, then
    slice; curves ``max_fpr`` then slice), never in conversation order.
    """
    test = list(only(Split.TEST, test))
    negatives = selection_negatives(validation)
    # Which records each slice holds does not depend on the threshold: decided once.
    in_slice = {s: [i for i, r in enumerate(test) if SLICES[s](r)] for s in grid.slices}
    for slice_, members in in_slice.items():
        # detection_curve would raise too; checking here names the slice (decision-79).
        for name, wanted in (("positives", True), ("negatives", False)):
            if all(test[i].label is not wanted for i in members):
                raise ValueError(f"the {slice_} slice of test has no {name} (decision-79)")
    test_maxima = [max(r.scores, default=None) for r in test]
    validation_maxima = {
        s: [max(r.scores, default=None) for r in validation if not r.label and SLICES[s](r)]
        for s in grid.slices
    }

    rows: list[SweepRow] = []
    curves: list[SweepCurve] = []
    for max_fpr in grid.max_fprs:
        point = threshold_at_fpr(negatives, max_fpr)
        labels, flagged_at = flag_positions(test, point.threshold)
        results = {}
        for slice_, members in in_slice.items():
            result = _SliceResult.of(
                [labels[i] for i in members],
                [flagged_at[i] for i in members],
                [test_maxima[i] for i in members],
                validation_maxima[slice_],
                point.threshold,
                grid.near_tolerance,
            )
            results[slice_] = result
            curve = detection_curve(
                result.labels, result.flagged_at, max_messages=grid.max_messages
            )
            curves.append(
                SweepCurve(
                    configuration=configuration,
                    max_fpr=max_fpr,
                    slice=slice_,
                    messages_seen=curve.positives.messages_seen,
                    positives_flagged=curve.positives.n_flagged,
                    n_positives=curve.positives.n_total,
                    negatives_flagged=curve.negatives.n_flagged,
                    n_negatives=curve.negatives.n_total,
                )
            )
        for anchor in grid.p_anchors:
            p = p_from_anchor(anchor)
            for slice_ in grid.slices:
                result = results[slice_]
                metrics = latency_f1(result.labels, result.flagged_at, p=p)
                rows.append(
                    SweepRow(
                        configuration=configuration,
                        max_fpr=max_fpr,
                        p_anchor=anchor,
                        p=p,
                        slice=slice_,
                        threshold=point.threshold,
                        selection_n_flagged=point.n_flagged,
                        selection_n_negatives=point.n_negatives,
                        validation_n_flagged=result.validation_n_flagged,
                        validation_n_negatives=result.validation_n_negatives,
                        tp=metrics.tp,
                        fp=metrics.fp,
                        fn=metrics.fn,
                        tn=metrics.tn,
                        precision=metrics.precision,
                        recall=metrics.recall,
                        f1=metrics.f1,
                        speed=metrics.speed,
                        f_latency=metrics.f_latency,
                        n_near_positives=result.n_near_positives,
                        n_near_negatives=result.n_near_negatives,
                    )
                )
    return rows, curves


class _SliceResult(NamedTuple):
    """One slice at one threshold: what its rows and its curve are computed from."""

    labels: list[bool]
    flagged_at: list[int | None]
    n_near_positives: int
    n_near_negatives: int
    validation_n_flagged: int
    validation_n_negatives: int

    @classmethod
    def of(
        cls,
        labels: list[bool],
        flagged_at: list[int | None],
        maxima: list[float | None],
        validation_maxima: list[float | None],
        threshold: float,
        near_tolerance: float,
    ) -> "_SliceResult":
        # A record is flagged exactly when its highest score reaches the threshold (first_flag),
        # so the highest score is also what decides whether a flag sits near the threshold.
        near = [
            label
            for label, m in zip(labels, maxima, strict=True)
            if m is not None and abs(m - threshold) <= near_tolerance
        ]
        return cls(
            labels=labels,
            flagged_at=flagged_at,
            n_near_positives=near.count(True),
            n_near_negatives=near.count(False),
            validation_n_flagged=sum(m is not None and m >= threshold for m in validation_maxima),
            validation_n_negatives=len(validation_maxima),
        )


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


ID_LIKE_KEYS = frozenset({"id", "ids", "conversation_id", "conversation_ids", "author", "authors"})


def write_sweep(sweep_file: SweepFile, path: Path) -> None:
    """Write ``sweep_file`` as indented JSON with ``allow_nan=False``. Refuses a path under a
    ``private`` directory (the file is meant to be committed) and any key in ``ID_LIKE_KEYS`` at
    any depth of ``meta``. An infinite threshold is written as ``"inf"`` or ``"-inf"``; any other
    NaN or infinite value raises. The document is encoded first and written through
    ``replacing``, so a refusal or a crash leaves no partial file.

    "Private" means a ``results/private`` or ``artifacts`` directory anywhere on the path, so the
    check holds for a path outside this checkout too."""
    if any(is_private(path, root=ancestor) for ancestor in path.absolute().parents):
        raise ValueError(f"{path} is in a private directory; the sweep is meant to be committed")
    if found := _id_like_keys(sweep_file.meta):
        raise ValueError(f"meta holds id-like keys {sorted(found)}; the sweep carries no ids")
    document = {
        "schema": sweep_file.schema,
        "grid": asdict(sweep_file.grid),
        "meta": sweep_file.meta,
        "rows": [asdict(row) | {"threshold": _number(row.threshold)} for row in sweep_file.rows],
        "curves": [asdict(curve) for curve in sweep_file.curves],
    }
    text = json.dumps(document, indent=2, allow_nan=False)  # raises before anything is written
    with replacing(path) as partial:
        partial.write_text(text + "\n", encoding="utf-8")


def read_sweep(path: Path) -> SweepFile:
    """Read a file written by ``write_sweep``; raises on an unknown schema. The notebook and later
    detectors' runs read sweeps through this."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schema") != SWEEP_SCHEMA:
        raise ValueError(
            f"{path}: sweep schema {document.get('schema')!r}, expected {SWEEP_SCHEMA}"
        )
    grid = document["grid"]
    return SweepFile(
        schema=SWEEP_SCHEMA,
        grid=Grid(
            **grid
            | {
                "max_fprs": tuple(grid["max_fprs"]),
                "p_anchors": tuple(grid["p_anchors"]),
                "slices": tuple(map(Slice, grid["slices"])),
            }
        ),
        meta=document["meta"],
        rows=tuple(
            SweepRow(**_labelled(row) | {"threshold": float(row["threshold"])})
            for row in document["rows"]
        ),
        curves=tuple(
            SweepCurve(
                **_labelled(curve)
                | {
                    key: tuple(curve[key])
                    for key in ("messages_seen", "positives_flagged", "negatives_flagged")
                }
            )
            for curve in document["curves"]
        ),
    )


def _number(value: float) -> float | str:
    """A threshold can be infinite (``threshold_at_fpr``); JSON has no infinity, so it is written
    as ``"inf"`` or ``"-inf"``, which ``float`` reads back. NaN stays a float and is refused."""
    return str(value) if math.isinf(value) else value


def _labelled(entry: dict) -> dict:
    """A row or curve as read, with its configuration and slice turned back into their types."""
    return entry | {
        "configuration": Configuration(**entry["configuration"]),
        "slice": Slice(entry["slice"]),
    }


def _id_like_keys(value: object) -> set[str]:
    """Keys in ``ID_LIKE_KEYS`` anywhere inside nested mappings and lists."""
    if isinstance(value, Mapping):
        found = {k for k in value if k in ID_LIKE_KEYS}
        return found.union(*(_id_like_keys(v) for v in value.values()))
    if isinstance(value, list | tuple):
        return set().union(*(_id_like_keys(v) for v in value))
    return set()
