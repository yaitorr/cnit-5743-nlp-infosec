"""The full-versus-subset check (TASK-39 AC #3): how far a detector's subset rows sit from its
full-split rows, and why, one change at a time (docs/evaluation-subset.md).

Step 1 (``CHECK_SAMPLE``) tests the sampling and the prevalence correction alone, against the
committed full split (``sample_check``, decision-124). It runs before d1's test-read gate
(decision-128), and the gate file attests its report (decision-118). Steps 2 (``CHECK_CAP``) and 3
(``COMPARISON``) give what the cap with the exclusion, and then the subset threshold, change
(``subset_check``).

Reads ``SweepFile``s only, so it serves any detector and the results page can import it without
the detectors. Everything is counts per cell and digests of files: no id, no text. Derived
fields are properties, so a document read back cannot contradict itself.

The Wilson interval is ``report.Rate.wilson``, the interval the results page already uses, so a
core module imports a display module here: ``Rate`` has no dependency beyond ``evaluation``.
"""

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from statistics import NormalDist
from types import MappingProxyType
from typing import NamedTuple

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import (
    CHECK_CAP,
    CHECK_SAMPLE,
    COMPARISON,
    EARLY_ANCHOR,
    FULL_SPLIT,
    Configuration,
    Evaluation,
    Slice,
    SweepFile,
    SweepRow,
    json_number,
    sweep_text,
)
from grooming_eval.private_io import write_committed
from grooming_eval.report import Rate

CHECK_KIND = "subset-check"
CHECK_SCHEMA = 2  # 2: alpha, family and z, the Bonferroni-corrected width (decision-151)
INTERVAL = "wilson"  # report.Rate.wilson
ALPHA = 0.05  # the family-wise error step 1's verdict allows (decision-151)
NOTHING_GATES = "no reported point is in the grid, so nothing would gate the check"


def bonferroni_z(family: int) -> float:
    """The two-sided width at which each of ``family`` intervals misses with probability
    ``ALPHA / family``, so a fine sample fails the verdict with probability at most ``ALPHA``.
    For a verdict that needs every test to pass, Holm's first step is this one, so Holm would
    decide the same (decision-151). Raises ``ValueError`` on a family below 1."""
    if family < 1:
        raise ValueError(f"a family of {family} tests has no interval width")
    return NormalDist().inv_cdf(1 - ALPHA / (2 * family))


# --- Step 1: the sample check (decision-124) ---------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PointCheck:
    """One cell of step 1 against the full split: a configuration, ``max_fpr`` and slice, at
    ``EARLY_ANCHOR`` (``sample_check`` refuses files whose counts differ across anchors, which
    they never should: the threshold does not depend on the anchor). Counts only.

    ``all_positives_reached`` comes from the sampling. ``reported`` marks the full file's
    ``meta.reported`` points (for Sentinel, decision-76's), which alone gate the check.
    ``full_precision`` and ``sample_precision`` (a population estimate, decision-115) are reported,
    never gating. ``z`` is the check's width (``SampleCheck.z``), held per cell so the verdicts can
    be properties.
    """

    configuration: Configuration
    max_fpr: float
    slice: Slice
    reported: bool
    all_positives_reached: bool
    full_tp: int
    full_n_positives: int
    full_fp: int
    full_n_negatives: int
    sample_tp: int
    sample_n_positives: int
    sample_fp: int
    sample_n_negatives: int
    full_precision: float
    sample_precision: float
    z: float

    @property
    def tp_equal(self) -> bool | None:
        """Whether the true positives and the positives are equal, so recall is too; ``None`` unless
        every positive was reached."""
        if not self.all_positives_reached:
            return None
        # Equal recall too: the same positives counted, not only as many caught (decision-124).
        return (self.full_tp, self.full_n_positives) == (self.sample_tp, self.sample_n_positives)

    @property
    def recall_in_interval(self) -> bool:
        """Whether the full split's recall lies in the sample's Wilson interval at ``z``."""
        return _in_interval(
            Rate(k=self.sample_tp, n=self.sample_n_positives),
            Rate(k=self.full_tp, n=self.full_n_positives),
            self.z,
        )

    @property
    def fpr_in_interval(self) -> bool:
        """Whether the full split's false-positive rate lies in the sample's Wilson interval at
        ``z``."""
        return _in_interval(
            Rate(k=self.sample_fp, n=self.sample_n_negatives),
            Rate(k=self.full_fp, n=self.full_n_negatives),
            self.z,
        )

    @property
    def passed(self) -> bool:
        """``tp_equal`` when every positive was reached, else ``recall_in_interval``; and
        ``fpr_in_interval`` either way (decision-124)."""
        recall = self.tp_equal if self.all_positives_reached else self.recall_in_interval
        return bool(recall) and self.fpr_in_interval

    @property
    def n_interval_tests(self) -> int:
        """How many interval tests this cell's verdict rests on: the false-positive rate's, and
        recall's unless every positive was reached."""
        return _interval_tests(all_positives_reached=self.all_positives_reached)


def _interval_tests(*, all_positives_reached: bool) -> int:
    """A cell's interval tests: the false-positive rate's, and recall's unless every positive was
    reached, where exact equality, no statistical test, replaces it (decision-151)."""
    return 1 if all_positives_reached else 2


def _in_interval(sample: Rate, full: Rate, z: float) -> bool:
    """Whether ``full``'s rate lies in ``sample``'s Wilson interval at ``z``, bounds included. A
    side with no conversations has no rate, so it holds no evidence and the cell does not pass."""
    interval = sample.wilson(z)
    if interval is None or full.value is None:
        return False
    low, high = interval
    return low <= full.value <= high


@dataclass(frozen=True, slots=True, kw_only=True)
class SettingDifference:
    """A setting on which step 1 differs from the full split, which a correct run never does:
    ``setting`` is one of ``threshold``, ``selection_n_flagged``, ``selection_n_negatives``,
    ``near_tolerance`` or ``near_rule``. Names and numbers only."""

    configuration: Configuration
    max_fpr: float
    setting: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Inputs:
    """What a check was computed from, so a check from a rehearsal or a stale cache cannot pass
    for the real one (decision-118's gate file attests a check document). ``*_sha256`` are each
    sweep file's digest (``sweep_digest``: of the bytes ``write_sweep`` writes); ``realized`` and
    ``realized_ids_sha256`` are the sample's per group, from its sampling. No id."""

    full_sha256: str
    sample_sha256: str
    capped_sha256: str | None
    comparison_sha256: str | None
    realized: Mapping[Group, int]
    realized_ids_sha256: Mapping[Group, str]


@dataclass(frozen=True, slots=True, kw_only=True)
class SampleCheck:
    """Step 1's verdict. ``below_floor`` is the sample's (decision-106). Every cell is judged at
    one width, ``z``, corrected for the ``family`` of interval tests the verdict rests on
    (decision-151); the cells that do not gate share it, so a document has one width."""

    inputs: Inputs
    differences: tuple[SettingDifference, ...]
    points: tuple[PointCheck, ...]
    below_floor: bool

    def __post_init__(self) -> None:
        """Raises ``ValueError`` if no cell gates, or a cell's width is not the family's."""
        if self.family == 0:
            raise ValueError(NOTHING_GATES)
        if any(p.z != self.z for p in self.points):
            raise ValueError(f"a cell's width is not z = {self.z} for a family of {self.family}")

    @property
    def family(self) -> int:
        """The number of interval tests at the reported points, which alone gate."""
        return sum(p.n_interval_tests for p in self.points if p.reported)

    @property
    def z(self) -> float:
        """The width of every cell's intervals: Bonferroni's for ``family`` (decision-151)."""
        return bonferroni_z(self.family)

    @property
    def level(self) -> float:
        """Each interval's confidence level, ``1 - ALPHA / family``: 99.375% for 8 tests."""
        return 1 - ALPHA / self.family

    @property
    def passed(self) -> bool:
        """No setting differs and every reported point passed (decision-124)."""
        return not self.differences and all(p.passed for p in self.points if p.reported)


def sweep_digest(sweep: SweepFile) -> str:
    """SHA-256 of ``sweep`` as ``write_sweep`` writes it, so the digest of a file read back equals
    the digest of the file computed."""
    return hashlib.sha256(sweep_text(sweep).encode("utf-8")).hexdigest()


type Cell = tuple[Configuration, float, Slice]

SETTINGS = (
    "threshold",
    "selection_n_flagged",
    "selection_n_negatives",
    "near_tolerance",
    "near_rule",
)
"""What step 1 must share with the full split, per configuration and rate (decision-124 point 3).
The same on every slice, so read on the full slice."""

ANCHOR_FREE = (*SETTINGS, "tp", "fp", "fn", "tn", "n_near_positives", "n_near_negatives")
"""Row fields that do not depend on the anchor: a file where they do is broken."""


def _cells(sweep: SweepFile, name: str) -> dict[Cell, SweepRow]:
    """``sweep``'s rows at ``EARLY_ANCHOR``, by cell. Raises ``ValueError`` if a cell's counts or
    settings differ across anchors, or the grid has no ``EARLY_ANCHOR``."""
    if EARLY_ANCHOR not in sweep.grid.p_anchors:
        raise ValueError(f"the {name} file's grid has no anchor at {EARLY_ANCHOR}")
    first = {
        (row.configuration, row.max_fpr, row.slice): row
        for row in sweep.rows
        if row.p_anchor == EARLY_ANCHOR
    }
    for row in sweep.rows:
        early = first.get((row.configuration, row.max_fpr, row.slice))
        if early is None:
            raise ValueError(f"the {name} file has a cell with no row at anchor {EARLY_ANCHOR}")
        if any(getattr(row, f) != getattr(early, f) for f in ANCHOR_FREE):
            raise ValueError(
                f"the {name} file's counts for {row.configuration} at {row.max_fpr} differ "
                f"between anchors {EARLY_ANCHOR} and {row.p_anchor}"
            )
    return first


def _check_evaluation(sweep: SweepFile, expected: Evaluation, name: str) -> None:
    if sweep.evaluation != expected:
        raise ValueError(f"the {name} file has evaluation {sweep.evaluation}, expected {expected}")


def _same_cells(before: dict[Cell, SweepRow], after: dict[Cell, SweepRow], names: str) -> None:
    """Raise ``ValueError`` naming what differs if two files do not have the same cells."""
    for what, key in (
        ("configurations", lambda c: c[0]),
        ("rates", lambda c: c[1]),
        ("slices", lambda c: c[2]),
    ):
        if {key(c) for c in before} != {key(c) for c in after}:
            raise ValueError(f"{names} have different {what}")
    if before.keys() != after.keys():
        raise ValueError(f"{names} have different cells")


def sample_check(full: SweepFile, sample: SweepFile) -> SampleCheck:
    """Compare step 1 (a ``CHECK_SAMPLE`` file) with the full split (a ``FULL_SPLIT`` file) at
    every configuration, ``max_fpr`` and slice. ``n_validation_records`` differs by design and is
    not compared. Raises ``ValueError`` if a file is not the evaluation named, the configurations
    or rates differ, a file's counts differ across anchors, the files report different points, or
    no reported point is in the grid (a check that gates nothing cannot pass)."""
    _check_evaluation(full, FULL_SPLIT, "full-split")
    _check_evaluation(sample, CHECK_SAMPLE, "sample")
    full_cells, sample_cells = _cells(full, "full-split"), _cells(sample, "sample")
    _same_cells(full_cells, sample_cells, "the full-split and sample files")
    reported = {(r.configuration, r.max_fpr) for r in full.meta.reported}
    if reported != {(r.configuration, r.max_fpr) for r in sample.meta.reported}:
        raise ValueError("the full-split and sample files report different points")
    n_reported_cells = sum(cell[:2] in reported for cell in full_cells)
    if n_reported_cells == 0:
        raise ValueError(NOTHING_GATES)
    positives = sample.sampling.groups[Group.TEST_POSITIVES]
    all_reached = positives.realized == positives.population
    z = bonferroni_z(n_reported_cells * _interval_tests(all_positives_reached=all_reached))
    differences = tuple(
        SettingDifference(configuration=configuration, max_fpr=max_fpr, setting=setting)
        for (configuration, max_fpr, slice_), row in full_cells.items()
        if slice_ is Slice.FULL
        for setting in SETTINGS
        if getattr(row, setting) != getattr(sample_cells[configuration, max_fpr, slice_], setting)
    )
    points = tuple(
        PointCheck(
            configuration=configuration,
            max_fpr=max_fpr,
            slice=slice_,
            reported=(configuration, max_fpr) in reported,
            all_positives_reached=all_reached,
            full_tp=f.tp,
            full_n_positives=f.tp + f.fn,
            full_fp=f.fp,
            full_n_negatives=f.fp + f.tn,
            sample_tp=s.tp,
            sample_n_positives=s.tp + s.fn,
            sample_fp=s.fp,
            sample_n_negatives=s.fp + s.tn,
            full_precision=f.precision,
            sample_precision=s.precision,
            z=z,
        )
        for (configuration, max_fpr, slice_), f in full_cells.items()
        for s in [sample_cells[configuration, max_fpr, slice_]]
    )
    groups = sample.sampling.groups
    inputs = Inputs(
        full_sha256=sweep_digest(full),
        sample_sha256=sweep_digest(sample),
        capped_sha256=None,
        comparison_sha256=None,
        realized=MappingProxyType({g: c.realized for g, c in groups.items()}),
        realized_ids_sha256=MappingProxyType({g: c.realized_ids_sha256 for g, c in groups.items()}),
    )
    return SampleCheck(
        inputs=inputs, differences=differences, points=points, below_floor=sample.below_floor
    )


# --- Steps 2 and 3: what each change costs ------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class StepChange:
    """From one step to the next, for one configuration, ``max_fpr`` and slice, at
    ``EARLY_ANCHOR``: the counts and the threshold before and after. Counts only."""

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
    """The whole check: step 1, the change from step 1 to 2 (the cap and the exclusion together)
    and from step 2 to 3 (the threshold), and the exclusion's size per group: ``(unreadable,
    failed)``, from the capped file's sampling."""

    sample: SampleCheck
    cap_change: tuple[StepChange, ...]
    threshold_change: tuple[StepChange, ...]
    excluded: Mapping[Group, tuple[int, int]]


def subset_check(
    full: SweepFile, sample: SweepFile, capped: SweepFile, comparison: SweepFile
) -> SubsetCheck:
    """``sample_check(full, sample)`` with steps 2 and 3's changes. Raises ``ValueError`` if a
    file is not the evaluation its position names; if ``capped`` and ``comparison`` have different
    samplings; or if the three subset files differ in any group's ``realized`` or
    ``realized_ids_sha256``. That the two capped files left out the same ids is not checkable
    here (files keep no ids, decision-122): it holds because both are built from one ``Sampling``
    (``sentinel_subset.subset_sweep``)."""
    _check_evaluation(full, FULL_SPLIT, "full-split")
    _check_evaluation(sample, CHECK_SAMPLE, "sample")
    _check_evaluation(capped, CHECK_CAP, "capped")
    _check_evaluation(comparison, COMPARISON, "comparison")
    if capped.sampling != comparison.sampling:
        raise ValueError("the capped and comparison files have different samplings")
    for group, counts in sample.sampling.groups.items():
        capped_counts = capped.sampling.groups[group]
        if (counts.realized, counts.realized_ids_sha256) != (
            capped_counts.realized,
            capped_counts.realized_ids_sha256,
        ):
            raise ValueError(f"{group}: the sample and capped files realized different samples")
    sample_cells, capped_cells = _cells(sample, "sample"), _cells(capped, "capped")
    comparison_cells = _cells(comparison, "comparison")
    _same_cells(sample_cells, capped_cells, "the sample and capped files")
    _same_cells(capped_cells, comparison_cells, "the capped and comparison files")
    step_1 = sample_check(full, sample)
    inputs = step_1.inputs
    return SubsetCheck(
        sample=SampleCheck(
            inputs=Inputs(
                full_sha256=inputs.full_sha256,
                sample_sha256=inputs.sample_sha256,
                capped_sha256=sweep_digest(capped),
                comparison_sha256=sweep_digest(comparison),
                realized=inputs.realized,
                realized_ids_sha256=inputs.realized_ids_sha256,
            ),
            differences=step_1.differences,
            points=step_1.points,
            below_floor=step_1.below_floor,
        ),
        cap_change=_changes(sample_cells, capped_cells),
        threshold_change=_changes(capped_cells, comparison_cells),
        excluded=MappingProxyType(
            {g: (c.unreadable, c.failed) for g, c in capped.sampling.groups.items()}
        ),
    )


def _changes(before: dict[Cell, SweepRow], after: dict[Cell, SweepRow]) -> tuple[StepChange, ...]:
    return tuple(
        StepChange(
            configuration=configuration,
            max_fpr=max_fpr,
            slice=slice_,
            threshold_before=b.threshold,
            threshold_after=a.threshold,
            tp_before=b.tp,
            tp_after=a.tp,
            n_positives_before=b.tp + b.fn,
            n_positives_after=a.tp + a.fn,
            fp_before=b.fp,
            fp_after=a.fp,
            n_negatives_before=b.fp + b.tn,
            n_negatives_after=a.fp + a.tn,
        )
        for (configuration, max_fpr, slice_), b in before.items()
        for a in [after[configuration, max_fpr, slice_]]
    )


class Steps(NamedTuple):
    """One cell's row at each step of the check, at ``EARLY_ANCHOR``: the whole test split, step
    1's sample, step 2's cut, and step 3's threshold, which is the comparison's row. Each holds
    its counts, threshold and precision (a population estimate on the three subset rows,
    decision-115). A ``NamedTuple``, unlike the module's records, so a table can walk the steps
    in order by name (``_asdict``)."""

    full: SweepRow
    sample: SweepRow
    capped: SweepRow
    comparison: SweepRow


def step_rows(
    check: SubsetCheck,
    full: SweepFile,
    sample: SweepFile,
    capped: SweepFile,
    comparison: SweepFile,
    *,
    configuration: Configuration,
    max_fpr: float,
    slice_: Slice,
) -> Steps:
    """The cell's ``Steps`` from the check's four sweeps, each the very row ``check`` compared:
    step 1's counts against the whole split (``PointCheck``), and each change's before and after
    (``StepChange``). Raises ``ValueError`` if a file is not the evaluation its position names or
    a row differs from what the check recorded, and ``LookupError`` if the check or a sweep has
    no such cell. Ties the rows to the check by their counts, so it needs no digests."""
    files = (
        (full, FULL_SPLIT, "full-split"),
        (sample, CHECK_SAMPLE, "sample"),
        (capped, CHECK_CAP, "capped"),
        (comparison, COMPARISON, "comparison"),
    )
    for sweep, expected, name in files:
        _check_evaluation(sweep, expected, name)
    rows = Steps(
        *(
            sweep.row(configuration, max_fpr=max_fpr, p_anchor=EARLY_ANCHOR, slice_=slice_)
            for sweep, _, _ in files
        )
    )
    cell = (configuration, max_fpr, slice_)
    point = _one(check.sample.points, cell, "step 1 cell")
    cap = _one(check.cap_change, cell, "step 2 change")
    threshold = _one(check.threshold_change, cell, "step 3 change")
    recorded = {
        "full-split": (
            point.full_tp,
            point.full_n_positives,
            point.full_fp,
            point.full_n_negatives,
        ),
        "sample": (
            point.sample_tp,
            point.sample_n_positives,
            point.sample_fp,
            point.sample_n_negatives,
        ),
    }
    for name, row in (("full-split", rows.full), ("sample", rows.sample)):
        if _counts(row)[1:] != recorded[name]:
            raise ValueError(f"the {name} row is not the one step 1 compared")
    for name, row, change, side in (
        ("sample", rows.sample, cap, "before"),
        ("capped", rows.capped, cap, "after"),
        ("capped", rows.capped, threshold, "before"),
        ("comparison", rows.comparison, threshold, "after"),
    ):
        if _counts(row) != _change_counts(change, side):
            raise ValueError(f"the {name} row is not the one the check's next step compared")
    return rows


def _one(entries, cell, what):
    """The entry of ``entries`` at ``cell``: a configuration, ``max_fpr`` and slice."""
    found = [e for e in entries if (e.configuration, e.max_fpr, e.slice) == cell]
    if len(found) != 1:
        raise LookupError(f"the check holds {len(found)} {what}s at {cell}")
    return found[0]


def _counts(row: SweepRow) -> tuple[float, int, int, int, int]:
    return (row.threshold, row.tp, row.tp + row.fn, row.fp, row.fp + row.tn)


def _change_counts(change: StepChange, side: str) -> tuple[float, int, int, int, int]:
    return tuple(  # type: ignore[return-value]
        getattr(change, f"{field}_{side}")
        for field in ("threshold", "tp", "n_positives", "fp", "n_negatives")
    )


# --- The committed document ---------------------------------------------------------------------

POINT_PROPERTIES = ("tp_equal", "recall_in_interval", "fpr_in_interval", "passed")


def check_document(check: SampleCheck | SubsetCheck) -> dict[str, object]:
    """The check as the JSON document committed beside the sweeps: ``CHECK_KIND``,
    ``CHECK_SCHEMA``, ``INTERVAL``, ``ALPHA``, the family and its width ``z`` (stated once, not per
    cell), the reported points it gated on, its inputs, every field above but ``z`` and every
    property's value. No id.

    Step 1's fields are at the top level, with its verdict as ``passed``; a whole check adds
    ``cap_change``, ``threshold_change`` and ``excluded``. A threshold that is infinite is written
    as ``"inf"`` or ``"-inf"``, as in a sweep file."""
    sample = check.sample if isinstance(check, SubsetCheck) else check
    reported = list(
        dict.fromkeys((p.configuration, p.max_fpr) for p in sample.points if p.reported)
    )
    inputs = sample.inputs
    document: dict[str, object] = {
        "kind": CHECK_KIND,
        "schema": CHECK_SCHEMA,
        "interval": INTERVAL,
        "alpha": ALPHA,
        "family": sample.family,
        "z": sample.z,
        "reported": [{"configuration": asdict(c), "max_fpr": m} for c, m in reported],
        "inputs": {
            "full_sha256": inputs.full_sha256,
            "sample_sha256": inputs.sample_sha256,
            "capped_sha256": inputs.capped_sha256,
            "comparison_sha256": inputs.comparison_sha256,
            "realized": {g.value: n for g, n in inputs.realized.items()},
            "realized_ids_sha256": {g.value: h for g, h in inputs.realized_ids_sha256.items()},
        },
        "below_floor": sample.below_floor,
        "differences": [_labelled_json(d) for d in sample.differences],
        "points": [
            _labelled_json(p, omit="z") | {name: getattr(p, name) for name in POINT_PROPERTIES}
            for p in sample.points
        ],
        "passed": sample.passed,
    }
    if isinstance(check, SubsetCheck):
        document |= {
            "cap_change": [_change_json(c) for c in check.cap_change],
            "threshold_change": [_change_json(c) for c in check.threshold_change],
            "excluded": {g.value: list(pair) for g, pair in check.excluded.items()},
        }
    return document


SUBSET_CHECK_FILE = "sentinel_pan2012_subset_check.json"
"""The whole check's file name under ``results/`` (TASK-39): the run script writes it, the
results page and ``pairing`` read it by this name."""


def read_check(path: Path) -> SampleCheck | SubsetCheck:
    """``check_from_document`` on the JSON file at ``path``."""
    return check_from_document(json.loads(path.read_text("utf-8")))


def check_from_document(document: Mapping[str, object]) -> SampleCheck | SubsetCheck:
    """Read ``check_document``'s output back. Raises ``ValueError`` on another kind or schema, a
    missing or mistyped field, or if a stored property value, the stored family or width, or the
    stored reported points differ from those recomputed from the fields."""
    try:
        return _from_document(document)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"a malformed check document: {type(error).__name__}") from error


def _from_document(document: Mapping[str, object]) -> SampleCheck | SubsetCheck:
    for key, expected in (
        ("kind", CHECK_KIND),
        ("schema", CHECK_SCHEMA),
        ("interval", INTERVAL),
        ("alpha", ALPHA),
    ):
        if document.get(key) != expected:
            raise ValueError(f"a check document's {key} is {document.get(key)!r}, not {expected!r}")
    stored = document["inputs"]
    family = document["family"]
    if type(family) is not int:  # bool is an int, and 2.0 equals 2
        raise ValueError(f"a check document's family is {family!r}, not a whole number")
    gating = (p["all_positives_reached"] for p in document["points"] if p["reported"])
    if family != sum(_interval_tests(all_positives_reached=reached) for reached in gating):
        raise ValueError("the stored family contradicts the reported points")
    if family == 0:
        raise ValueError(NOTHING_GATES)
    z = bonferroni_z(family)
    if not isinstance(document["z"], float) or not math.isclose(document["z"], z, rel_tol=1e-12):
        raise ValueError(f"a check document's z is {document['z']!r}, not {z!r} for its family")
    points = []
    for entry in document["points"]:
        fields_only = {k: v for k, v in entry.items() if k not in POINT_PROPERTIES}
        point = PointCheck(**_typed(fields_only), z=z)
        for name in POINT_PROPERTIES:
            if entry[name] != getattr(point, name):
                raise ValueError(f"a point's stored {name} contradicts its counts")
        points.append(point)
    sample = SampleCheck(
        inputs=Inputs(
            full_sha256=stored["full_sha256"],
            sample_sha256=stored["sample_sha256"],
            capped_sha256=stored["capped_sha256"],
            comparison_sha256=stored["comparison_sha256"],
            realized=MappingProxyType({Group(g): n for g, n in stored["realized"].items()}),
            realized_ids_sha256=MappingProxyType(
                {Group(g): h for g, h in stored["realized_ids_sha256"].items()}
            ),
        ),
        differences=tuple(SettingDifference(**_typed(d)) for d in document["differences"]),
        points=tuple(points),
        below_floor=document["below_floor"],
    )
    if document["reported"] != check_document(sample)["reported"]:
        raise ValueError("the stored reported points contradict the points' flags")
    if document["passed"] != sample.passed:
        raise ValueError("the stored passed contradicts the points and differences")
    if "cap_change" not in document:
        return sample
    return SubsetCheck(
        sample=sample,
        cap_change=tuple(StepChange(**_typed(c)) for c in document["cap_change"]),
        threshold_change=tuple(StepChange(**_typed(c)) for c in document["threshold_change"]),
        excluded=MappingProxyType(
            {Group(g): tuple(pair) for g, pair in document["excluded"].items()}
        ),
    )


def _labelled_json(
    entry: PointCheck | SettingDifference | StepChange, *, omit: str = ""
) -> dict[str, object]:
    """A dataclass's fields as JSON but ``omit``, its configuration as a dict and its slice as its
    value."""
    values = {f.name: getattr(entry, f.name) for f in fields(entry) if f.name != omit}
    values["configuration"] = asdict(entry.configuration)
    if "slice" in values:
        values["slice"] = values["slice"].value
    return values


def _change_json(change: StepChange) -> dict[str, object]:
    return _labelled_json(change) | {
        key: json_number(getattr(change, key)) for key in ("threshold_before", "threshold_after")
    }


def _typed(entry: Mapping[str, object]) -> dict[str, object]:
    """``_labelled_json``'s output with its configuration, slice and thresholds typed again."""
    typed = dict(entry) | {"configuration": Configuration(**entry["configuration"])}
    if "slice" in typed:
        typed["slice"] = Slice(typed["slice"])
    for key in ("threshold_before", "threshold_after"):
        if key in typed:
            typed[key] = float(typed[key])
    return typed


def write_check(check: SampleCheck | SubsetCheck, path: Path) -> None:
    """Write ``check_document(check)`` as indented JSON, as ``write_sweep`` writes a sweep: a path
    under a private directory is refused (the check is committed), and nothing is left behind if
    encoding fails."""
    text = json.dumps(check_document(check), indent=2, allow_nan=False) + "\n"
    write_committed(text, path, what="check")
