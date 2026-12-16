"""TASK-28's committed result: where each detector's reported true positives were first flagged.

``placement_rows`` turns one rebuilt sweep input and the committed sweep it came from into one
``PlacementRow`` per reported operating point and slice. It reads each threshold from the
committed row, applies the sweep's prefix cap and slice rule, and refuses unless the recomputed
confusion counts (``tp``, ``fp``, ``fn``, ``tn``) equal the committed row's. That check is the
guard ``flag_placement`` cannot give: inputs that are wrong but consistent (another threshold,
record set or cap) would still pass the metric's own checks, but not reproduce the committed
counts. ``placement_inputs`` turns the loader's conversations into the metric's plain inputs.

The file holds counts and values only, no ids or text, and is read by the report and the results
page through ``read_placement``. ``scripts/first_flag_placement.py`` reads the caches and the
dataset and builds the inputs.
"""

import json
from collections.abc import Hashable, Mapping
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import NamedTuple

from grooming_eval.data import Conversation
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    SHA256_HEX,
    SLICES,
    Configuration,
    Evaluation,
    Slice,
    SweepFile,
    SweepInput,
    capped,
)
from grooming_eval.harness import ScoredConversation, first_flag
from grooming_eval.metrics import FlagPlacement, flag_placement
from grooming_eval.private_io import REPO_ROOT, write_committed
from grooming_eval.report import MIN_N, Rate
from grooming_eval.subset_check import sweep_digest
from grooming_eval.uncertainty import author_group_of

PLACEMENT_SCHEMA = 1
PLACEMENT_FILE = REPO_ROOT / "results" / "first_flag_placement.json"


def earliest_flag(configuration: Configuration) -> int:
    """The first message ``configuration`` can flag at (decision-174): 10 for Sentinel, whose
    skewness returns 0 below ``DEFAULT_MIN_SIZE_OF_SCORES`` scores, 1 for d1, which scores every
    prefix. Raises ``ValueError`` for any other detector or Sentinel aggregator, whose floor is
    not known here."""
    match configuration.detector, configuration.aggregator:
        case "sentinel", "skewness":
            return DEFAULT_MIN_SIZE_OF_SCORES
        case "d1", _:
            return 1
    raise ValueError(f"no known earliest flag for {configuration}")


class PlacementInputs(NamedTuple):
    """What ``placement_rows`` looks up by id, beside the scores: each test conversation's first
    labelled suspicious message (``None`` if none is labelled) and message count, and author
    groups (decision-177). Per-conversation: kept in memory only."""

    first_suspicious: Mapping[str, int | None]
    lengths: Mapping[str, int]
    groups: Mapping[str, Hashable]


def placement_inputs(
    entry: SweepInput, conversations: Mapping[str, Conversation]
) -> PlacementInputs:
    """``PlacementInputs`` for ``entry``'s records from the loader's ``conversations`` by id.
    Author groups are built over its validation and test conversations together (decision-177,
    as decision-153 item 2): a shared author ties a threshold to test flags. Raises ``KeyError``
    for a record with no conversation."""
    test = [conversations[r.id] for r in entry.test]
    kept = [*(conversations[r.id] for r in entry.validation), *test]
    return PlacementInputs(
        first_suspicious={c.id: min(c.suspicious or (), default=None) for c in test},
        lengths={c.id: len(c.messages) for c in test},
        groups=author_group_of(kept),
    )


def check_recorded(inputs: PlacementInputs, recorded: Mapping[str, int | None]) -> None:
    """Refuse unless a run's ``recorded`` first suspicious message equals the loader's for every
    test conversation in ``inputs`` (decision-178): the loader is the source, and a run that saw
    other labels would pair its flags with the wrong lines. Raises ``ValueError`` naming how many
    differ and up to three ids, or ``KeyError`` for an id the run did not record."""
    differ = [cid for cid, first in inputs.first_suspicious.items() if recorded[cid] != first]
    if differ:
        raise ValueError(
            f"{len(differ)} conversations' recorded first suspicious message differs from the "
            f"loader's, for example {differ[:3]}"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PlacementRow:
    """Where one configuration's true positives were first flagged at one reported point.

    ``n_positives`` is the test positives on the row's slice and ``n_positives_marked`` those with
    a labelled suspicious message: the labels' coverage, which bounds what the share can speak
    for. ``sweep_sha256`` is the SHA-256 of the committed sweep whose row this reproduces
    (``subset_check.sweep_digest``); the d1 rule is pinned through it, since that sweep records
    the rule's fingerprint. The cap and the earliest flag are carried in ``placement``, since
    ``FlagPlacement`` stands alone; construction checks them against the evaluation and
    ``earliest_flag(configuration)``. The placement's medians are withheld (both ``None``) when
    fewer than ``report.MIN_N`` conversations are measured, since on one or two they are those
    conversations' own positions (decision-178).
    """

    configuration: Configuration
    evaluation: Evaluation
    max_fpr: float
    slice: Slice
    n_positives: int
    n_positives_marked: int
    sweep_sha256: str
    placement: FlagPlacement

    def __post_init__(self) -> None:
        object.__setattr__(self, "slice", Slice(self.slice))
        p = self.placement
        if p.prefix_cap != self.evaluation.prefix_cap:
            raise ValueError(
                f"placement capped at {p.prefix_cap}, but the evaluation at "
                f"{self.evaluation.prefix_cap}"
            )
        if p.earliest_flag != (floor := earliest_flag(self.configuration)):
            raise ValueError(
                f"{self.configuration} can first flag at {floor}, not {p.earliest_flag}"
            )
        shown = p.median_first_flag_measured is not None
        if shown != (p.n_measured >= MIN_N):
            raise ValueError(
                f"medians {'shown' if shown else 'withheld'} on {p.n_measured} measured; they are "
                f"shown from {MIN_N}"
            )
        if not SHA256_HEX.fullmatch(self.sweep_sha256):
            raise ValueError(f"sweep_sha256 is not a SHA-256: {self.sweep_sha256!r}")
        # Marked catches are the measured and the beyond reach; each is a marked positive.
        if not (
            p.tp <= self.n_positives
            and p.tp - p.n_unmarked <= self.n_positives_marked <= self.n_positives
        ):
            raise ValueError(
                f"tp {p.tp} ({p.tp - p.n_unmarked} marked) does not fit {self.n_positives} "
                f"positives, {self.n_positives_marked} marked"
            )

    @property
    def share_rate(self) -> Rate:
        """The share as a ``Rate``, for its Wilson interval and ``MIN_N`` greying (decision-177)."""
        p = self.placement
        return Rate(p.n_at_or_after, p.n_measured)

    @property
    def unforced_rate(self) -> Rate:
        """The unforced share as a ``Rate``: every forced one is at or after, so it is taken off
        both counts (decision-177)."""
        p = self.placement
        return Rate(p.n_at_or_after - p.n_forced, p.n_measured - p.n_forced)


@dataclass(frozen=True, slots=True, kw_only=True)
class PlacementFile:
    """Every row of TASK-28's result. Each (configuration, evaluation, ``max_fpr``, slice) is held
    once; building or reading a file that breaks this, or has another schema, raises
    ``ValueError``."""

    schema: int
    rows: tuple[PlacementRow, ...]

    def __post_init__(self) -> None:
        if self.schema != PLACEMENT_SCHEMA:
            raise ValueError(f"placement schema {self.schema}, not {PLACEMENT_SCHEMA}")
        keys = [(r.configuration, r.evaluation, r.max_fpr, r.slice) for r in self.rows]
        if len(set(keys)) != len(keys):
            raise ValueError("a (configuration, evaluation, max_fpr, slice) is held twice")


def placement_rows(
    entry: SweepInput, sweep: SweepFile, inputs: PlacementInputs
) -> list[PlacementRow]:
    """One row per point ``sweep`` reports for ``entry.configuration`` and per slice of its grid,
    at the configuration's ``earliest_flag``.

    ``inputs`` are looked up by id for every test record. Each record is capped at the sweep's
    prefix cap and assigned to slices after capping, as ``sweep`` does.

    Raises ``ValueError`` if ``sweep`` reports no point for the configuration, if a record's
    scores do not match its length (so the scores belong to other conversations), if the committed
    rows of a point and slice disagree, or if the recomputed confusion counts are not the
    committed ones. Raises ``KeyError`` for an id missing from ``inputs``.
    """
    cap = sweep.evaluation.prefix_cap
    floor = earliest_flag(entry.configuration)
    points = [p for p in sweep.meta.reported if p.configuration == entry.configuration]
    if not points:
        raise ValueError(f"the sweep reports no point for {entry.configuration}")
    for record in entry.test:
        _check_length(record, inputs.lengths[record.id], cap)
    test = [capped(r, cap) for r in entry.test]
    checked = []
    for point in points:
        for slice_ in sweep.grid.slices:
            threshold, committed = _committed_point(
                sweep, point.configuration, point.max_fpr, slice_
            )
            records = [r for r in test if SLICES[slice_](r)]
            labels = [r.label for r in records]
            flags = [first_flag(r.scores, threshold) for r in records]
            firsts = [inputs.first_suspicious[r.id] for r in records]
            if (counts := _confusion(labels, flags)) != committed:
                raise ValueError(
                    f"{point.configuration} at {point.max_fpr:.0%} on the {slice_} slice: "
                    f"recomputed (tp, fp, fn, tn) {counts}, committed {committed}"
                )
            placement = _withheld(
                flag_placement(
                    labels,
                    flags,
                    firsts,
                    [len(r.scores) for r in records],
                    earliest_flag=floor,
                    prefix_cap=cap,
                    groups=[inputs.groups[r.id] for r in records],
                )
            )
            marked = sum(label and s is not None for label, s in zip(labels, firsts, strict=True))
            checked.append((point, slice_, sum(labels), marked, placement))
    digest = sweep_digest(sweep)  # once every point has reproduced its committed row
    return [
        PlacementRow(
            configuration=point.configuration,
            evaluation=sweep.evaluation,
            max_fpr=point.max_fpr,
            slice=slice_,
            n_positives=n_positives,
            n_positives_marked=marked,
            sweep_sha256=digest,
            placement=placement,
        )
        for point, slice_, n_positives, marked, placement in checked
    ]


def _withheld(placement: FlagPlacement) -> FlagPlacement:
    """``placement`` with its medians withheld below ``MIN_N`` measured (decision-178)."""
    if placement.n_measured >= MIN_N:
        return placement
    return replace(
        placement, median_first_flag_measured=None, median_first_suspicious_measured=None
    )


def _confusion(labels: list[bool], flags: list[int | None]) -> tuple[int, int, int, int]:
    """``(tp, fp, fn, tn)``: a conversation counts as flagged when it has a first flag."""
    pairs = [(label, flag is not None) for label, flag in zip(labels, flags, strict=True)]
    return (
        pairs.count((True, True)),
        pairs.count((False, True)),
        pairs.count((True, False)),
        pairs.count((False, False)),
    )


def _check_length(record: ScoredConversation, length: int, cap: int | None) -> None:
    """Refuse ``record`` unless it has a score per message, or per message up to ``cap`` (d1's
    records stop there): otherwise its scores belong to another conversation."""
    if len(record.scores) not in (length, length if cap is None else min(length, cap)):
        raise ValueError(
            f"conversation {record.id}: {len(record.scores)} scores for {length} messages"
        )


def _committed_point(
    sweep: SweepFile, configuration: Configuration, max_fpr: float, slice_: Slice
) -> tuple[float, tuple[int, int, int, int]]:
    """The threshold and ``(tp, fp, fn, tn)`` the committed rows give one point and slice: the
    same on every anchor, since none depends on it."""
    found = {
        (r.threshold, (r.tp, r.fp, r.fn, r.tn))
        for r in sweep.rows
        if (r.configuration, r.max_fpr, r.slice) == (configuration, max_fpr, slice_)
    }
    if len(found) != 1:
        raise ValueError(
            f"{configuration} at {max_fpr:.0%} on the {slice_} slice: committed rows give "
            f"{len(found)} (threshold, counts) pairs, not 1"
        )
    return found.pop()


def write_placement(result: PlacementFile, path: Path) -> None:
    """Write ``result`` as indented JSON with ``allow_nan=False``, refused under a private
    directory (``private_io.write_committed``). A crash leaves no partial file."""
    text = json.dumps(asdict(result), indent=2, allow_nan=False) + "\n"
    write_committed(text, path, what="placement result")


def read_placement(path: Path = PLACEMENT_FILE) -> PlacementFile:
    """Read a file ``write_placement`` wrote; every check runs again on the rows read back."""
    document = json.loads(path.read_text(encoding="utf-8"))
    return PlacementFile(
        schema=document["schema"],
        rows=tuple(_row(values) for values in document["rows"]),
    )


def _row(values: Mapping) -> PlacementRow:
    return PlacementRow(
        configuration=Configuration(**values["configuration"]),
        evaluation=Evaluation(**values["evaluation"]),
        max_fpr=values["max_fpr"],
        slice=values["slice"],
        n_positives=values["n_positives"],
        n_positives_marked=values["n_positives_marked"],
        sweep_sha256=values["sweep_sha256"],
        placement=FlagPlacement(**values["placement"]),
    )
