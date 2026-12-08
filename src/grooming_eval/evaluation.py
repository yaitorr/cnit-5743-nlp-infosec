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
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import NamedTuple

from grooming_eval.data import Split, only
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.leakage import LeakageCounts
from grooming_eval.data.validation import CarveOutCounts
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
    Nothing here is in a detector's score units; the near-threshold tolerance, which is, is a
    ``sweep`` argument (decision-81).
    """

    max_fprs: tuple[float, ...]
    p_anchors: tuple[int, ...]
    max_messages: int
    slices: tuple[Slice, ...]

    def __post_init__(self) -> None:
        # A grid is fixed before the run; a malformed one would give silently odd rows.
        for name in ("max_fprs", "p_anchors", "slices"):
            values = getattr(self, name)
            if not values or len(set(values)) != len(values):
                raise ValueError(f"{name} must be non-empty without repeats, got {values}")
        if self.max_messages < 1:
            raise ValueError(f"max_messages must be at least 1, got {self.max_messages}")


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
    near_tolerance: float  # in this configuration's score units; see n_near_*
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
    *,
    near_tolerance: float,
) -> tuple[list[SweepRow], list[SweepCurve]]:
    """Every row and curve of ``grid`` for one configuration.

    ``near_tolerance`` is how close a conversation's highest score may sit to the threshold before
    its flag is counted as one batch noise could flip. It is in this configuration's score units,
    so each configuration passes its own (for Sentinel, 10 x noise_floor, decision-35; approximate
    for skewness) and every row records it (decision-81).

    For each ``max_fpr``: one threshold from ``threshold_at_fpr(selection_negatives(validation))``,
    applied unchanged to every slice of ``test`` (decision-75); ``latency_f1`` at each anchor's
    ``p``; ``detection_curve`` up to ``grid.max_messages``. Raises ``ValueError`` unless every
    ``test`` record is ``Split.TEST``, and when a slice of ``test`` has no positives or no
    negatives (decision-79). Rows come out in grid order (``max_fpr``, then anchor, then
    slice; curves ``max_fpr`` then slice), never in conversation order.
    """
    if not (math.isfinite(near_tolerance) and near_tolerance >= 0):
        raise ValueError(f"near_tolerance must be finite and at least 0, got {near_tolerance}")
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
                near_tolerance,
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
                        near_tolerance=near_tolerance,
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


ID_LIKE_KEYS = frozenset({"id", "ids", "conversation_id", "conversation_ids", "author", "authors"})

Setting = str | int | float
"""A pin or setting value: one scalar, never a list, so no list of ids can ride along."""

TOKEN = re.compile(r"[A-Za-z0-9_.:/+-]{1,64}")
"""Every string in ``SweepMeta`` (keys, settings, names, the salt) must be one short token: no
spaces or commas, so neither chat text nor a joined list of ids fits. A single id-shaped token
cannot be told from a setting; that residue is accepted (decision-81)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ReportedPoint:
    """An operating point the report quotes, for example clipped skewness at a 5% target."""

    configuration: Configuration
    max_fpr: float


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepMeta:
    """What a reader needs to trust and reproduce the sweep, built only from counts and scalars.

    Typed rather than a free-form mapping, so nothing but these fields can reach the committed file
    (decisions 40 and 81): ``pins`` (environment, encoder revision, Sentinel commit, versions) and
    ``settings`` (``top_k``, the index ratio and seed, the leakage minimum, ...) hold one scalar per
    str key, and no key may be id-like. ``leakage`` is ``None`` for a detector without an index
    (d1). Annotations are not enforced by Python, so ``check_meta`` checks every leaf, here and
    again in ``write_sweep`` (the dicts could be changed in between). Not hashable: it holds dicts.
    """

    dataset: str
    pins: Mapping[str, Setting]
    settings: Mapping[str, Setting]
    carve_out: CarveOutCounts
    leakage: LeakageCounts | None
    reported: tuple[ReportedPoint, ...]

    def __post_init__(self) -> None:
        check_meta(self)


def check_meta(meta: SweepMeta) -> None:
    """Raise ``ValueError`` unless ``meta`` holds only its own types, counts and short tokens."""
    reported = meta.reported if isinstance(meta.reported, tuple) else None
    if (
        not isinstance(meta.carve_out, CarveOutCounts)
        or not (meta.leakage is None or isinstance(meta.leakage, LeakageCounts))
        or reported is None
        or not all(isinstance(p, ReportedPoint) for p in reported)
        or not all(isinstance(p.configuration, Configuration) for p in reported)
    ):
        raise ValueError("meta's counts and reported points must be of their own types")
    for name in ("pins", "settings"):
        mapping = getattr(meta, name)
        if found := sorted(str(k) for k in mapping if k in ID_LIKE_KEYS):
            raise ValueError(f"{name} holds id-like keys {found}; the sweep carries no ids")
        if bad := sorted(str(k) for k, v in mapping.items() if not isinstance(v, Setting)):
            raise ValueError(f"{name} values must be one str, int or float each: {bad}")
    for where, leaf in _leaves(asdict(meta), "meta"):
        if isinstance(leaf, str) and not TOKEN.fullmatch(leaf):
            raise ValueError(f"{where}: strings in meta must be short tokens ({TOKEN.pattern})")
        if not isinstance(leaf, str | int | float | None):
            raise ValueError(f"{where}: meta holds a {type(leaf).__name__}")


def _leaves(value: object, where: str) -> Iterator[tuple[str, object]]:
    """Every key (as a leaf of its own) and every scalar in a tree of dicts and lists. Keys must
    be strings: JSON would turn any other key into one, so the meta would not read back equal."""
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{where}: meta keys must be strings, not {type(key).__name__}")
            yield f"{where} key", key
            yield from _leaves(item, f"{where}.{key}")
    elif isinstance(value, list | tuple):
        for item in value:
            if isinstance(item, str):  # count pairs are numbers; a list of strings is ids
                raise ValueError(f"{where}: a list of strings in meta")
            yield from _leaves(item, where)
    else:
        yield where, value


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepFile:
    """The committed sweep (decision-39): counts and rates only, no ids, no text. Format
    documented in ``docs/sweep-format.md``."""

    schema: int
    grid: Grid
    meta: SweepMeta
    rows: tuple[SweepRow, ...]
    curves: tuple[SweepCurve, ...]


def write_sweep(sweep_file: SweepFile, path: Path) -> None:
    """Write ``sweep_file`` as indented JSON with ``allow_nan=False``. Refuses a path under a
    ``private`` directory (the file is meant to be committed), and re-checks ``meta``. An infinite
    threshold is written as ``"inf"`` or ``"-inf"``; any other NaN or infinite value raises. The
    document is encoded first and written through ``replacing``, so a refusal or a crash leaves no
    partial file.

    "Private" means a ``results/private`` or ``artifacts`` directory anywhere on the path, so the
    check holds for a path outside this checkout too."""
    if any(is_private(path, root=ancestor) for ancestor in path.absolute().parents):
        raise ValueError(f"{path} is in a private directory; the sweep is meant to be committed")
    check_meta(sweep_file.meta)
    document = {
        "schema": sweep_file.schema,
        "grid": asdict(sweep_file.grid),
        "meta": asdict(sweep_file.meta),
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
        meta=_meta(document["meta"]),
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


def _meta(meta: dict) -> SweepMeta:
    expected = {f.name for f in fields(SweepMeta)}
    if meta.keys() != expected:
        raise ValueError(f"meta has keys {sorted(meta)}, expected {sorted(expected)}")
    leakage = meta["leakage"]
    return SweepMeta(
        dataset=meta["dataset"],
        pins=meta["pins"],
        settings=meta["settings"],
        carve_out=_counts(CarveOutCounts, meta["carve_out"]),
        leakage=None if leakage is None else _counts(LeakageCounts, leakage),
        reported=tuple(
            ReportedPoint(configuration=Configuration(**r["configuration"]), max_fpr=r["max_fpr"])
            for r in meta["reported"]
        ),
    )


def _counts[T](cls: type[T], values: dict) -> T:
    """A counts dataclass as read: JSON turned its (negatives, positives) pairs into lists."""
    return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in values.items()})
