"""From scored conversations to the committed sweep: the glue between the harness and the metrics.

The metrics take plain values (decision-42); this module maps ``ScoredConversation`` records to
them, for every detector (Sentinel in TASK-11, d1 in TASK-13, the cascade in TASK-18):

* ``selection_negatives``: the negatives' score sequences a threshold is chosen on. It refuses any
  record that is not ``Split.VALIDATION`` (TASK-11 AC #3, decision-72).
* ``flag_positions``: labels and first-flag positions at a threshold (``harness.first_flag``).
* ``SLICES``: which conversations a row covers; the flagged slice is at least 6 non-empty messages
  and at least two authors (decision-56).
* ``sweep``: one configuration's rows and curves over a grid fixed before the run (decision-39);
  ``GRID`` is that grid, shared by every detector. A ``NearRule`` says which flags noise could
  flip, and every row names it; ``HIGHEST_SCORE`` is the default.
* ``sweep_all``: every configuration's ``SweepInput`` into one ``SweepFile``, the committed file
  TASK-13 and TASK-18 reuse, with ``write_sweep`` / ``read_sweep`` (``parse_sweep``).
* ``Evaluation``: which test conversations, prefixes and validation negatives a file's rows are
  computed on, one of four (decision-114); a subset run also needs its ``Sampling``, built by
  ``subset_sampling`` from the committed counts. Subset rows carry population estimates
  (decision-115), with ``sampling_fractions`` and the review helpers beside them.

Nothing here reads text, and nothing written from it carries ids or dataset order (decision-40).
"""

import json
import math
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import asdict, dataclass, field, fields, replace
from enum import StrEnum
from fractions import Fraction
from hashlib import sha256
from operator import attrgetter
from pathlib import Path
from types import MappingProxyType
from typing import NamedTuple

from grooming_eval.data import Split, only
from grooming_eval.data.base import MIN_MESSAGES
from grooming_eval.data.eval_subset import FLOOR, PREFIX_CAP, SUBSET_VERSION, Group, ids_sha256
from grooming_eval.data.leakage import LeakageCounts
from grooming_eval.data.validation import CarveOutCounts
from grooming_eval.harness import ScoredConversation, first_flag
from grooming_eval.metrics import (
    detection_curve,
    latency_f1,
    p_from_anchor,
    population_estimate,
    reviews_per_thousand,
    threshold_at_fpr,
)
from grooming_eval.private_io import write_committed

SWEEP_SCHEMA = 3  # 2: rows name their near rule (decision-97); 3: the evaluation set (decision-114)

TOKEN = re.compile(r"[A-Za-z0-9_.:/+-]{1,64}")
"""Every string in ``SweepMeta`` (keys, settings, names, the salt) must be one short token: no
spaces or commas, so neither chat text nor a joined list of ids fits. A single id-shaped token
cannot be told from a setting; that residue is accepted (decision-81)."""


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
"""Each slice's membership test. A new slice adds an entry here, not a branch in ``sweep``. CONDA's
slang bands are not slices: CONDA is never swept, only flagged at PAN-2012's thresholds
(``sentinel_conda``, decision-168)."""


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


NearTest = Callable[[ScoredConversation, float], bool]
"""Whether batch noise could flip a record's flag at a threshold. ``sweep`` asks it about every test
record once per threshold and counts the answers by class (``n_near_*``)."""


def near_highest_score(tolerance: float) -> NearTest:
    """Near when the record's highest score is within ``tolerance`` of the threshold, either side.

    ``first_flag`` flags a record exactly when its highest score reaches the threshold, so this is
    the flags noise could flip if it moves every score by at most ``tolerance``: exact for a score
    that moves smoothly with its inputs, as top-k means do; approximate for skewness. A score with a
    jump in it, such as Sentinel's clipped one, needs its own test (decision-97).
    """

    def near(record: ScoredConversation, threshold: float) -> bool:
        highest = max(record.scores, default=None)
        return highest is not None and abs(highest - threshold) <= tolerance

    return near


@dataclass(frozen=True, slots=True, kw_only=True)
class NearRule:
    """A named way to tell which flags noise could flip (decision-97).

    ``build`` makes the ``NearTest`` from the tolerance: ``sweep`` calls it with its own
    ``near_tolerance``, so the tolerance a row records is the one its near counts used. ``name``
    goes on every row, so rows of different detectors joined cell by cell say which rule each
    ``n_near_*`` used; it must be one short ``TOKEN``. A rule with a parameter carries it in the
    name (``clipped_cut_off:0.1``), so two rules that judge differently never share a name.
    """

    name: str
    build: Callable[[float], NearTest]

    def __post_init__(self) -> None:
        if not TOKEN.fullmatch(self.name):
            raise ValueError(f"a near rule's name must be one short token, got {self.name!r}")


HIGHEST_SCORE = NearRule(name="highest_score", build=near_highest_score)
"""The default: near when the highest score is within the tolerance of the threshold."""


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


EARLY_ANCHOR = 15
"""Decision-53: a catch is early when it comes within 15 non-empty messages, so the latency penalty
gives half credit at message 15. An anchor of every grid, and the message by which reports count a
catch as early."""

GRID = Grid(
    max_fprs=(0.01, 0.025, 0.05, 0.10),  # 0.05 preferred, 0.01 for comparison (decision-54)
    p_anchors=(EARLY_ANCHOR, 90),  # decision-53's anchor and Vogt's default (decision-41)
    max_messages=150,  # decision-49
    slices=(Slice.FULL, Slice.FLAGGED),  # decision-56
)
"""The full test split's grid, fixed before TASK-11's run (decision-76). Full-split rows of every
detector use it, so the notebook can join them cell by cell."""

# A cap below the flagged slice's length would empty the slice of every long conversation.
assert PREFIX_CAP >= MIN_MESSAGES
SUBSET_GRID = replace(GRID, max_messages=PREFIX_CAP)
"""The evaluation subset's grid (decision-114): ``GRID``'s rates, anchors and slices, with curves up
to the 50-message cap (decision-77). The anchor at 90 lies past the cap; it is kept so subset and
full rows line up cell by cell."""


# --- The evaluation-set dimension (decisions 78, 79 and 114) --------------------------------------


class EvaluationSet(StrEnum):
    """Which test conversations a row is computed on (decision-78)."""

    FULL_SPLIT = "full-split"  # the whole test split (not "full", which is a slice)
    SUBSET = "subset"  # the realized evaluation subset (decision-77), less unreadable and failed


class ThresholdSource(StrEnum):
    """Which validation negatives a row's threshold was chosen on."""

    VALIDATION = "validation"  # all of the carve-out's, uncapped (decisions 72 and 75)
    SUBSET_VALIDATION = "subset-validation"  # the realized ones, capped at 50 (decision-78)


@dataclass(frozen=True, slots=True, kw_only=True)
class Evaluation:
    """What a sweep file's rows were computed on: one combination per file (decision-114).

    ``prefix_cap`` is the last prefix scored, on test, and on validation when the threshold source
    is ``SUBSET_VALIDATION``; ``None`` scores every prefix. Only the four named combinations below
    mean something; building any other raises ``ValueError``.
    """

    evaluation_set: EvaluationSet
    threshold_source: ThresholdSource
    prefix_cap: int | None

    def __post_init__(self) -> None:
        # Coerced, so ``is`` comparisons downstream hold for a value given as its string.
        object.__setattr__(self, "evaluation_set", EvaluationSet(self.evaluation_set))
        object.__setattr__(self, "threshold_source", ThresholdSource(self.threshold_source))
        if not (self.prefix_cap is None or type(self.prefix_cap) is int):
            raise ValueError(f"prefix_cap must be an int or None, got {self.prefix_cap!r}")
        combination = (self.evaluation_set, self.threshold_source, self.prefix_cap)
        if combination not in _NAMED_COMBINATIONS:
            raise ValueError(f"not one of the four named evaluations: {combination}")


_NAMED_COMBINATIONS = frozenset(
    {
        (EvaluationSet.FULL_SPLIT, ThresholdSource.VALIDATION, None),
        (EvaluationSet.SUBSET, ThresholdSource.SUBSET_VALIDATION, PREFIX_CAP),
        (EvaluationSet.SUBSET, ThresholdSource.VALIDATION, None),
        (EvaluationSet.SUBSET, ThresholdSource.VALIDATION, PREFIX_CAP),
    }
)


FULL_SPLIT = Evaluation(
    evaluation_set=EvaluationSet.FULL_SPLIT,
    threshold_source=ThresholdSource.VALIDATION,
    prefix_cap=None,
)
"""Sentinel's headline rows (decisions 72 and 75)."""

COMPARISON = Evaluation(
    evaluation_set=EvaluationSet.SUBSET,
    threshold_source=ThresholdSource.SUBSET_VALIDATION,
    prefix_cap=PREFIX_CAP,
)
"""The Sentinel versus d1 rows (decision-78), and step 3 of TASK-39's check."""

CHECK_SAMPLE = Evaluation(
    evaluation_set=EvaluationSet.SUBSET,
    threshold_source=ThresholdSource.VALIDATION,
    prefix_cap=None,
)
"""Step 1 of TASK-39's check: the subset sample alone, at the full split's thresholds."""

CHECK_CAP = Evaluation(
    evaluation_set=EvaluationSet.SUBSET,
    threshold_source=ThresholdSource.VALIDATION,
    prefix_cap=PREFIX_CAP,
)
"""Step 2 of TASK-39's check: the sample capped at 50, still at the full split's thresholds."""

EVALUATION_NAMES: Mapping[Evaluation, str] = MappingProxyType(
    {
        FULL_SPLIT: "the whole test split",
        COMPARISON: "the comparison",
        CHECK_SAMPLE: "step 1 of the subset check",
        CHECK_CAP: "step 2 of the subset check",
    }
)
"""How a reader-facing message names each evaluation a real run uses (``describe``)."""


def describe(evaluation: Evaluation) -> str:
    """``evaluation`` for a reader of the results page: its name, or its settings in words."""
    if name := EVALUATION_NAMES.get(evaluation):
        return name
    where = {EvaluationSet.FULL_SPLIT: "the whole test split", EvaluationSet.SUBSET: "the sample"}
    source = {
        ThresholdSource.VALIDATION: "all held-out harmless chats",
        ThresholdSource.SUBSET_VALIDATION: "the sample's held-out harmless chats",
    }
    cap = f"cut at message {evaluation.prefix_cap}" if evaluation.prefix_cap else "uncut"
    return (
        f"{where[evaluation.evaluation_set]}, {cap}, thresholds from "
        f"{source[evaluation.threshold_source]}"
    )


GRIDS: Mapping[Evaluation, Grid] = MappingProxyType(
    {FULL_SPLIT: GRID, COMPARISON: SUBSET_GRID, CHECK_SAMPLE: GRID, CHECK_CAP: SUBSET_GRID}
)
"""The grid each real run sweeps an evaluation over: curves run to the cap, or to ``GRID``'s 150
without one. ``sweep`` and ``SweepFile`` check only what must hold for any grid, so synthetic
tests can use small ones: with a cap, ``grid.max_messages`` equals it."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Population:
    """How many test conversations of each label a slice holds in the whole test split: what a
    subset row's prevalence correction weights to (decision-115). Negatives first, as every pair
    in the sweep. Raises ``ValueError`` on a count below 0."""

    negatives: int
    positives: int

    def __post_init__(self) -> None:
        if self.negatives < 0 or self.positives < 0:
            raise ValueError(f"a population cannot be below 0: {self}")


SHA256_HEX = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupCounts:
    """One group of decision-77 in a subset run, as counts only.

    ``realized`` is how far the run got in the group's order (``realized()``); ``unreadable``
    and ``failed`` are those of them the d1 run could not score (TASK-13), left out of every row,
    so ``scored`` is what the rows count. ``realized_ids_sha256`` is ``ids_sha256`` over the
    realized ids, left-out ones included: anyone holding the data can rebuild them from the public
    order and ``realized``, so the hash reveals nothing more, whereas one over the scored ids
    would reveal which few were left out (decision-122). Raises ``ValueError`` unless
    ``0 <= unreadable``, ``0 <= failed``, ``unreadable + failed <= realized <= population``, and
    the hash is 64 lowercase hex digits.
    """

    population: int
    realized: int
    unreadable: int
    failed: int
    realized_ids_sha256: str

    def __post_init__(self) -> None:
        if not (
            0 <= self.unreadable
            and 0 <= self.failed
            and self.unreadable + self.failed <= self.realized <= self.population
        ):
            raise ValueError(f"group counts that cannot happen: {self}")
        if not SHA256_HEX.fullmatch(self.realized_ids_sha256):
            raise ValueError("realized_ids_sha256 must be 64 lowercase hex digits")

    @property
    def scored(self) -> int:
        return self.realized - self.unreadable - self.failed


@dataclass(frozen=True, slots=True, kw_only=True)
class Sampling:
    """How a subset run sampled PAN-2012: what a subset file needs beyond its rows (decision-114).

    Build it with ``subset_sampling``, so every detector's run describes its sample the same way.
    ``populations`` gives each slice's test population; ``groups`` every group's counts. Raises
    ``ValueError`` unless ``populations`` covers every ``Slice`` and ``groups`` every ``Group``;
    unless ``populations[FULL]`` equals the test groups' ``population`` (the one count is held
    twice, so it must agree); and unless no slice's population exceeds the full slice's, for
    either label. It holds copies of what it is given, read-only (``MappingProxyType``), so
    changing the caller's dicts afterwards changes nothing. Not hashable: it holds mappings.

    ``left_out`` holds each group's unreadable and failed ids, in memory only (decision-122):
    ``sweep`` needs them to check its records against ``realized_ids_sha256``. They are never
    written and take no part in comparing samplings, so a sampling read back from a file has none
    (``None``) and cannot be swept. When given, each group's must number its ``unreadable +
    failed``.
    """

    populations: Mapping[Slice, Population]
    groups: Mapping[Group, GroupCounts]
    left_out: Mapping[Group, frozenset[str]] | None = field(default=None, compare=False, repr=False)

    def __post_init__(self) -> None:
        # Copies with enum keys, so the checks below stay true whatever the caller does with its
        # dicts, and a key given as its string is the member.
        populations = {Slice(s): p for s, p in self.populations.items()}
        groups = {Group(g): c for g, c in self.groups.items()}
        object.__setattr__(self, "populations", MappingProxyType(populations))
        object.__setattr__(self, "groups", MappingProxyType(groups))
        if self.populations.keys() != set(Slice) or self.groups.keys() != set(Group):
            raise ValueError("a sampling needs every slice's population and every group's counts")
        full = self.populations[Slice.FULL]
        held_by_groups = Population(
            negatives=self.groups[Group.TEST_NEGATIVES].population,
            positives=self.groups[Group.TEST_POSITIVES].population,
        )
        if full != held_by_groups:
            raise ValueError(f"the full slice's population {full} is not the groups' one")
        for slice_, population in self.populations.items():
            if population.negatives > full.negatives or population.positives > full.positives:
                raise ValueError(f"the {slice_} slice's population exceeds the full slice's")
        if self.left_out is not None:
            if any(isinstance(ids, str) for ids in self.left_out.values()):
                raise ValueError("left_out holds sets of ids, not a string per group")
            left_out = {Group(g): frozenset(ids) for g, ids in self.left_out.items()}
            object.__setattr__(self, "left_out", MappingProxyType(left_out))
            if left_out.keys() != set(Group):
                raise ValueError("left_out needs every group's ids, empty where none")
            for group, ids in left_out.items():
                counts = self.groups[group]
                if len(ids) != counts.unreadable + counts.failed:
                    raise ValueError(
                        f"{group}: {len(ids)} left-out ids for the counts' "
                        f"{counts.unreadable + counts.failed}"
                    )

    @property
    def below_floor(self) -> bool:
        """Whether either negative group's run stopped short of ``FLOOR``: decision-106 item 2
        then labels every row below the floor. Judged on ``realized``, as decision-77 counts it."""
        return any(
            self.groups[g].realized < FLOOR
            for g in (Group.TEST_NEGATIVES, Group.VALIDATION_NEGATIVES)
        )


def subset_sampling(
    counts: Mapping[str, object],
    realized: Sequence[tuple[Group, str]],
    *,
    unreadable: Set[str],
    failed: Set[str],
) -> Sampling:
    """The ``Sampling`` of a subset run: the one builder TASK-13's d1 sweep and TASK-39's Sentinel
    sweeps share (decision-114).

    ``counts`` is the parsed ``results/pan2012_eval_subset_counts.json`` (TASK-35), which gives
    each group's population and each slice's test population. ``realized`` is ``realized()``'s
    output for the run; ``unreadable`` and ``failed`` are the ids the d1 run recorded so (TASK-13),
    each of which must be in ``realized``. Each group's realized ids are hashed with
    ``ids_sha256``, and its left-out ids kept in ``Sampling.left_out`` (decision-122). Passing
    empty sets keeps every realized conversation in, as a check that should not leave them out
    would. Raises ``ValueError``, naming the id or the group, if the counts' subset version or
    prefix cap differ from ``SUBSET_VERSION`` and ``PREFIX_CAP`` (a stale counts file), if an
    excluded id is not realized, or if an id is both unreadable and failed (it would be subtracted
    twice). A counts file missing one of the keys read here raises ``ValueError`` too.
    """
    try:
        return _subset_sampling(counts, realized, unreadable=unreadable, failed=failed)
    except (KeyError, TypeError) as error:
        raise ValueError(f"the counts file lacks what a sampling needs: {error!r}") from error


def _subset_sampling(
    counts: Mapping[str, object],
    realized: Sequence[tuple[Group, str]],
    *,
    unreadable: Set[str],
    failed: Set[str],
) -> Sampling:
    if (counts["subset_version"], counts["prefix_cap"]) != (SUBSET_VERSION, PREFIX_CAP):
        raise ValueError(
            f"counts for subset {counts['subset_version']!r} capped at {counts['prefix_cap']}, "
            f"not {SUBSET_VERSION!r} at {PREFIX_CAP}: a stale counts file"
        )
    if both := sorted(set(unreadable) & set(failed)):
        # Counts, not ids: d1's left-out ids are private (decision-122), and errors reach logs.
        raise ValueError(f"{len(both)} ids are both unreadable and failed")
    ids: dict[Group, list[str]] = {g: [] for g in Group}
    for group, cid in realized:  # a group read back from JSON is its string
        ids[Group(group)].append(cid)
    reached = {cid for group_ids in ids.values() for cid in group_ids}
    if unknown := sorted((set(unreadable) | set(failed)) - reached):
        raise ValueError(f"{len(unknown)} left-out ids are not among the run's realized ids")

    def population(group: Group, slice_: Slice) -> int:
        return counts["groups"][group.value]["population"][slice_.value]["conversations"]

    groups = {
        g: GroupCounts(
            population=population(g, Slice.FULL),
            realized=len(ids[g]),
            unreadable=sum(cid in unreadable for cid in ids[g]),
            failed=sum(cid in failed for cid in ids[g]),
            realized_ids_sha256=ids_sha256(ids[g]),
        )
        for g in Group
    }
    left_out = {g: frozenset(c for c in ids[g] if c in unreadable or c in failed) for g in Group}
    populations = {
        s: Population(
            negatives=population(Group.TEST_NEGATIVES, s),
            positives=population(Group.TEST_POSITIVES, s),
        )
        for s in Slice
    }
    return Sampling(populations=populations, groups=groups, left_out=left_out)


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepRow:
    """One grid cell for one configuration: every rate with its numerator and denominator.

    ``evaluation`` says which test conversations, prefixes and validation negatives the row was
    computed on (decision-114). The threshold is chosen on that threshold source's validation
    negatives, once per ``max_fpr`` and the same on every slice (decision-75): ``selection_*`` are
    those counts. ``validation_*`` are the counts on the row's slice of validation, whose rate can
    exceed ``max_fpr``. ``tp``..``tn``, ``recall`` and ``speed`` are ``latency_f1`` on the row's
    slice of test, as scored.

    ``population`` is the slice's whole-test-split count of each label. ``precision``, ``f1`` and
    ``f_latency`` estimate that population (decision-115): on a subset row they are
    prevalence-corrected, so ``precision`` is not ``tp / (tp + fp)``;
    on a full row the population is the counts and they are ``latency_f1``'s, unchanged
    (``metrics.population_estimate``). The uncorrected value is ``uncorrected_precision(row)``.
    """

    configuration: Configuration
    evaluation: Evaluation
    max_fpr: float
    p_anchor: int
    p: float
    slice: Slice
    threshold: float
    near_tolerance: float  # in this configuration's score units; see n_near_*
    near_rule: str  # the NearRule that judged n_near_* (decision-97)
    selection_n_flagged: int
    selection_n_negatives: int
    validation_n_flagged: int
    validation_n_negatives: int
    tp: int
    fp: int
    fn: int
    tn: int
    population: Population
    precision: float  # population estimate (decision-115)
    recall: float
    f1: float  # population estimate
    speed: float | None
    f_latency: float  # population estimate
    n_near_positives: int  # the slice's test positives whose flag noise could flip (NearTest)
    n_near_negatives: int  # the slice's test negatives likewise


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepCurve:
    """Detection-rate curve counts (``FlagRates``) for one configuration, target rate and slice,
    on the conversations and prefixes ``evaluation`` names. Counts within one label need no
    prevalence correction."""

    configuration: Configuration
    evaluation: Evaluation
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
    near: NearRule,
    evaluation: Evaluation,
    sampling: Sampling | None,
) -> tuple[list[SweepRow], list[SweepCurve]]:
    """Every row and curve of ``grid`` for one configuration.

    ``evaluation`` says what ``validation`` and ``test`` are (decision-114); it has no default,
    so every caller states it; with a cap, ``grid.max_messages`` must equal it (a real run passes
    ``GRIDS[evaluation]``). ``sweep`` applies the
    ``prefix_cap`` itself: each test record's scores are cut to the cap, and each validation
    record's too when the threshold source is ``SUBSET_VALIDATION``. A cap does not move a record
    out of the flagged slice by length (``PREFIX_CAP >= MIN_MESSAGES``), but ``sweep`` cannot see
    authors past the cap: callers must set ``has_multiple_authors`` from the whole conversation,
    not from one already cut to the cap.

    ``sampling`` is required for a subset evaluation and must be ``None`` for the full split.
    With it, each row's ``population`` is the slice's, and its precision, F1 and latency-weighted
    F1 are population estimates (decision-115). ``sweep`` checks the records are the sample the
    counts describe, by identity, not size: ``ids_sha256`` of the test positives and test
    negatives, each with their group's ``left_out`` ids, must equal its ``realized_ids_sha256``,
    and of the validation negatives too under ``SUBSET_VALIDATION``; a record that is also left
    out is refused, and so is a sampling with no ``left_out`` (one read from a file); under
    ``VALIDATION`` the validation negatives must number the group's ``population`` (the whole
    carve-out). Any mismatch raises ``ValueError`` naming the group (an id given twice, naming
    the id). ``sweep`` checks identity only; whether the
    rows' counts agree with the sampling's realized and left-out counts is ``SweepFile``'s rule,
    checked when the file is built.

    ``near_tolerance`` is how close a conversation's highest score may sit to the threshold before
    its flag is counted as one batch noise could flip. It is in this configuration's score units,
    so each configuration passes its own (for Sentinel, 10 x noise_floor, decision-35) and every
    row records it (decision-81). ``near.build(near_tolerance)`` decides which flags count as
    near, and every row records ``near.name``. It has no default: ``HIGHEST_SCORE`` fits a score
    that moves smoothly with its inputs, and one that jumps (Sentinel's clipped score, a cascade's
    gate) needs its own rule, so every caller chooses (decision-97).

    For each ``max_fpr``: one threshold from ``threshold_at_fpr(selection_negatives(validation))``,
    applied unchanged to every slice of ``test`` (decision-75); ``latency_f1`` at each anchor's
    ``p``; ``detection_curve`` up to ``grid.max_messages``. Raises ``ValueError`` unless every
    ``test`` record is ``Split.TEST``, and when a slice of ``test`` has no positives or no
    negatives (decision-79). Rows come out in grid order (``max_fpr``, then anchor, then
    slice; curves ``max_fpr`` then slice), never in conversation order.
    """
    if not (math.isfinite(near_tolerance) and near_tolerance >= 0):
        raise ValueError(f"near_tolerance must be finite and at least 0, got {near_tolerance}")
    _check_evaluation(evaluation, grid, sampling)
    cap = evaluation.prefix_cap
    test = [capped(r, cap) for r in only(Split.TEST, test)]
    if evaluation.threshold_source is ThresholdSource.SUBSET_VALIDATION:
        validation = [capped(r, cap) for r in validation]
    negatives = selection_negatives(validation)
    if sampling is not None:
        check_sampled_records(evaluation, sampling, validation, test)
    # Which records each slice holds does not depend on the threshold: decided once.
    in_slice = {s: [i for i, r in enumerate(test) if SLICES[s](r)] for s in grid.slices}
    for slice_, members in in_slice.items():
        # detection_curve would raise too; checking here names the slice (decision-79).
        for name, wanted in (("positives", True), ("negatives", False)):
            if all(test[i].label is not wanted for i in members):
                raise ValueError(f"the {slice_} slice of test has no {name} (decision-79)")
    is_near = near.build(near_tolerance)
    validation_maxima = {
        s: [max(r.scores, default=None) for r in validation if not r.label and SLICES[s](r)]
        for s in grid.slices
    }

    rows: list[SweepRow] = []
    curves: list[SweepCurve] = []
    for max_fpr in grid.max_fprs:
        point = threshold_at_fpr(negatives, max_fpr)
        labels, flagged_at = flag_positions(test, point.threshold)
        near_flags = [is_near(r, point.threshold) for r in test]
        results = {}
        for slice_, members in in_slice.items():
            result = _SliceResult.of(
                [labels[i] for i in members],
                [flagged_at[i] for i in members],
                [near_flags[i] for i in members],
                validation_maxima[slice_],
                point.threshold,
            )
            results[slice_] = result
            curve = detection_curve(
                result.labels, result.flagged_at, max_messages=grid.max_messages
            )
            curves.append(
                SweepCurve(
                    configuration=configuration,
                    evaluation=evaluation,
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
                population = (
                    Population(negatives=metrics.fp + metrics.tn, positives=metrics.tp + metrics.fn)
                    if sampling is None
                    else sampling.populations[slice_]
                )
                estimate = population_estimate(
                    metrics, negatives=population.negatives, positives=population.positives
                )
                rows.append(
                    SweepRow(
                        configuration=configuration,
                        evaluation=evaluation,
                        max_fpr=max_fpr,
                        p_anchor=anchor,
                        p=p,
                        slice=slice_,
                        threshold=point.threshold,
                        near_tolerance=near_tolerance,
                        near_rule=near.name,
                        selection_n_flagged=point.n_flagged,
                        selection_n_negatives=point.n_negatives,
                        validation_n_flagged=result.validation_n_flagged,
                        validation_n_negatives=result.validation_n_negatives,
                        tp=metrics.tp,
                        fp=metrics.fp,
                        fn=metrics.fn,
                        tn=metrics.tn,
                        population=population,
                        precision=estimate.precision,
                        recall=metrics.recall,
                        f1=estimate.f1,
                        speed=metrics.speed,
                        f_latency=estimate.f_latency,
                        n_near_positives=result.n_near_positives,
                        n_near_negatives=result.n_near_negatives,
                    )
                )
    return rows, curves


def _check_evaluation(evaluation: Evaluation, grid: Grid, sampling: Sampling | None) -> None:
    """What ``sweep`` and ``SweepFile`` both require of an evaluation, its grid and sampling."""
    if (sampling is None) != (evaluation.evaluation_set is EvaluationSet.FULL_SPLIT):
        raise ValueError(
            "a subset evaluation needs a sampling, and the full split takes none "
            f"({evaluation.evaluation_set}, sampling {'absent' if sampling is None else 'given'})"
        )
    if evaluation.prefix_cap is not None and grid.max_messages != evaluation.prefix_cap:
        raise ValueError(
            f"grid.max_messages is {grid.max_messages}; curves must end at the cap, "
            f"{evaluation.prefix_cap}"
        )


def capped(record: ScoredConversation, cap: int | None) -> ScoredConversation:
    """``record`` scored up to message ``cap`` only; unchanged without a cap."""
    if cap is None or len(record.scores) <= cap:
        return record
    return replace(record, scores=record.scores[:cap])


def check_sampled_records(
    evaluation: Evaluation,
    sampling: Sampling,
    validation: Sequence[ScoredConversation],
    test: Sequence[ScoredConversation],
) -> None:
    """Raise ``ValueError``, naming the group, unless the records are the sample ``sampling``
    describes: the same ids, not merely as many (decisions 114 and 122)."""
    if sampling.left_out is None:
        raise ValueError(
            "a sampling read from a file has no left-out ids to check records against; "
            "build it with subset_sampling"
        )
    validation_negatives = [r.id for r in only(Split.VALIDATION, validation) if not r.label]
    by_hash = {
        Group.TEST_POSITIVES: [r.id for r in test if r.label],
        Group.TEST_NEGATIVES: [r.id for r in test if not r.label],
    }
    if evaluation.threshold_source is ThresholdSource.SUBSET_VALIDATION:
        by_hash[Group.VALIDATION_NEGATIVES] = validation_negatives
    for group, ids in by_hash.items():
        left_out = sampling.left_out[group]
        if not left_out.isdisjoint(ids):
            raise ValueError(f"{group}: records for conversations the sampling leaves out")
        if ids_sha256([*ids, *left_out]) != sampling.groups[group].realized_ids_sha256:
            raise ValueError(f"{group}: the records and left-out ids are not the realized sample")
    if evaluation.threshold_source is ThresholdSource.VALIDATION:
        carve_out = sampling.groups[Group.VALIDATION_NEGATIVES].population
        if len(validation_negatives) != carve_out:
            raise ValueError(
                f"{Group.VALIDATION_NEGATIVES}: {len(validation_negatives)} records, but the "
                f"full split's threshold is chosen on all {carve_out} carve-out negatives"
            )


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
        near_flags: list[bool],
        validation_maxima: list[float | None],
        threshold: float,
    ) -> "_SliceResult":
        near = [label for label, is_near in zip(labels, near_flags, strict=True) if is_near]
        return cls(
            labels=labels,
            flagged_at=flagged_at,
            n_near_positives=near.count(True),
            n_near_negatives=near.count(False),
            validation_n_flagged=sum(m is not None and m >= threshold for m in validation_maxima),
            validation_n_negatives=len(validation_maxima),
        )


# --- The prevalence correction (decision-115, docs/evaluation-subset.md) --------------------------


# Rows onto the metrics' population estimate (decision-42 keeps the arithmetic in ``metrics``).


def sampling_fractions(row: SweepRow) -> tuple[float, float]:
    """The row's ``(f_neg, f_pos)``: scored over population for each label in its slice, a
    ``[negatives, positives]`` pair as elsewhere in the sweep. 1.0 for both on a full row."""
    f_neg, f_pos = _fractions(row)
    return float(f_neg), float(f_pos)


def _fractions(row: SweepRow) -> tuple[Fraction, Fraction]:
    # A row's slice holds both labels (decision-79), and a population is at least its counts
    # (SweepFile), so neither denominator is 0.
    return (
        Fraction(row.fp + row.tn, row.population.negatives),
        Fraction(row.tp + row.fn, row.population.positives),
    )


def uncorrected_precision(row: SweepRow) -> float:
    """``tp / (tp + fp)`` as scored, 0.0 with no flags (decision-43). On a subset row this is not
    an estimate of anything a platform would see (about a third of the subset is positive, 2.4%
    of test), so whatever shows it must say it is uncorrected (decision-115)."""
    return row.tp / (row.tp + row.fp) if row.tp + row.fp else 0.0


def first_reviews_per_thousand(row: SweepRow) -> float:
    """Conversations flagged per 1,000 in the slice's population, each a first human review
    (decision-92): ``1000 · (tp / f_pos + fp / f_neg) / (N_pos + N_neg)``. On a full row this
    equals ``report.first_reviews(row)`` per 1,000, up to rounding in the last bit."""
    return _reviews(row)[0]


def second_reviews_per_thousand(row: SweepRow) -> float:
    """Second, independent reviews per 1,000 (decision-92), one per grooming conversation caught:
    ``1000 · (tp / f_pos) / (N_pos + N_neg)``."""
    return _reviews(row)[1]


def _reviews(row: SweepRow) -> tuple[float, float]:
    return reviews_per_thousand(
        tp=row.tp,
        fp=row.fp,
        fn=row.fn,
        tn=row.tn,
        negatives=row.population.negatives,
        positives=row.population.positives,
    )


ID_LIKE_KEYS = frozenset({"id", "ids", "conversation_id", "conversation_ids", "author", "authors"})

Setting = str | int | float
"""A pin or setting value: one scalar, never a list, so no list of ids can ride along."""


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
    ``settings`` (for Sentinel, the cache's settings by name: ``sentinel_run.sweep_meta``) hold one
    scalar per str key, and no key may be id-like. ``leakage`` is ``None`` for a detector without
    an index (d1). Annotations are not enforced by Python, so ``check_meta`` checks every leaf,
    here and again in ``write_sweep`` (the dicts could be changed in between). Not hashable: it
    holds dicts.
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
    documented in ``docs/sweep-format.md``.

    Each cell is one row (configuration, ``max_fpr``, ``p_anchor``, slice) or one curve
    (configuration, ``max_fpr``, slice), held once and inside ``grid``: building or reading a file
    that breaks this raises ``ValueError``, so a loop over ``rows`` never counts a cell twice.

    A file holds one ``evaluation`` (decision-114), with ``grid.max_messages`` equal to its cap
    when it has one, and every row and curve carries the file's. ``sampling`` is set exactly when
    the evaluation is a subset, and only for ``meta.dataset == "pan2012"`` (the groups and counts
    are PAN-2012's). The counts must agree with it, so a file read back is checked as one built:

    * on every row, ``tp + fn <= population.positives`` and ``fp + tn <= population.negatives``;
      on a full file they are equal;
    * on a subset file, each row's ``population`` is ``sampling.populations[row.slice]``, and the
      full slice's ``tp + fn`` and ``fp + tn`` are the test groups' ``scored``;
    * ``selection_n_negatives`` is the validation group's ``scored`` under ``SUBSET_VALIDATION``
      and its ``population`` under ``VALIDATION`` (checked when there is a sampling).

    Any break raises ``ValueError``. ``below_floor`` belongs to the file, not to a row: a reader
    that joins rows across files keeps each file's label with them (``docs/sweep-format.md``).
    """

    schema: int
    grid: Grid
    evaluation: Evaluation
    sampling: Sampling | None
    meta: SweepMeta
    rows: tuple[SweepRow, ...]
    curves: tuple[SweepCurve, ...]

    def __post_init__(self) -> None:
        grid = {
            "max_fpr": self.grid.max_fprs,
            "p_anchor": self.grid.p_anchors,
            "slice": self.grid.slices,
        }
        for kind, entries, cell, axes in (
            ("row", self.rows, _row_cell, ("max_fpr", "p_anchor", "slice")),
            ("curve", self.curves, _curve_cell, ("max_fpr", "slice")),
        ):
            seen: set[tuple] = set()
            for entry in entries:
                key = cell(entry)
                if key in seen:
                    raise ValueError(f"two {kind}s for one cell: {key}")
                seen.add(key)
                for axis in axes:
                    if getattr(entry, axis) not in grid[axis]:
                        raise ValueError(f"a {kind} outside the grid's {axis} values: {key}")
                if entry.evaluation != self.evaluation:
                    raise ValueError(f"a {kind} of another evaluation than the file's: {key}")
        for row in self.rows:  # NearRule checks its name; a row built without one is not
            if not TOKEN.fullmatch(row.near_rule):
                raise ValueError(f"near_rule must be one short token ({TOKEN.pattern})")
        _check_evaluation(self.evaluation, self.grid, self.sampling)
        if self.sampling is not None and self.meta.dataset != "pan2012":
            raise ValueError(f"a sampling describes PAN-2012, not {self.meta.dataset}")
        for row in self.rows:
            self._check_counts(row)
        for curve in self.curves:
            self._check_curve(curve)

    def _check_curve(self, curve: SweepCurve) -> None:
        """A curve runs to ``grid.max_messages`` and, with a sampling, counts its slice's scored
        conversations: the full slice's are the test groups' ``scored``."""
        key = _curve_cell(curve)
        if curve.messages_seen[-1:] != (self.grid.max_messages,):
            raise ValueError(f"a curve that does not end at grid.max_messages: {key}")
        if self.sampling is None:
            return
        population = self.sampling.populations[curve.slice]
        if curve.n_negatives > population.negatives or curve.n_positives > population.positives:
            raise ValueError(f"a curve counts more than its slice's population: {key}")
        groups = self.sampling.groups
        if curve.slice is Slice.FULL and (curve.n_negatives, curve.n_positives) != (
            groups[Group.TEST_NEGATIVES].scored,
            groups[Group.TEST_POSITIVES].scored,
        ):
            raise ValueError(f"a full-slice curve does not count the groups' scored tests: {key}")

    def _check_counts(self, row: SweepRow) -> None:
        """The rules on a row's counts listed in the class docstring."""
        key = _row_cell(row)
        scored = Population(negatives=row.fp + row.tn, positives=row.tp + row.fn)
        population = row.population
        if scored.negatives > population.negatives or scored.positives > population.positives:
            raise ValueError(f"a row counts more than its population: {key}")
        if self.sampling is None:
            if scored != population:
                raise ValueError(f"a full-split row's population is not its counts: {key}")
            return
        groups = self.sampling.groups
        if population != self.sampling.populations[row.slice]:
            raise ValueError(f"a row's population is not its slice's in the sampling: {key}")
        if row.slice is Slice.FULL and scored != Population(
            negatives=groups[Group.TEST_NEGATIVES].scored,
            positives=groups[Group.TEST_POSITIVES].scored,
        ):
            raise ValueError(f"a full-slice row does not count the groups' scored tests: {key}")
        validation = groups[Group.VALIDATION_NEGATIVES]
        chosen_on = (
            validation.scored
            if self.evaluation.threshold_source is ThresholdSource.SUBSET_VALIDATION
            else validation.population
        )
        if row.selection_n_negatives != chosen_on:
            raise ValueError(
                f"a threshold chosen on {row.selection_n_negatives} validation negatives, "
                f"not the {chosen_on} its source names: {key}"
            )

    @property
    def below_floor(self) -> bool:
        """Whether decision-106 item 2 labels this file's rows as below the floor: a subset run
        that stopped short of ``FLOOR`` in a negative group. Always ``False`` for the full split."""
        return self.sampling is not None and self.sampling.below_floor

    def row(
        self, configuration: Configuration, *, max_fpr: float, p_anchor: int, slice_: Slice
    ) -> SweepRow:
        """The row of one grid cell. Raises ``LookupError`` if the file does not hold it."""
        return _find(self.rows, _row_cell, (configuration, max_fpr, p_anchor, slice_), "row")

    def curve(self, configuration: Configuration, *, max_fpr: float, slice_: Slice) -> SweepCurve:
        """The detection curve of one configuration, target rate and slice. Raises
        ``LookupError`` if the file does not hold it."""
        return _find(self.curves, _curve_cell, (configuration, max_fpr, slice_), "curve")


_row_cell = attrgetter("configuration", "max_fpr", "p_anchor", "slice")
_curve_cell = attrgetter("configuration", "max_fpr", "slice")


def _find[T](entries: Iterable[T], cell: Callable[[T], tuple], key: tuple, kind: str) -> T:
    """The entry at ``key``; ``SweepFile`` holds each cell at most once."""
    for entry in entries:
        if cell(entry) == key:
            return entry
    raise LookupError(f"no {kind} for {key}")


@dataclass(frozen=True, slots=True, kw_only=True)
class SweepInput:
    """One configuration's records and near-threshold settings: the arguments of one ``sweep``.

    ``near_tolerance`` and ``near`` are per configuration, since a tolerance is in the
    configuration's score units (decision-81) and its rule depends on how the score moves under
    noise (decision-97). The records are left out of ``repr``.
    """

    configuration: Configuration
    validation: Sequence[ScoredConversation] = field(repr=False)
    test: Sequence[ScoredConversation] = field(repr=False)
    near_tolerance: float
    near: NearRule


def sweep_all(
    inputs: Iterable[SweepInput],
    *,
    meta: SweepMeta,
    grid: Grid,
    evaluation: Evaluation,
    sampling: Sampling | None,
    on_swept: Callable[[Configuration, int], None] | None = None,
) -> SweepFile:
    """``sweep`` each input over ``grid`` and gather the rows and curves, in input order, into one
    ``SweepFile`` at the current schema, with ``n_validation_records`` and ``n_test_records``
    added to ``meta.settings``.

    ``grid``, ``evaluation`` and ``sampling`` have no default: ``GRID`` with ``FULL_SPLIT`` and no
    sampling is the full test split's; ``SUBSET_GRID`` with ``COMPARISON`` and the run's
    ``Sampling`` are the Sentinel versus d1 rows (decisions 77, 78 and 114). Every input is swept
    under the same evaluation and sampling, so the file holds one. ``inputs`` is consumed one
    at a time, so a generator keeps only one configuration's records in memory;
    ``on_swept(configuration, n_rows)`` is called after each, for progress. Raises ``ValueError``,
    before sweeping where it can, for a ``meta.reported`` rate not in the grid or point whose
    configuration is not swept, a configuration given twice (a reader filtering on it would count
    its rows twice), configurations swept on different numbers of records, and record counts
    already in ``meta.settings``.
    """
    counted = {"n_validation_records", "n_test_records"}
    if clash := counted & meta.settings.keys():
        raise ValueError(f"meta.settings already has {sorted(clash)}; sweep_all counts them")
    for point in meta.reported:
        if point.max_fpr not in grid.max_fprs:
            raise ValueError(f"reported point {point} has a rate not in the grid")
    rows: list[SweepRow] = []
    curves: list[SweepCurve] = []
    swept: set[Configuration] = set()
    sizes: set[tuple[int, int]] = set()
    for item in inputs:
        if item.configuration in swept:
            raise ValueError(f"{item.configuration} is swept twice")
        swept.add(item.configuration)
        sizes.add((len(item.validation), len(item.test)))
        if len(sizes) > 1:
            raise ValueError(f"configurations swept on different numbers of records: {sizes}")
        item_rows, item_curves = sweep(
            item.configuration,
            item.validation,
            item.test,
            grid,
            near_tolerance=item.near_tolerance,
            near=item.near,
            evaluation=evaluation,
            sampling=sampling,
        )
        rows += item_rows
        curves += item_curves
        if on_swept is not None:
            on_swept(item.configuration, len(item_rows))
    for point in meta.reported:
        if point.configuration not in swept:
            raise ValueError(f"reported point {point} has a configuration not swept")
    ((n_validation, n_test),) = sizes or {(0, 0)}
    counts = {"n_validation_records": n_validation, "n_test_records": n_test}
    return SweepFile(
        schema=SWEEP_SCHEMA,
        grid=grid,
        evaluation=evaluation,
        sampling=sampling,
        meta=replace(meta, settings=meta.settings | counts),
        rows=tuple(rows),
        curves=tuple(curves),
    )


def write_sweep(sweep_file: SweepFile, path: Path) -> None:
    """Write ``sweep_file`` as indented JSON with ``allow_nan=False``. Refuses a path under a
    ``private`` directory (the file is meant to be committed), and re-checks ``meta``. An infinite
    threshold is written as ``"inf"`` or ``"-inf"``; any other NaN or infinite value raises. The
    document is encoded first and written through ``replacing``, so a refusal or a crash leaves no
    partial file.

    "Private" means a ``results/private`` or ``artifacts`` directory anywhere on the path, so the
    check holds for a path outside this checkout too.

    ``evaluation`` and ``sampling`` are encoded field by field, not through ``asdict`` (which
    cannot copy a ``MappingProxyType``): ``sampling`` as ``{"populations": {slice: {"negatives",
    "positives"}}, "groups": {group: {...}}}`` keyed by the enums' values; ``left_out`` is never
    written (decision-122). Everything but ``meta``'s
    dicts is frozen, so ``SweepFile``'s own checks from when it was built still hold."""
    write_committed(
        sweep_text(sweep_file), path, what="sweep"
    )  # encoded before anything is written


def sweep_text(sweep_file: SweepFile) -> str:
    """The text ``write_sweep`` writes for ``sweep_file``: part of ``write_sweep``'s contract is
    that a file it wrote, read back with ``read_sweep``, gives this text byte for byte, so a digest
    of it (TASK-39's check) is the digest of the file. Re-checks ``meta`` and refuses NaN, as
    ``write_sweep`` says."""
    check_meta(sweep_file.meta)
    sampling = sweep_file.sampling
    document = {
        "schema": sweep_file.schema,
        "grid": asdict(sweep_file.grid),
        "evaluation": asdict(sweep_file.evaluation),
        "sampling": None if sampling is None else _sampling_json(sampling),
        "meta": asdict(sweep_file.meta),
        "rows": [
            asdict(row) | {"threshold": json_number(row.threshold)} for row in sweep_file.rows
        ],
        "curves": [asdict(curve) for curve in sweep_file.curves],
    }
    return json.dumps(document, indent=2, allow_nan=False) + "\n"


def read_sweep(path: Path) -> SweepFile:
    """Read a file written by ``write_sweep``; raises on an unknown schema. The notebook and later
    detectors' runs read sweeps through this.

    Only schema 3 is read. A schema-2 file (full split only) is refused with a message naming
    ``scripts/migrate_sweep_schema_3.py``, which rewrites it without reading any data
    (decision-114). Mapping keys come back as ``Slice`` and ``Group`` members, not strings."""
    return parse_sweep(json.loads(path.read_text(encoding="utf-8")), source=str(path))


@dataclass(frozen=True, slots=True)
class Committed:
    """A committed sweep and the SHA-256 of its file's bytes, parsed from those bytes, so a digest
    another result stored can be checked against the file it names (``pairing.check_sources``).
    Equal to ``subset_check.sweep_digest`` of the sweep while ``write_sweep`` writes ``sweep_text``
    byte for byte."""

    sweep: SweepFile
    sha256: str

    @classmethod
    def read(cls, path: Path) -> "Committed":
        data = path.read_bytes()
        sweep = parse_sweep(json.loads(data.decode("utf-8")), source=str(path))
        return cls(sweep=sweep, sha256=sha256(data).hexdigest())


def parse_sweep(document: Mapping[str, object], *, source: str = "sweep") -> SweepFile:
    """``read_sweep`` on a document already parsed from JSON; ``source`` names it in errors."""
    if document.get("schema") == 2:
        raise ValueError(
            f"{source}: sweep schema 2; rewrite it as schema {SWEEP_SCHEMA} with "
            "scripts/migrate_sweep_schema_3.py"
        )
    if document.get("schema") != SWEEP_SCHEMA:
        raise ValueError(
            f"{source}: sweep schema {document.get('schema')!r}, expected {SWEEP_SCHEMA}"
        )
    grid = document["grid"]
    sampling = document["sampling"]
    return SweepFile(
        schema=SWEEP_SCHEMA,
        evaluation=_evaluation(document["evaluation"]),
        sampling=None if sampling is None else _sampling(sampling),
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


# --- Pairing two detectors' files (TASK-42) -------------------------------------------------------


class NotPaired(ValueError):
    """Files that are not one comparison, with each reason in ``problems``, so a reader can list
    them and tell this refusal from a malformed file's ``ValueError``."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("not one comparison: " + "; ".join(self.problems))


def paired_problems(first: SweepFile, second: SweepFile) -> list[str]:
    """Why ``first`` and ``second`` cannot be read side by side, empty when they can. Both must be
    ``COMPARISON`` files (decision-78), swept over one grid, so every cell of one has its twin in
    the other (decision-39), and report the same target rates, so the side by side sets point
    against point (decision-76). They must be on one sample: equal ``sampling`` (decision-114),
    which compares each group's counts and realized-id hash and ignores ``left_out``. Names groups
    and settings, never an id. Which detector each file is is the caller's to check
    (``pairing.check_sources``)."""
    problems = [
        f"the {name} file is not the comparison but {describe(sweep.evaluation)}"
        for name, sweep in (("first", first), ("second", second))
        if sweep.evaluation != COMPARISON
    ]
    problems += [
        f"the grids differ in their {label}: {_listed(name, getattr(first.grid, name))} and "
        f"{_listed(name, getattr(second.grid, name))}"
        for name, label in _GRID_LABELS.items()
        if getattr(first.grid, name) != getattr(second.grid, name)
    ]
    if first.sampling is not None and second.sampling is not None:
        problems += [
            f"the {group} group differs"
            for group, counts in first.sampling.groups.items()
            if counts != second.sampling.groups[group]
        ]
        if first.sampling.populations != second.sampling.populations:
            problems.append("the slices' populations differ")
    targets = [tuple(sorted({p.max_fpr for p in s.meta.reported})) for s in (first, second)]
    if targets[0] != targets[1]:
        problems.append(
            f"the reported targets differ: {_listed('max_fprs', targets[0])} and "
            f"{_listed('max_fprs', targets[1])}"
        )
    return problems


_GRID_LABELS = {
    "max_fprs": "targets",
    "p_anchors": "latency anchors",
    "max_messages": "last message",
    "slices": "slices",
}
"""Each ``Grid`` field as a reader-facing problem names it; a test keeps it complete."""


def _listed(name: str, value: object) -> str:
    """A grid setting in words: targets in percent, a tuple as ``[a, b]``."""
    if not isinstance(value, tuple):
        return str(value)
    shown = [f"{100 * v:g}%" for v in value] if name == "max_fprs" else map(str, value)
    return f"[{', '.join(shown)}]"


def check_paired(first: SweepFile, second: SweepFile) -> None:
    """Raise ``NotPaired`` with every ``paired_problems``, if any."""
    if problems := paired_problems(first, second):
        raise NotPaired(problems)


def json_number(value: float) -> float | str:
    """A threshold can be infinite (``threshold_at_fpr``); JSON has no infinity, so it is written
    as ``"inf"`` or ``"-inf"``, which ``float`` reads back. NaN stays a float and is refused."""
    return str(value) if math.isinf(value) else value


def _labelled(entry: dict) -> dict:
    """A row or curve as read, with its labels and counts turned back into their types."""
    typed = entry | {
        "configuration": Configuration(**entry["configuration"]),
        "evaluation": _evaluation(entry["evaluation"]),
        "slice": Slice(entry["slice"]),
    }
    if "population" in entry:  # rows only
        typed["population"] = Population(**entry["population"])
    return typed


def _evaluation(values: Mapping[str, object]) -> Evaluation:
    return Evaluation(
        evaluation_set=EvaluationSet(values["evaluation_set"]),
        threshold_source=ThresholdSource(values["threshold_source"]),
        prefix_cap=values["prefix_cap"],
    )


def _sampling_json(sampling: Sampling) -> dict:
    """``sampling`` keyed by the enums' values (``asdict`` cannot copy a ``MappingProxyType``)."""
    return {
        "populations": {s.value: asdict(p) for s, p in sampling.populations.items()},
        "groups": {g.value: asdict(c) for g, c in sampling.groups.items()},
    }


def _sampling(values: Mapping[str, Mapping[str, dict]]) -> Sampling:
    return Sampling(
        populations={Slice(s): Population(**p) for s, p in values["populations"].items()},
        groups={Group(g): GroupCounts(**c) for g, c in values["groups"].items()},
    )


def _meta(meta: dict) -> SweepMeta:
    expected = {f.name for f in fields(SweepMeta)}
    if meta.keys() != expected:
        raise ValueError(f"meta has keys {sorted(meta)}, expected {sorted(expected)}")
    leakage = meta["leakage"]
    return SweepMeta(
        dataset=meta["dataset"],
        pins=meta["pins"],
        settings=meta["settings"],
        carve_out=counts_from_json(CarveOutCounts, meta["carve_out"]),
        leakage=None if leakage is None else counts_from_json(LeakageCounts, leakage),
        reported=tuple(
            ReportedPoint(configuration=Configuration(**r["configuration"]), max_fpr=r["max_fpr"])
            for r in meta["reported"]
        ),
    )


def counts_from_json[T](cls: type[T], values: Mapping[str, object]) -> T:
    """A counts dataclass (``CarveOutCounts``, ``LeakageCounts``) as read back from JSON, which
    turned its (negatives, positives) pairs into lists."""
    return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in values.items()})
