"""Uncertainty for the Sentinel versus d1 comparison: author-group bootstrap intervals and paired
tests at the reported points (TASK-37; decisions 152, 153, 155 and 158 to 166).

What this module adds, and what it reuses:

- **Wilson intervals on every row (decision-152 item 1)** need nothing new. ``report.caught``,
  ``report.false_alarms``, ``report.share_caught_by`` and ``report.share_flagged_by`` turn a row's
  or curve's counts into a ``report.Rate``, and ``Rate.wilson`` gives its interval. Those rates
  stay within one label, so subset rows need no prevalence correction.
- **Author groups (decision-152 item 2, decision-153)** use the carve-out's union-find,
  ``data.validation.author_groups``, so the two never join authors differently.
- **The bootstrap and the paired tests (decision-152 items 3 to 6)** are new here. Each round
  chooses thresholds with ``metrics.threshold_from_maxima``, takes speed with
  ``metrics.speed_from_counts`` and corrects for prevalence with
  ``metrics.population_estimate_from_counts`` and ``metrics.reviews_per_thousand``: the functions
  the sweep itself calls, so a round in which every conversation is drawn once reproduces the
  comparison sweep's rows.

How a round works. Every conversation gets a weight: how many times its author group was drawn,
or 1 for an author group held fixed (decisions 159 and 160). Every count is then a weighted
count, and every rate a ratio of weighted counts, which is what copying each drawn conversation
that many times would give, without copying anything. Where groups are held fixed, every
estimate is also computed once with them left out (weight 0), as a sensitivity.

``PairedSample`` holds conversation ids and author groups, in memory only. Nothing in a
``ComparisonUncertainty`` is per conversation, so ``write_uncertainty`` can commit it.
"""

import json
import math
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from statistics import NormalDist
from types import MappingProxyType
from typing import NamedTuple

import numpy as np

from grooming_eval.data import Conversation, Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.data.validation import author_groups
from grooming_eval.detectors.sentinel import DEFAULT_MIN_SIZE_OF_SCORES
from grooming_eval.evaluation import (
    COMPARISON,
    GRIDS,
    SHA256_HEX,
    SLICES,
    Configuration,
    Population,
    Sampling,
    Slice,
    SweepFile,
    SweepInput,
    check_sampled_records,
)
from grooming_eval.harness import ScoredConversation
from grooming_eval.metrics import (
    p_from_anchor,
    population_estimate_from_counts,
    reviews_per_thousand,
    speed_from_counts,
    threshold_from_maxima,
)
from grooming_eval.private_io import REPO_ROOT, write_committed
from grooming_eval.report import Rate
from grooming_eval.scores import nan_positions

UNCERTAINTY_SCHEMA = 2
"""2 since decision-158: a first-flag test may be not testable, and the file records the family
and the cutoff. No file of schema 1 was ever committed."""

ALPHA = 0.05
"""The paired tests' family-wise error rate, and 1 - level of every single-rate interval."""

ROUNDS = 20_000
"""Bootstrap rounds (decision-152 item 3): about 83 in each tail at level 1 - 0.05/6."""

MIN_EFFECTIVE_GROUPS = 30
"""The bootstrap runs only if every sampling group has at least this many effective author groups
(decision-152 item 2); otherwise the method goes back to the task's assignee."""

UNCERTAINTY_FILE = REPO_ROOT / "results" / "pan2012_comparison_uncertainty.json"
"""The committed comparison result: aggregates only (decision-164)."""
SENTINEL_FLOOR = DEFAULT_MIN_SIZE_OF_SCORES
"""The first message at which Sentinel's skewness can flag: it needs this many message scores.
The first-flag sensitivity moves every earlier d1 flag up to it (decision-166)."""

MIN_SHARED_GROUPS = 15
"""The first-flag test runs on a slice only if the positives both detectors catch at
``TESTED_FPR`` come from at least this many author groups; below it the test is not testable
and has no interval (decision-158). About ``e^-15`` of rounds then draw none of them."""


def first_flag_runs(groups: int) -> bool:
    """decision-158's rule, the one place it is written: whether a slice's first-flag test runs
    when the positives both detectors catch come from ``groups`` author groups."""
    return groups >= MIN_SHARED_GROUPS


REPORTED_FPRS = (0.05, 0.01)
"""The reported targets (decisions 54 and 76): every estimand gets an interval at each."""

Z = NormalDist().inv_cdf(1 - ALPHA / 2)
"""The normal quantile of the single-rate Wilson intervals, tied to ``ALPHA``."""

TESTED_FPR = 0.05
"""The one target the paired tests run at; 1% is described, not tested (decision-152 item 6)."""

P_ANCHORS = GRIDS[COMPARISON].p_anchors
"""The latency anchors latency-weighted F1 is reported at, as in the comparison sweep."""

SIZE_BINS: tuple[tuple[int, int | None], ...] = (
    (1, 1),
    (2, 2),
    (3, 5),
    (6, 10),
    (11, 50),
    (51, None),
)
"""Author-group size bins, inclusive, for the committed histogram; ``None`` is unbounded."""


# --- Author groups (decision-152 item 2, decision-153) ---


def author_group_of(conversations: Sequence[Conversation]) -> dict[str, int]:
    """Each conversation's author group, by id: conversations that share any non-blank author are
    in one group, transitively (``data.validation.author_groups``, the carve-out's rule).

    Pass the conversations the comparison rows keep, validation and test together (decision-153
    item 2): a shared author ties a threshold to test flags. Group numbers mean nothing beyond
    equality. The result names conversations, so it stays in memory or in ``results/private/``.
    Raises ``ValueError`` on a repeated id.
    """
    if len({c.id for c in conversations}) != len(conversations):
        raise ValueError("a conversation id is given twice")
    return {
        conversations[i].id: number
        for number, members in enumerate(author_groups(conversations))
        for i in members
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupDiagnostic:
    """How the author groups that reach one sampling group are sized. Counts only.

    Sizes count this sampling group's conversations. ``effective_groups`` is ``(sum of sizes)^2 /
    sum of sizes^2``: the number of equal-sized groups that would carry as much information, so a
    few large groups count as few, however many small ones there are.
    ``held_fixed_conversations`` counts this sampling group's conversations in author groups held
    fixed, and ``resampled_effective_groups`` is the effective number of the rest, the groups the
    bootstrap resamples: the bar of decision-152 item 2 applies to it (decisions 159 and 160).
    """

    group: Group
    conversations: int
    groups: int
    effective_groups: float
    largest: int
    histogram: tuple[int, ...]  # one count per SIZE_BINS entry
    held_fixed_conversations: int
    resampled_effective_groups: float

    def __post_init__(self) -> None:
        held = self.held_fixed_conversations
        if not 0 <= held <= self.conversations:
            raise ValueError(f"{held} of {self.conversations} conversations held fixed")
        # One way only: holding a group can leave the effective number exactly as it was.
        if held == 0 and self.resampled_effective_groups != self.effective_groups:
            raise ValueError("with nothing held fixed, the resampled groups are all the groups")

    @property
    def enough(self) -> bool:
        return self.resampled_effective_groups >= MIN_EFFECTIVE_GROUPS


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupsDiagnostic:
    """The committed diagnostic of decision-153 item 3: one ``GroupDiagnostic`` per sampling group
    in ``Group`` order, how many strata there are (distinct sets of sampling groups an author
    group reaches) and how many author groups reach more than one sampling group, over every
    author group, and how many author groups are held fixed (decisions 159 and 160)."""

    by_group: tuple[GroupDiagnostic, ...]
    strata: int
    spanning: int
    held_fixed_groups: int

    def __post_init__(self) -> None:
        if tuple(d.group for d in self.by_group) != tuple(Group):
            raise ValueError("a diagnostic needs one entry per sampling group, in Group order")
        if (self.held_fixed_groups == 0) != (not self.any_held_fixed):
            raise ValueError("author groups are held fixed exactly when conversations are")

    @property
    def enough(self) -> bool:
        return all(d.enough for d in self.by_group)

    @property
    def any_held_fixed(self) -> bool:
        return any(d.held_fixed_conversations for d in self.by_group)


def effective_groups(sizes: Iterable[int]) -> float:
    """``(sum of sizes)^2 / sum of sizes^2``, 0.0 for no groups."""
    sizes = np.fromiter(sizes, dtype=np.float64)
    squares = (sizes * sizes).sum()
    return float(sizes.sum() ** 2 / squares) if squares else 0.0


def _can_reach_the_bar(sizes: Iterable[int]) -> bool:
    """Whether holding some number of the largest of these groups leaves the rest with
    ``MIN_EFFECTIVE_GROUPS`` effective groups (none held counts). Tail sums, so one pass."""
    ranked = np.sort(np.fromiter(sizes, dtype=np.float64))  # smallest first: prefixes are tails
    n, squares = np.cumsum(ranked), np.cumsum(ranked * ranked)
    return bool((squares > 0).any() and (n**2 / squares >= MIN_EFFECTIVE_GROUPS).any())


def held_fixed_groups(
    groups: Mapping[str, int], members: Mapping[Group, Sequence[str]]
) -> frozenset[int]:
    """The author groups the bootstrap holds fixed (decision-160 item 1, amending decision-159).

    A sampling group is a candidate while its resampled groups are below ``MIN_EFFECTIVE_GROUPS``
    effective groups and holding some number of its largest would bring them there. Repeatedly,
    the candidate furthest below (ties in ``Group`` order) has its largest remaining author group
    (ties by group number) held, whole and in every sampling group it reaches, until there is no
    candidate. One hold may lower the effective number on the way to the bar, so a hold is
    judged by whether the bar can be reached, not by the next step; and which sampling group is
    listed first does not change the result. A sampling group short because it is small, not
    because a few groups dominate it, is never a candidate, holds nothing and stays short:
    decision-152 item 2 then sends the method back to the assignee.
    """
    held: set[int] = set()
    while True:
        candidates = []
        for order, group in enumerate(Group):
            sizes = Counter(groups[c] for c in members[group] if groups[c] not in held)
            now = effective_groups(sizes.values())
            if now < MIN_EFFECTIVE_GROUPS and _can_reach_the_bar(sizes.values()):
                candidates.append((now, order, sizes))
        if not candidates:
            return frozenset(held)
        *_, sizes = min(candidates, key=lambda c: c[:2])
        held.add(min(sizes, key=lambda number: (-sizes[number], number)))


def diagnose_groups(
    groups: Mapping[str, int],
    members: Mapping[Group, Sequence[str]],
    held: frozenset[int] | None = None,
) -> GroupsDiagnostic:
    """The diagnostic for ``groups`` (``author_group_of``'s result) over each sampling group's
    conversations ``members``, with ``held`` (by default ``held_fixed_groups``'s) held fixed.
    Raises ``ValueError`` when a member has no author group."""
    if missing := sum(cid not in groups for ids in members.values() for cid in ids):
        raise ValueError(f"{missing} conversations have no author group")
    if held is None:
        held = held_fixed_groups(groups, members)
    by_group = []
    for group in Group:
        sizes = Counter(groups[cid] for cid in members[group])
        by_group.append(
            GroupDiagnostic(
                group=group,
                conversations=sum(sizes.values()),
                groups=len(sizes),
                effective_groups=effective_groups(sizes.values()),
                largest=max(sizes.values(), default=0),
                histogram=tuple(
                    sum(low <= size and (high is None or size <= high) for size in sizes.values())
                    for low, high in SIZE_BINS
                ),
                held_fixed_conversations=sum(
                    size for number, size in sizes.items() if number in held
                ),
                resampled_effective_groups=effective_groups(
                    size for number, size in sizes.items() if number not in held
                ),
            )
        )
    strata = _strata(groups, members, frozenset())
    return GroupsDiagnostic(
        by_group=tuple(by_group),
        strata=len(strata),
        spanning=sum(len(numbers) for sampled, numbers in strata.items() if len(sampled) > 1),
        held_fixed_groups=len(held),
    )


# --- What the bootstrap resamples ---


@dataclass(frozen=True, slots=True)
class PairedSample:
    """Sentinel's and d1's comparison inputs (the arguments of their ``COMPARISON`` sweeps), the
    sampling both swept with, and every kept conversation's author group. In memory only.

    Checked when built, so no instance skips the checks: each detector's records must be the
    sample ``sampling`` describes (``evaluation.check_sampled_records``, as ``sweep`` does), so
    these are the swept records; both detectors must hold the same validation and test ids with
    the same label and the same flagged-slice membership; validation records must be negatives;
    no score may be NaN; every id needs an author group; and the configurations must be
    Sentinel's and d1's, so every difference is Sentinel minus d1. Raises ``ValueError`` naming
    what failed, never an id.
    """

    sentinel: SweepInput
    d1: SweepInput
    sampling: Sampling
    groups: Mapping[str, int] = field(repr=False)

    def __post_init__(self) -> None:
        for name, entry in (("sentinel", self.sentinel), ("d1", self.d1)):
            if entry.configuration.detector != name:
                raise ValueError(f"the {name} input is {entry.configuration.detector}'s")
            check_sampled_records(COMPARISON, self.sampling, entry.validation, entry.test)
            if any(r.split is not Split.VALIDATION or r.label for r in entry.validation):
                raise ValueError(f"{name}: validation records must be validation negatives")
            if any(nan_positions(r.scores) for r in (*entry.validation, *entry.test)):
                raise ValueError(f"{name}: a record has a NaN score")
        for part in ("validation", "test"):
            sentinel, d1 = (_described(getattr(e, part)) for e in (self.sentinel, self.d1))
            if sentinel != d1:
                raise ValueError(f"the two detectors' {part} records are not the same")
        if missing := sum(
            r.id not in self.groups for r in (*self.sentinel.validation, *self.sentinel.test)
        ):
            raise ValueError(f"{missing} conversations have no author group")
        object.__setattr__(self, "groups", MappingProxyType(dict(self.groups)))


def _described(records: Sequence[ScoredConversation]) -> dict[str, tuple[bool, bool]]:
    """Each record's label and flagged-slice membership, by id; a repeated id raises."""
    described = {r.id: (r.label, SLICES[Slice.FLAGGED](r)) for r in records}
    if len(described) != len(records):
        raise ValueError("a conversation id is given twice")
    return described


# --- Results ---


class Estimand(StrEnum):
    """What one interval is about, for one detector at one reported point (decision-152 item 3)."""

    RECALL = "recall"
    FALSE_POSITIVE_RATE = "false_positive_rate"
    PRECISION = "precision"  # prevalence-corrected (decision-115)
    F_LATENCY = "f_latency"  # at the anchor the interval names
    FIRST_REVIEWS_PER_THOUSAND = "first_reviews_per_thousand"
    SECOND_REVIEWS_PER_THOUSAND = "second_reviews_per_thousand"


RATES = frozenset({Estimand.RECALL, Estimand.FALSE_POSITIVE_RATE})
"""Estimands that are k of n conversations: they also get a fixed-threshold interval and a Wilson
interval, and so a design effect."""


class Outcome(StrEnum):
    """What one paired test compares, as Sentinel minus d1 (decision-152 item 5)."""

    CAUGHT = "caught"  # share of positives flagged within the cap: positive favours Sentinel
    FALSE_FLAG = "false_flag"  # share of negatives flagged: positive favours d1
    FIRST_FLAG = "first_flag"  # mean message of first flag, positives both catch: positive, d1


TESTS: tuple[tuple[Slice, Outcome], ...] = tuple((s, o) for s in Slice for o in Outcome)
"""The pre-registered family (decision-152 item 5): every outcome on both slices, at
``TESTED_FPR``. Fixed here, not by a caller, so no run can test fewer at a looser level."""

FAMILY = len(TESTS)

TEST_LEVEL = 1 - ALPHA / FAMILY
"""Each paired test's interval level under the Bonferroni correction."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Interval:
    """A percentile bootstrap interval around the observed value.

    ``estimate`` is the value on the sample as observed (every conversation drawn once), not the
    bootstrap mean. ``mc_error`` is the larger of the two bounds' Monte Carlo standard errors: how
    far another seed would typically move a bound.
    """

    estimate: float
    low: float
    high: float
    level: float
    mc_error: float

    def __post_init__(self) -> None:
        if not (self.low <= self.high and 0 < self.level < 1 and self.mc_error >= 0):
            raise ValueError(f"an interval that cannot happen: {self}")

    @property
    def width(self) -> float:
        return self.high - self.low


def expected_design_effect(
    *,
    fixed: Interval | None,
    count: tuple[int, int] | None,
    resampled_fixed: Interval | None,
    resampled_count: tuple[int, int] | None,
) -> float | None:
    """``(width(fixed) / width(Wilson))^2`` over the same conversations: how much author
    clustering alone inflates the variance over independent conversations (decision-152 item 4).
    Where groups are held fixed (``resampled_count`` given), both are over the resampled
    conversations only (decision-161 item 1), and it is ``None`` when the resampled interval is
    undefined (decision-162). ``None`` too when not a rate or when the Wilson interval has no
    width."""
    if fixed is None:
        return None
    if resampled_count is not None:
        if resampled_fixed is None:
            return None
        fixed, count = resampled_fixed, resampled_count
    low, high = Rate(*count).wilson(z=Z)
    return (fixed.width / (high - low)) ** 2 if high > low else None


@dataclass(frozen=True, slots=True, kw_only=True)
class PointInterval:
    """One estimand for one detector at one reported point, at level ``1 - ALPHA``.

    ``interval`` re-chooses the threshold in every round. For a rate (``RATES``), ``fixed`` keeps
    the threshold where the comparison sweep put it, and ``count`` is the observed ``(k, n)``,
    from which ``wilson`` is computed, never stored (decision-152 item 1). ``p_anchor`` is set
    for ``F_LATENCY`` only.

    Where author groups are held fixed (decisions 159 to 162): ``without_held`` is the estimate
    with them left out, thresholds re-chosen without them, and for a rate ``without_held_count``
    is the ``(k, n)`` it is; ``resampled_count`` is ``count`` over the resampled conversations
    only, at the observed thresholds, and ``resampled_fixed`` the fixed-threshold interval over
    the same conversations, which the design effect is taken from. ``resampled_fixed`` is
    ``None`` when that rate was undefined (no resampled positives or negatives drawn) in
    ``resampled_undefined_rounds`` of the rounds, and the design effect with it (decision-162).
    All are ``None`` when nothing is held.

    ``design_effect`` is stored, and checked against the widths it comes from
    (``expected_design_effect``), so that no reader recomputes it from the fields over every
    conversation.
    """

    configuration: Configuration
    max_fpr: float
    slice: Slice
    estimand: Estimand
    p_anchor: int | None
    interval: Interval
    fixed: Interval | None
    count: tuple[int, int] | None
    without_held: float | None
    without_held_count: tuple[int, int] | None
    resampled_count: tuple[int, int] | None
    resampled_undefined_rounds: int | None
    resampled_fixed: Interval | None
    design_effect: float | None

    def __post_init__(self) -> None:
        is_rate = self.estimand in RATES
        if (self.p_anchor is not None) != (self.estimand is Estimand.F_LATENCY):
            raise ValueError(f"{self.estimand}: p_anchor goes with f_latency only")
        if (self.fixed is not None, self.count is not None) != (is_rate, is_rate):
            raise ValueError(f"{self.estimand}: fixed and count go with rates only")
        if self.max_fpr not in REPORTED_FPRS:
            raise ValueError(f"{self.max_fpr} is not a reported target")
        held_rate = self.without_held is not None and is_rate
        parts = (self.without_held_count, self.resampled_count, self.resampled_undefined_rounds)
        if any((part is not None) != held_rate for part in parts) or (
            self.resampled_fixed is not None and not held_rate
        ):
            raise ValueError(
                f"{self.estimand}: a left-out count, resampled count and resampled interval go "
                "with rates where groups are held fixed (decisions 160 and 161)"
            )
        if held_rate:
            self._check_rate_parts()
        expected = expected_design_effect(
            fixed=self.fixed,
            count=self.count,
            resampled_fixed=self.resampled_fixed,
            resampled_count=self.resampled_count,
        )
        if (expected is None) != (self.design_effect is None) or (
            expected is not None and not math.isclose(expected, self.design_effect)
        ):
            raise ValueError(f"a design effect of {self.design_effect}, not {expected}")

    def _check_rate_parts(self) -> None:
        k, n = self.without_held_count
        if not (0 <= k <= n and n > 0 and math.isclose(self.without_held, k / n)):
            raise ValueError(f"a left-out rate of {self.without_held} is not {k} of {n}")
        if not all(
            0 <= part <= whole for part, whole in zip(self.resampled_count, self.count, strict=True)
        ):
            raise ValueError("the resampled conversations are part of the counted ones")
        if self.resampled_undefined_rounds < 0:
            raise ValueError(f"{self.resampled_undefined_rounds} rounds cannot be undefined")
        if (self.resampled_undefined_rounds > 0) != (self.resampled_fixed is None):
            raise ValueError(
                "a resampled interval exactly when the resampled rate is defined in every round "
                "(decision-162)"
            )
        k, n = self.resampled_count
        if self.resampled_fixed is not None and not (
            n > 0 and math.isclose(self.resampled_fixed.estimate, k / n)
        ):
            raise ValueError("the resampled interval is not around the resampled count's rate")

    @property
    def wilson(self) -> tuple[float, float] | None:
        """The per-conversation interval at the same level, from ``count``."""
        return None if self.count is None else Rate(*self.count).wilson(z=Z)

    @property
    def threshold_noise(self) -> float | None:
        """How much wider re-choosing the threshold makes the interval than holding it fixed."""
        return None if self.fixed is None else self.interval.width - self.fixed.width


@dataclass(frozen=True, slots=True, kw_only=True)
class McNemar:
    """Exact McNemar on discordant pairs: ``b`` flagged by Sentinel only, ``c`` by d1 only; ``p``
    two-sided. Ignores author clustering and threshold noise, so it is a check, not the verdict."""

    b: int
    c: int
    p: float


class Verdict(StrEnum):
    """A paired test's outcome (decisions 152 and 158)."""

    BEYOND_CHANCE = "beyond_chance"  # the interval excludes 0
    WITHIN_CHANCE = "within_chance"  # it does not: no difference shown, which is not none
    NOT_TESTABLE = "not_testable"  # too few shared catches to run (decision-158)


def _check_shared(both_caught: int, groups: int) -> None:
    if not (0 <= groups <= both_caught and (groups == 0) == (both_caught == 0)):
        raise ValueError(f"{both_caught} shared catches cannot come from {groups} author groups")


@dataclass(frozen=True, slots=True, kw_only=True)
class PairedTest:
    """Whether Sentinel and d1 differ beyond chance on one outcome, at ``TESTED_FPR`` on one slice.

    ``difference`` is Sentinel minus d1 at level ``TEST_LEVEL``; ``Outcome`` says which sign
    favours whom. ``mcnemar`` goes with ``CAUGHT`` and ``FALSE_FLAG``. ``both_caught`` and
    ``both_caught_groups``, the positives the ``FIRST_FLAG`` mean is over and the author groups
    they come from, go with ``FIRST_FLAG``, whose ``difference`` is ``None`` exactly when those
    groups number fewer than ``MIN_SHARED_GROUPS``: not testable (decision-158).

    Where author groups are held fixed, ``without_held`` is the difference with them left out, a
    point estimate with no verdict (decision-159 item 4). For ``FIRST_FLAG``,
    ``without_held_both_caught`` and ``without_held_both_caught_groups`` count its shared
    catches, and the difference is ``None`` below ``MIN_SHARED_GROUPS`` of them (decision-160
    item 3). All three are ``None`` when nothing is held.

    ``floor_adjusted`` goes with a ``FIRST_FLAG`` test that runs: the same difference with every
    d1 first flag before ``SENTINEL_FLOOR`` moved up to it, at level ``1 - ALPHA``, with no verdict
    (decision-166). It can only be smaller than the difference.
    """

    slice: Slice
    outcome: Outcome
    difference: Interval | None
    mcnemar: McNemar | None
    both_caught: int | None
    both_caught_groups: int | None
    without_held: float | None
    without_held_both_caught: int | None
    without_held_both_caught_groups: int | None
    floor_adjusted: Interval | None

    def __post_init__(self) -> None:
        first_flag = self.outcome is Outcome.FIRST_FLAG
        absent = (self.mcnemar is None, self.both_caught is None, self.both_caught_groups is None)
        if absent != (first_flag, not first_flag, not first_flag):
            raise ValueError(f"{self.outcome}: mcnemar or both_caught on the wrong outcome")
        if first_flag:
            _check_shared(self.both_caught, self.both_caught_groups)
        below = first_flag and not first_flag_runs(self.both_caught_groups)
        if (self.difference is None) != below:
            raise ValueError(
                f"{self.outcome}: only a first-flag test below {MIN_SHARED_GROUPS} shared-catch "
                "author groups is not testable, and it has no interval (decision-158)"
            )
        if self.difference is not None and not math.isclose(self.difference.level, TEST_LEVEL):
            raise ValueError(f"a paired test at level {self.difference.level}, not {TEST_LEVEL}")
        self._check_floor_adjusted(first_flag)
        counts = (self.without_held_both_caught, self.without_held_both_caught_groups)
        if not first_flag:
            if counts != (None, None):
                raise ValueError(f"{self.outcome}: shared-catch counts go with first_flag only")
        elif (counts[0] is None) != (counts[1] is None):
            raise ValueError("first_flag: both left-out shared-catch counts, or neither")
        elif counts[0] is None:
            if self.without_held is not None:
                raise ValueError("first_flag: a left-out difference needs its shared-catch counts")
        else:
            _check_shared(*counts)
            runs = self.testable and first_flag_runs(counts[1])
            if (self.without_held is not None) != runs:
                raise ValueError(
                    "first_flag: a left-out difference exactly where the main test runs and its "
                    f"own shared catches come from {MIN_SHARED_GROUPS} author groups or more "
                    "(decisions 160 and 161)"
                )

    def _check_floor_adjusted(self, first_flag: bool) -> None:
        adjusted = self.floor_adjusted
        if (adjusted is not None) != (first_flag and self.difference is not None):
            raise ValueError(
                f"{self.outcome}: a floor-adjusted difference exactly where a first-flag test "
                "runs (decision-166)"
            )
        if adjusted is None:
            return
        if not math.isclose(adjusted.level, 1 - ALPHA):
            raise ValueError(
                f"a floor-adjusted interval at level {adjusted.level}, not {1 - ALPHA}"
            )
        if adjusted.estimate > self.difference.estimate + 1e-9:
            raise ValueError("moving d1's flags later cannot widen Sentinel's lead")

    @property
    def testable(self) -> bool:
        return self.difference is not None

    @property
    def has_without_held(self) -> bool:
        """Whether the left-out sensitivity was computed: for ``FIRST_FLAG`` its shared-catch
        counts are stored even where no difference is reported."""
        if self.outcome is Outcome.FIRST_FLAG:
            return self.without_held_both_caught is not None
        return self.without_held is not None

    @property
    def verdict(self) -> "Verdict":
        """Whether the difference's interval excludes 0, or that the test could not run. Three
        states, so "not testable" cannot be read as "within chance" by a falsy check: a
        not-testable outcome says nothing about whether the detectors differ (decision-158)."""
        if self.difference is None:
            return Verdict.NOT_TESTABLE
        if self.difference.low > 0 or self.difference.high < 0:
            return Verdict.BEYOND_CHANCE
        return Verdict.WITHIN_CHANCE


@dataclass(frozen=True, slots=True, kw_only=True)
class Sources:
    """What the result was computed from: the SHA-256 of each detector's committed comparison
    sweep file and the fingerprint of d1's frozen alert rule (decisions 117 and 118)."""

    sentinel_sweep_sha256: str
    d1_sweep_sha256: str
    d1_rule_fingerprint: str

    def __post_init__(self) -> None:
        if not all(SHA256_HEX.fullmatch(v) for v in asdict(self).values()):
            raise ValueError("sources must be 64 lowercase hex digits each")


@dataclass(frozen=True, slots=True, kw_only=True)
class ComparisonUncertainty:
    """Everything TASK-37 commits: counts, rates and settings only, nothing per conversation.

    Checked when built and so when read: the family is ``TESTS`` in order, at ``ALPHA``; every
    point is one of the two detectors' at a reported target; the numpy version and bit generator
    sit beside the seed, since numpy does not promise the same stream across versions
    (decision-153 item 4).
    """

    schema: int
    sentinel: Configuration
    d1: Configuration
    sources: Sources
    alpha: float
    family: int
    min_shared_groups: int
    sentinel_floor: int
    rounds: int
    seed: int
    numpy_version: str
    bit_generator: str
    groups: GroupsDiagnostic
    points: tuple[PointInterval, ...]
    tests: tuple[PairedTest, ...]

    def __post_init__(self) -> None:
        if self.schema != UNCERTAINTY_SCHEMA:
            raise ValueError(f"uncertainty schema {self.schema}, not {UNCERTAINTY_SCHEMA}")
        if self.alpha != ALPHA:
            raise ValueError(f"alpha {self.alpha} is not the pre-registered {ALPHA}")
        if self.family != FAMILY:
            raise ValueError(f"a family of {self.family}, not the pre-registered {FAMILY}")
        if self.min_shared_groups != MIN_SHARED_GROUPS:
            raise ValueError(
                f"a first-flag cutoff of {self.min_shared_groups} author groups, not "
                f"decision-158's {MIN_SHARED_GROUPS}"
            )
        if self.sentinel_floor != SENTINEL_FLOOR:
            raise ValueError(
                f"a first-flag floor of {self.sentinel_floor}, not skewness's {SENTINEL_FLOOR}"
            )
        if tuple((t.slice, t.outcome) for t in self.tests) != TESTS:
            raise ValueError("the paired tests are not the pre-registered family")
        shared = {t.slice: t for t in self.tests if t.outcome is Outcome.FIRST_FLAG}
        full, flagged = shared[Slice.FULL], shared[Slice.FLAGGED]
        if not (
            flagged.both_caught <= full.both_caught
            and flagged.both_caught_groups <= full.both_caught_groups
        ) or (
            full.without_held_both_caught is not None
            and not (
                flagged.without_held_both_caught <= full.without_held_both_caught
                and flagged.without_held_both_caught_groups <= full.without_held_both_caught_groups
            )
        ):
            raise ValueError("the flagged slice cannot share more catches than the full slice")
        expected = [
            (configuration, max_fpr, slice_, estimand, anchor)
            for configuration in (self.sentinel, self.d1)
            for max_fpr in REPORTED_FPRS
            for slice_ in Slice
            for estimand, anchor in _estimands()
        ]
        seen = [(p.configuration, p.max_fpr, p.slice, p.estimand, p.p_anchor) for p in self.points]
        if seen != expected:
            raise ValueError("the points are not every reported point once, in order")
        if any(not math.isclose(p.interval.level, 1 - ALPHA) for p in self.points):
            raise ValueError(f"a point interval not at level {1 - ALPHA}")
        if not self.groups.enough:
            raise ValueError("intervals from groups below the bar of decision-152 item 2")
        any_held = self.groups.any_held_fixed
        if any((p.without_held is not None) != any_held for p in self.points):
            raise ValueError(
                "every point has a left-out estimate exactly when an author group is held fixed "
                "(decision-159)"
            )
        for t in self.tests:
            if t.has_without_held != any_held:
                raise ValueError(
                    f"{t.slice} {t.outcome}: a left-out value exactly when an author group is "
                    "held fixed (decisions 159 and 160)"
                )
        self._check_held_counts()

    def _check_held_counts(self) -> None:
        """The rates' denominators agree: every detector and target counts the same
        conversations on a slice; with groups held, the left-out and resampled counts are over
        the same conversations, the full slice leaves out what the diagnostic says is held, and
        the flagged slice no more than that."""
        held = {d.group: d.held_fixed_conversations for d in self.groups.by_group}
        denominators: dict[tuple[Slice, Estimand], set[tuple]] = {}
        for p in self.points:
            if p.count is None:
                continue
            parts = (p.count[1], p.resampled_count and p.resampled_count[1])
            denominators.setdefault((p.slice, p.estimand), set()).add(parts)
            if p.resampled_count is None:
                continue
            if p.without_held_count[1] != p.resampled_count[1]:
                raise ValueError(
                    f"{p.estimand}: left-out and resampled counts over other conversations"
                )
            group = Group.TEST_POSITIVES if p.estimand is Estimand.RECALL else Group.TEST_NEGATIVES
            left = p.count[1] - p.resampled_count[1]
            if left != held[group] if p.slice is Slice.FULL else left > held[group]:
                raise ValueError(
                    f"{p.estimand} on the {p.slice} slice leaves out {left} conversations, but "
                    f"{held[group]} {group} are held fixed"
                )
        if any(len(seen) > 1 for seen in denominators.values()):
            raise ValueError("detectors or targets count different conversations on one slice")


# --- Computation ---


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value. Under no difference each discordant pair is a fair coin, so
    ``b ~ Binomial(b + c, 1/2)``; the p-value doubles the smaller tail, capped at 1. With no
    discordant pairs it is 1.0. Computed in integers, so it is exact before the final division."""
    if b < 0 or c < 0:
        raise ValueError(f"discordant counts cannot be below 0: {b}, {c}")
    n = b + c
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1))
    return min(1.0, 2 * tail / 2**n)


def bootstrap(
    sample: PairedSample, *, sources: Sources, seed: int, rounds: int = ROUNDS
) -> ComparisonUncertainty:
    """The stratified author-group bootstrap of decision-152 items 3 to 6 and decision-153.

    A stratum is the set of sampling groups an author group's conversations fall in. Each round
    draws, within each stratum, as many author groups as it holds, with replacement; a drawn
    group brings all its conversations, weighted by how often it was drawn. Both detectors share
    the draw and re-choose their thresholds on the same drawn validation negatives
    (``threshold_from_maxima``). The same draws, at the observed thresholds, give the
    fixed-threshold intervals.

    Author groups ``held_fixed_groups`` names are in every round once, not drawn (decisions 159
    and 160); each estimate is also given with them left out, thresholds re-chosen without them,
    except a first-flag difference that does not run there (decisions 160 and 161).

    On a slice where the positives both detectors catch come from fewer than
    ``MIN_SHARED_GROUPS`` author groups, the first-flag difference is not computed in any round
    and its test is not testable (decision-158).

    Raises ``ValueError`` before drawing when the diagnostic is not ``enough`` (the method then
    returns to the assignee), and during a round in which a quantity is undefined (no positive
    caught by both detectors on a slice whose first-flag test runs, or a slice with no drawn
    positives or negatives): no round is dropped silently, since dropping the rounds where a
    detector does worst would bias the interval (decision-155). Also raises, naming the left-out
    sensitivity, when leaving the held groups out empties a slice (decision-160 item 3).
    """
    if rounds < 1:
        raise ValueError(f"rounds must be at least 1, got {rounds}")
    if (aggregator := sample.sentinel.configuration.aggregator) != "skewness":
        raise ValueError(
            f"Sentinel aggregates with {aggregator}; the first-flag floor is skewness's "
            "(decision-166)"
        )
    data = _Data.of(sample)
    if not data.diagnostic.enough:
        raise ValueError(
            "too few effective author groups for the bootstrap (decision-152 item 2), after "
            "holding the largest fixed (decisions 159 and 160): "
            f"{[round(d.resampled_effective_groups, 1) for d in data.diagnostic.by_group]}"
        )
    rng = np.random.default_rng(seed)
    state = _observed(data)
    thresholds, facts, testable, observed = state
    left_out = _without_held(data, state) if data.diagnostic.any_held_fixed else None
    replicates: dict[Key, list[float]] = {}
    for _ in range(rounds):
        weights = data.draw(rng)
        drawn = data.replicate(
            weights, data.thresholds(weights), fixed=thresholds, first_flag_on=testable
        )
        for key, value in drawn.items():
            replicates.setdefault(key, []).append(value)

    def interval(key: Key, level: float) -> Interval:
        # At the observed thresholds, a fixed-threshold rate's observed value is the rate's own;
        # over the resampled conversations only, it is their count's.
        if isinstance(key, PointKey) and key.resampled:
            k, n = left_out.resampled_counts[key._replace(fixed=False, resampled=False)]
            estimate = k / n
        else:
            estimate = observed[key._replace(fixed=False) if isinstance(key, PointKey) else key]
        return _percentile(estimate, np.array(replicates[key]), level)

    points = []
    for name, entry in (("sentinel", sample.sentinel), ("d1", sample.d1)):
        for max_fpr in REPORTED_FPRS:
            for slice_ in Slice:
                for estimand, anchor in _estimands():
                    key = PointKey(name, max_fpr, slice_, estimand, anchor)
                    is_rate = estimand in RATES
                    parts = left_out is not None and is_rate
                    resampled_key = key._replace(fixed=True, resampled=True)
                    undefined = rounds - len(replicates.get(resampled_key, ())) if parts else None
                    fixed = interval(key._replace(fixed=True), 1 - ALPHA) if is_rate else None
                    resampled_fixed = (
                        interval(resampled_key, 1 - ALPHA) if parts and not undefined else None
                    )
                    resampled_count = left_out.resampled_counts[key] if parts else None
                    points.append(
                        PointInterval(
                            configuration=entry.configuration,
                            max_fpr=max_fpr,
                            slice=slice_,
                            estimand=estimand,
                            p_anchor=anchor,
                            interval=interval(key, 1 - ALPHA),
                            fixed=fixed,
                            count=facts.counts[key] if is_rate else None,
                            without_held=None if left_out is None else left_out.values[key],
                            without_held_count=left_out.counts[key] if parts else None,
                            resampled_count=resampled_count,
                            resampled_undefined_rounds=undefined,
                            resampled_fixed=resampled_fixed,
                            design_effect=expected_design_effect(
                                fixed=fixed,
                                count=facts.counts[key] if is_rate else None,
                                resampled_fixed=resampled_fixed,
                                resampled_count=resampled_count,
                            ),
                        )
                    )
    tests = []
    for slice_, outcome in TESTS:
        key = TestKey(slice_, outcome)
        first_flag = outcome is Outcome.FIRST_FLAG
        counted = left_out is not None and first_flag
        runs = not first_flag or slice_ in testable
        tests.append(
            PairedTest(
                slice=slice_,
                outcome=outcome,
                difference=interval(key, TEST_LEVEL) if runs else None,
                mcnemar=facts.mcnemar.get((slice_, outcome)),
                both_caught=facts.both_caught[slice_] if first_flag else None,
                both_caught_groups=facts.both_caught_groups[slice_] if first_flag else None,
                without_held=None if left_out is None else left_out.values.get(key),
                without_held_both_caught=left_out.both_caught[slice_] if counted else None,
                without_held_both_caught_groups=left_out.both_caught_groups[slice_]
                if counted
                else None,
                floor_adjusted=interval(key._replace(floor_adjusted=True), 1 - ALPHA)
                if first_flag and runs
                else None,
            )
        )
    return ComparisonUncertainty(
        schema=UNCERTAINTY_SCHEMA,
        sentinel=sample.sentinel.configuration,
        d1=sample.d1.configuration,
        sources=sources,
        alpha=ALPHA,
        family=FAMILY,
        min_shared_groups=MIN_SHARED_GROUPS,
        sentinel_floor=SENTINEL_FLOOR,
        rounds=rounds,
        seed=seed,
        numpy_version=np.__version__,
        bit_generator=type(rng.bit_generator).__name__,
        groups=data.diagnostic,
        points=tuple(points),
        tests=tuple(tests),
    )


def _estimands() -> Iterator[tuple[Estimand, int | None]]:
    for estimand in Estimand:
        if estimand is Estimand.F_LATENCY:
            yield from ((estimand, anchor) for anchor in P_ANCHORS)
        else:
            yield estimand, None


def _percentile(estimate: float, values: np.ndarray, level: float) -> Interval:
    """The percentile interval of ``values`` at ``level``.

    A bound is the ``q``-quantile of the replicates. How many replicates fall below the true
    quantile is Binomial(B, q), so its share has standard error ``s = sqrt(q (1 - q) / B)``; half
    the spread between the ``q - s`` and ``q + s`` quantiles approximates one standard error of
    the bound in the statistic's units. ``mc_error`` is the larger of the two bounds'.
    """
    tail = (1 - level) / 2
    s = [math.sqrt(q * (1 - q) / len(values)) for q in (tail, 1 - tail)]
    probabilities = [tail, 1 - tail]
    for q, spread in zip((tail, 1 - tail), s, strict=True):
        probabilities += [max(0.0, q - spread), min(1.0, q + spread)]
    low, high, *band = np.quantile(values, probabilities)
    errors = [(band[1] - band[0]) / 2, (band[3] - band[2]) / 2]
    return Interval(
        estimate=float(estimate),
        low=float(low),
        high=float(high),
        level=level,
        mc_error=float(max(errors)),
    )


class PointKey(NamedTuple):
    """Which number a replicate holds for one detector at one reported point."""

    detector: str
    max_fpr: float
    slice: Slice
    estimand: Estimand
    anchor: int | None
    fixed: bool = False  # at the observed threshold rather than the round's own
    resampled: bool = False  # over the resampled conversations only, held ones left out


class TestKey(NamedTuple):
    """Which paired difference a replicate holds."""

    slice: Slice
    outcome: Outcome
    floor_adjusted: bool = False  # d1's first flags moved up to SENTINEL_FLOOR (decision-166)


TestKey.__test__ = False  # its name starts with Test; pytest must not collect it

Key = PointKey | TestKey
Thresholds = dict[tuple[str, float], float]


@dataclass(frozen=True, slots=True)
class _Facts:
    """What only the observed sample gives: the rates' counts (for Wilson), McNemar's discordant
    pairs, how many positives both detectors catch and from how many author groups."""

    counts: dict[PointKey, tuple[int, int]]
    mcnemar: dict[tuple[Slice, Outcome], McNemar]
    both_caught: dict[Slice, int]
    both_caught_groups: dict[Slice, int]


@dataclass(slots=True)
class _Detector:
    """One detector's scores as arrays aligned to ``_Data``'s order. ``scores`` is test by message,
    NaN only past a conversation's end (``PairedSample`` refuses NaN scores), where a comparison
    with a threshold is False. ``descending`` holds the validation maxima's distinct values,
    highest first, and ``value_of`` each validation conversation's position in it (-1 when it has
    no score, so it counts in the denominator and is never flagged, as in ``threshold_at_fpr``).
    """

    scores: np.ndarray
    descending: np.ndarray
    value_of: np.ndarray
    flags: dict[float, np.ndarray] = field(default_factory=dict)

    @classmethod
    def of(
        cls,
        records: Mapping[str, ScoredConversation],
        validation: Sequence[str],
        test: Sequence[str],
    ) -> "_Detector":
        cap = COMPARISON.prefix_cap
        matrix = np.full((len(test), cap), np.nan)
        for row, cid in enumerate(test):
            scores = records[cid].scores[:cap]
            matrix[row, : len(scores)] = scores
        maxima = np.array([max(records[cid].scores[:cap], default=np.nan) for cid in validation])
        known = ~np.isnan(maxima)
        ascending, inverse = np.unique(maxima[known], return_inverse=True)
        value_of = np.full(len(validation), -1)
        value_of[known] = len(ascending) - 1 - inverse
        return cls(scores=matrix, descending=ascending[::-1], value_of=value_of)

    def first_flags(self, threshold: float) -> np.ndarray:
        """Each test conversation's first-flag message at ``threshold``, 0 when never flagged:
        ``harness.first_flag``'s rule. Cached by threshold: a round's threshold is one of the
        validation maxima's distinct values (or just above one), so the cache holds at most two
        entries per distinct maximum, each an int16 per test conversation (a flag is <= 50)."""
        if threshold not in self.flags:
            with np.errstate(invalid="ignore"):
                hit = self.scores >= threshold
            first = np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, 0)
            self.flags[threshold] = first.astype(np.int16)
        return self.flags[threshold]

    def threshold(self, weights: np.ndarray, max_fpr: float) -> float:
        """``threshold_from_maxima`` on the validation negatives drawn with ``weights``. The
        weighted ``bincount`` goes through float64, exact for counts below 2**53."""
        known = self.value_of >= 0
        counts = np.bincount(
            self.value_of[known], weights=weights[known], minlength=len(self.descending)
        ).astype(np.int64)
        point = threshold_from_maxima(
            zip(self.descending, counts, strict=True), int(weights.sum()), max_fpr
        )
        return point.threshold


def _strata(
    groups: Mapping[str, int], members: Mapping[Group, Sequence[str]], held: frozenset[int]
) -> dict[frozenset[Group], list[int]]:
    """The resampled author groups (all but ``held``) by the set of sampling groups they reach
    (decision-153 item 1)."""
    reached: dict[int, set[Group]] = {}
    for group, ids in members.items():
        for cid in ids:
            if (number := groups[cid]) not in held:
                reached.setdefault(number, set()).add(group)
    strata: dict[frozenset[Group], list[int]] = {}
    for number, sampled in sorted(reached.items()):
        strata.setdefault(frozenset(sampled), []).append(number)
    return strata


@dataclass(slots=True)
class _Data:
    """A ``PairedSample`` as arrays: validation conversations first, then test, one order."""

    detectors: dict[str, _Detector]
    n_validation: int
    positive: np.ndarray  # test only
    in_slice: dict[Slice, np.ndarray]  # test only
    populations: Mapping[Slice, Population]
    group_of: np.ndarray  # every conversation's author-group index
    strata: list[np.ndarray]  # author-group indices of each resampled stratum
    held: np.ndarray  # author-group indices held fixed (decision-159)
    diagnostic: GroupsDiagnostic

    @classmethod
    def of(cls, sample: PairedSample) -> "_Data":
        validation = sorted(r.id for r in sample.sentinel.validation)
        test = sorted(r.id for r in sample.sentinel.test)
        records = {
            name: {r.id: r for r in (*entry.validation, *entry.test)}
            for name, entry in (("sentinel", sample.sentinel), ("d1", sample.d1))
        }
        reference = records["sentinel"]
        members = {
            Group.TEST_POSITIVES: [c for c in test if reference[c].label],
            Group.TEST_NEGATIVES: [c for c in test if not reference[c].label],
            Group.VALIDATION_NEGATIVES: validation,
        }
        numbers = sorted({sample.groups[cid] for cid in (*validation, *test)})
        index = {number: i for i, number in enumerate(numbers)}
        held = held_fixed_groups(sample.groups, members)
        return cls(
            detectors={name: _Detector.of(r, validation, test) for name, r in records.items()},
            n_validation=len(validation),
            positive=np.array([reference[c].label for c in test]),
            # sweep judges slices on capped records; a cap of 50 never moves a record out of
            # the flagged slice (PREFIX_CAP >= MIN_MESSAGES), so the whole record gives the same.
            in_slice={s: np.array([SLICES[s](reference[c]) for c in test]) for s in Slice},
            populations=sample.sampling.populations,
            group_of=np.array([index[sample.groups[cid]] for cid in (*validation, *test)]),
            strata=[
                np.array([index[n] for n in stratum])
                for stratum in _strata(sample.groups, members, held).values()
            ],
            held=np.array(sorted(index[n] for n in held), dtype=np.int64),
            diagnostic=diagnose_groups(sample.groups, members, held),
        )

    @property
    def ones(self) -> np.ndarray:
        return np.ones(len(self.group_of), dtype=np.int64)

    def draw(self, rng: np.random.Generator) -> np.ndarray:
        """Each conversation's weight in one round: how often its author group was drawn, and 1
        for a group held fixed (decision-159)."""
        picks = np.concatenate([s[rng.integers(0, len(s), len(s))] for s in self.strata])
        drawn = np.bincount(picks, minlength=self.group_of.max() + 1)
        drawn[self.held] = 1
        return drawn[self.group_of]

    @property
    def resampled_test(self) -> np.ndarray:
        """1 for a test conversation the bootstrap resamples, 0 for one held fixed."""
        return self.weights_without_held()[self.n_validation :]

    def weights_without_held(self) -> np.ndarray:
        """Every conversation once, and the held-fixed author groups' not at all (decision-159
        item 4)."""
        kept = np.ones(self.group_of.max() + 1, dtype=np.int64)
        kept[self.held] = 0
        return kept[self.group_of]

    def thresholds(self, weights: np.ndarray) -> Thresholds:
        """Each detector's threshold at each reported target, on the drawn validation negatives."""
        validation = weights[: self.n_validation]
        return {
            (name, max_fpr): detector.threshold(validation, max_fpr)
            for name, detector in self.detectors.items()
            for max_fpr in REPORTED_FPRS
        }

    def replicate(
        self,
        weights: np.ndarray,
        thresholds: Thresholds,
        *,
        fixed: Thresholds | None,
        first_flag_on: frozenset[Slice],
    ) -> dict[Key, float]:
        """Every number at every reported point for one set of weights at ``thresholds``, and with
        ``fixed`` (the observed thresholds) the rates at those too, and, where groups are held
        fixed, the rates at those over the resampled conversations only (decision-161 item 1).
        The first-flag difference is computed only on the slices in ``first_flag_on``
        (decision-158)."""
        test = weights[self.n_validation :]
        resampled = test * self.resampled_test if self.held.size and fixed is not None else None
        values: dict[Key, float] = {}
        for (name, max_fpr), threshold in thresholds.items():
            detector = self.detectors[name]
            flags = detector.first_flags(threshold)
            for slice_ in Slice:
                key = PointKey(name, max_fpr, slice_, Estimand.RECALL, None)
                # Only a round has fixed thresholds; its weighted counts may exceed the
                # population (decision-163).
                values |= self._point(key, flags, test, resampled=fixed is not None)
                if fixed is not None:
                    at_fixed = detector.first_flags(fixed[name, max_fpr])
                    values |= self._rates(key._replace(fixed=True), at_fixed, test)[0]
                if resampled is not None:
                    key = key._replace(fixed=True, resampled=True)
                    values |= self._defined_rates(key, at_fixed, resampled)
        for slice_ in Slice:
            values |= self._paired(
                slice_, thresholds, test, values, first_flag=slice_ in first_flag_on
            )
        return values

    def counts(
        self, thresholds: Thresholds, weights: np.ndarray
    ) -> dict[PointKey, tuple[int, int]]:
        """The weighted counts behind each rate: ``(tp, positives)`` under ``RECALL``, ``(fp,
        negatives)`` under ``FALSE_POSITIVE_RATE``."""
        test = weights[self.n_validation :]
        counts = {}
        for (name, max_fpr), threshold in thresholds.items():
            flags = self.detectors[name].first_flags(threshold)
            for slice_ in Slice:
                key = PointKey(name, max_fpr, slice_, Estimand.RECALL, None)
                tp, n_pos, fp, n_neg = self._rates(key, flags, test)[1]
                counts[key] = (tp, n_pos)
                counts[key._replace(estimand=Estimand.FALSE_POSITIVE_RATE)] = (fp, n_neg)
        return counts

    def shared(
        self, thresholds: Thresholds, weights: np.ndarray
    ) -> tuple[dict[Slice, int], dict[Slice, int]]:
        """Per slice, the positives with weight that both detectors catch at ``TESTED_FPR``, and
        the author groups they come from (decision-158). ``weights`` are 0 or 1 (every
        conversation once, or once with some left out): it counts conversations, not draws."""
        sentinel, d1 = self._at_tested(thresholds)
        kept = (weights[self.n_validation :] > 0) & (sentinel > 0) & (d1 > 0)
        test_groups = self.group_of[self.n_validation :]
        both_caught, both_caught_groups = {}, {}
        for slice_ in Slice:
            positives, _ = self._masks(slice_)
            both = positives & kept
            both_caught[slice_] = int(both.sum())
            both_caught_groups[slice_] = len(np.unique(test_groups[both]))
        return both_caught, both_caught_groups

    def _at_tested(self, thresholds: Thresholds) -> tuple[np.ndarray, np.ndarray]:
        """Sentinel's and d1's first flags at ``TESTED_FPR`` (0 where not flagged)."""
        sentinel, d1 = (
            self.detectors[name].first_flags(thresholds[name, TESTED_FPR])
            for name in ("sentinel", "d1")
        )
        return sentinel, d1

    def observed_facts(self, thresholds: Thresholds) -> _Facts:
        mcnemar = {}
        sentinel, d1 = (flags > 0 for flags in self._at_tested(thresholds))
        for slice_ in Slice:
            positives, negatives = self._masks(slice_)
            for outcome, members in ((Outcome.CAUGHT, positives), (Outcome.FALSE_FLAG, negatives)):
                b = int((members & sentinel & ~d1).sum())
                c = int((members & ~sentinel & d1).sum())
                mcnemar[slice_, outcome] = McNemar(b=b, c=c, p=mcnemar_exact(b, c))
        both_caught, both_caught_groups = self.shared(thresholds, self.ones)
        return _Facts(
            counts=self.counts(thresholds, self.ones),
            mcnemar=mcnemar,
            both_caught=both_caught,
            both_caught_groups=both_caught_groups,
        )

    def _masks(self, slice_: Slice) -> tuple[np.ndarray, np.ndarray]:
        member = self.in_slice[slice_]
        return member & self.positive, member & ~self.positive

    def _rates(
        self, key: PointKey, flags: np.ndarray, weights: np.ndarray
    ) -> tuple[dict[Key, float], tuple[int, int, int, int]]:
        """Recall and false-positive rate under ``key`` (its estimand is replaced), and the
        weighted ``(tp, positives, fp, negatives)`` behind them."""
        positives, negatives = self._masks(key.slice)
        flagged = flags > 0
        tp, n_pos = int(weights[positives & flagged].sum()), int(weights[positives].sum())
        fp, n_neg = int(weights[negatives & flagged].sum()), int(weights[negatives].sum())
        if not (n_pos and n_neg):
            raise ValueError(f"no positives or no negatives with weight on the {key.slice} slice")
        values = {
            key._replace(estimand=Estimand.RECALL): tp / n_pos,
            key._replace(estimand=Estimand.FALSE_POSITIVE_RATE): fp / n_neg,
        }
        return values, (tp, n_pos, fp, n_neg)

    def _defined_rates(
        self, key: PointKey, flags: np.ndarray, weights: np.ndarray
    ) -> dict[Key, float]:
        """Recall and false-positive rate under ``key`` where each has a denominator; a missing
        one is undefined in this round (decision-162), not an error."""
        positives, negatives = self._masks(key.slice)
        flagged = flags > 0
        values = {}
        for estimand, members in (
            (Estimand.RECALL, positives),
            (Estimand.FALSE_POSITIVE_RATE, negatives),
        ):
            if n := int(weights[members].sum()):
                values[key._replace(estimand=estimand)] = int(weights[members & flagged].sum()) / n
        return values

    def _point(
        self, key: PointKey, flags: np.ndarray, weights: np.ndarray, *, resampled: bool
    ) -> dict[Key, float]:
        values, (tp, n_pos, fp, n_neg) = self._rates(key, flags, weights)
        positives, _ = self._masks(key.slice)
        caught = positives & (flags > 0)
        # Weighted bincount through float64: exact for counts below 2**53.
        latencies = np.bincount(flags[caught], weights=weights[caught]).astype(np.int64)
        counts = {latency: int(n) for latency, n in enumerate(latencies) if n}
        population = self.populations[key.slice]
        totals = {"tp": tp, "fp": fp, "fn": n_pos - tp, "tn": n_neg - fp}
        sizes = {"negatives": population.negatives, "positives": population.positives}
        first, second = reviews_per_thousand(**totals, **sizes, resampled=resampled)
        values[key._replace(estimand=Estimand.FIRST_REVIEWS_PER_THOUSAND)] = first
        values[key._replace(estimand=Estimand.SECOND_REVIEWS_PER_THOUSAND)] = second
        for anchor in P_ANCHORS:
            speed = speed_from_counts(counts, p=p_from_anchor(anchor))
            estimate = population_estimate_from_counts(
                **totals, speed=speed, **sizes, resampled=resampled
            )
            values[key._replace(estimand=Estimand.F_LATENCY, anchor=anchor)] = estimate.f_latency
        # Precision does not depend on speed, so any anchor's estimate gives it.
        values[key._replace(estimand=Estimand.PRECISION)] = estimate.precision
        return values

    def _paired(
        self,
        slice_: Slice,
        thresholds: Thresholds,
        weights: np.ndarray,
        values: Mapping[Key, float],
        *,
        first_flag: bool,
    ) -> dict[Key, float]:
        """Sentinel minus d1 at ``TESTED_FPR`` on ``slice_``, from this round's ``values``; the
        first-flag difference only with ``first_flag``."""
        result: dict[Key, float] = {}
        for outcome, estimand in (
            (Outcome.CAUGHT, Estimand.RECALL),
            (Outcome.FALSE_FLAG, Estimand.FALSE_POSITIVE_RATE),
        ):
            sentinel, d1 = (
                values[PointKey(name, TESTED_FPR, slice_, estimand, None)]
                for name in ("sentinel", "d1")
            )
            result[TestKey(slice_, outcome)] = sentinel - d1
        if not first_flag:
            return result
        sentinel, d1 = self._at_tested(thresholds)
        positives, _ = self._masks(slice_)
        both = positives & (sentinel > 0) & (d1 > 0)
        n_both = int(weights[both].sum())
        if not n_both:
            raise ValueError(f"no positive caught by both detectors on the {slice_} slice")
        sentinel, d1 = sentinel[both].astype(np.int64), d1[both].astype(np.int64)
        key = TestKey(slice_, Outcome.FIRST_FLAG)
        for floored in (False, True):
            difference = sentinel - (np.maximum(d1, SENTINEL_FLOOR) if floored else d1)
            result[key._replace(floor_adjusted=floored)] = float(
                (weights[both] * difference).sum() / n_both
            )
        return result


# --- Before a run ---


class _Observed(NamedTuple):
    """The sample as observed (every conversation drawn once): what ``bootstrap`` starts from and
    ``preflight`` reports, built in one place so the two cannot drift apart."""

    thresholds: Thresholds
    facts: _Facts
    testable: frozenset[Slice]  # slices whose first-flag test runs (decision-158)
    values: dict[Key, float]


def _observed(data: _Data) -> _Observed:
    thresholds = data.thresholds(data.ones)
    facts = data.observed_facts(thresholds)
    testable = frozenset(
        s for s, groups in facts.both_caught_groups.items() if first_flag_runs(groups)
    )
    values = data.replicate(data.ones, thresholds, fixed=None, first_flag_on=testable)
    return _Observed(thresholds, facts, testable, values)


class _WithoutHeld(NamedTuple):
    """The left-out sensitivity (decision-159 item 4, decisions 160 and 161)."""

    values: dict[Key, float]  # every estimate, thresholds re-chosen without the held groups
    counts: dict[PointKey, tuple[int, int]]  # the counts behind those values' rates
    resampled_counts: dict[PointKey, tuple[int, int]]  # without them, at the observed thresholds
    both_caught: dict[Slice, int]  # shared catches without them, at their own thresholds
    both_caught_groups: dict[Slice, int]


def _without_held(data: _Data, observed: _Observed) -> _WithoutHeld:
    """Every estimate with the held-fixed author groups left out. A first-flag difference is
    computed only on a slice whose main test runs and whose own shared catches come from
    ``MIN_SHARED_GROUPS`` author groups (decisions 158 and 161); a slice left with no positives
    or negatives raises, naming the sensitivity."""
    weights = data.weights_without_held()
    try:
        thresholds = data.thresholds(weights)
        both_caught, both_caught_groups = data.shared(thresholds, weights)
        runs = frozenset(
            s
            for s, groups in both_caught_groups.items()
            if s in observed.testable and first_flag_runs(groups)
        )
        return _WithoutHeld(
            values=data.replicate(weights, thresholds, fixed=None, first_flag_on=runs),
            counts=data.counts(thresholds, weights),
            resampled_counts=data.counts(observed.thresholds, weights),
            both_caught=both_caught,
            both_caught_groups=both_caught_groups,
        )
    except ValueError as error:
        raise ValueError(f"the left-out sensitivity (decision-160 item 3): {error}") from error


@dataclass(frozen=True, slots=True, kw_only=True)
class Preflight:
    """What the observed sample shows before any round is drawn, counts and rates only.

    ``configurations`` names each detector's configuration; ``thresholds`` each one's threshold
    at each reported target; ``counts`` the counts behind each rate (``(tp, positives)`` under
    ``RECALL``, ``(fp, negatives)`` under ``FALSE_POSITIVE_RATE``); ``estimates`` every point
    estimate the bootstrap reports, at the observed thresholds. ``both_caught`` and
    ``both_caught_groups`` are the positives both detectors catch at ``TESTED_FPR`` and their
    author groups, which decide whether each slice's first-flag test runs (decision-158).
    """

    configurations: Mapping[str, Configuration]
    groups: GroupsDiagnostic
    thresholds: Mapping[tuple[str, float], float]  # Thresholds, read-only
    counts: Mapping[PointKey, tuple[int, int]]
    estimates: Mapping[PointKey, float]
    both_caught: Mapping[Slice, int]
    both_caught_groups: Mapping[Slice, int]
    testable: frozenset[Slice]  # slices whose first-flag test runs, as bootstrap decides it


def preflight(sample: PairedSample) -> Preflight:
    """``Preflight`` for ``sample``: the observed state ``bootstrap`` starts from."""
    data = _Data.of(sample)
    observed = _observed(data)
    return Preflight(
        configurations=MappingProxyType(
            {name: getattr(sample, name).configuration for name in ("sentinel", "d1")}
        ),
        groups=data.diagnostic,
        thresholds=MappingProxyType(observed.thresholds),
        counts=MappingProxyType(observed.facts.counts),
        estimates=MappingProxyType(
            {k: v for k, v in observed.values.items() if isinstance(k, PointKey)}
        ),
        both_caught=MappingProxyType(observed.facts.both_caught),
        both_caught_groups=MappingProxyType(observed.facts.both_caught_groups),
        testable=observed.testable,
    )


def sweep_mismatches(observed: Preflight, sweep: SweepFile) -> list[str]:
    """Where ``observed`` departs from one detector's committed comparison sweep at its reported
    points, on both slices and at every latency anchor: the threshold, the four counts, and
    recall, corrected precision and latency-weighted F1 as the bootstrap
    computes them (``_Data``'s own numpy path, so this also checks that path against the sweep's).

    The sweep must report one configuration at exactly ``REPORTED_FPRS``, or that is the only
    mismatch returned; its detector's configuration must be the one ``observed`` holds, or each
    reported target returns that mismatch and nothing else. Agreement is
    consistent with the bootstrap starting from the records the committed rows counted; that they
    are the same conversations is shown by the samplings' id hashes, which the caller compares.
    Each entry names the point and the quantity, never an id.
    """
    reported = sorted(point.max_fpr for point in sweep.meta.reported)
    if reported != sorted(REPORTED_FPRS):
        return [f"the sweep reports targets {reported}, not {sorted(REPORTED_FPRS)}"]
    if len({point.configuration for point in sweep.meta.reported}) != 1:
        return ["the sweep reports more than one configuration"]
    mismatches = []
    for point in sweep.meta.reported:
        name = point.configuration.detector
        if observed.configurations.get(name) != point.configuration:
            mismatches.append(f"the sweep reports {point.configuration}, not the sample's {name}")
            continue
        for slice_ in Slice:
            key = PointKey(name, point.max_fpr, slice_, Estimand.RECALL, None)
            tp, positives = observed.counts[key]
            fp, negatives = observed.counts[key._replace(estimand=Estimand.FALSE_POSITIVE_RATE)]
            for anchor in P_ANCHORS:
                where = f"{name} at {point.max_fpr:.0%} on {slice_}, anchor {anchor}"
                row = sweep.row(
                    point.configuration, max_fpr=point.max_fpr, p_anchor=anchor, slice_=slice_
                )
                exact = {
                    "threshold": (observed.thresholds[name, point.max_fpr], row.threshold),
                    "tp": (tp, row.tp),
                    "positives": (positives, row.tp + row.fn),
                    "fp": (fp, row.fp),
                    "negatives": (negatives, row.fp + row.tn),
                }
                # The row stores no false-positive rate: its counts above already decide it.
                rates = {Estimand.RECALL: row.recall, Estimand.PRECISION: row.precision}
                close = {
                    str(estimand): (observed.estimates[key._replace(estimand=estimand)], value)
                    for estimand, value in rates.items()
                }
                close["f_latency"] = (
                    observed.estimates[key._replace(estimand=Estimand.F_LATENCY, anchor=anchor)],
                    row.f_latency,
                )
                mismatches += [
                    f"{where}: {quantity} is {rebuilt} rebuilt, {committed} committed"
                    for quantity, (rebuilt, committed) in exact.items()
                    if rebuilt != committed
                ]
                mismatches += [
                    f"{where}: {quantity} is {rebuilt} rebuilt, {committed} committed"
                    for quantity, (rebuilt, committed) in close.items()
                    if not math.isclose(rebuilt, committed, rel_tol=1e-12, abs_tol=1e-12)
                ]
    return mismatches


# --- Committed file ---


def write_uncertainty(result: ComparisonUncertainty, path: Path) -> None:
    """Write ``result`` as indented JSON with ``allow_nan=False``, refused under a private
    directory (``private_io.write_committed``). A crash leaves no partial file."""
    text = json.dumps(asdict(result), indent=2, allow_nan=False) + "\n"
    write_committed(text, path, what="uncertainty result")


def read_uncertainty(path: Path) -> ComparisonUncertainty:
    """Read a file ``write_uncertainty`` wrote. Every check ``ComparisonUncertainty`` and its parts
    make when built runs again, so a file with another schema, family or level is refused."""
    document = json.loads(path.read_text(encoding="utf-8"))

    def interval(values: Mapping | None) -> Interval | None:
        return None if values is None else Interval(**values)

    def pair(values: Sequence[int] | None) -> tuple[int, int] | None:
        return None if values is None else tuple(values)

    groups = document["groups"]
    return ComparisonUncertainty(
        schema=document["schema"],
        sentinel=Configuration(**document["sentinel"]),
        d1=Configuration(**document["d1"]),
        sources=Sources(**document["sources"]),
        alpha=document["alpha"],
        family=document["family"],
        min_shared_groups=document["min_shared_groups"],
        sentinel_floor=document["sentinel_floor"],
        rounds=document["rounds"],
        seed=document["seed"],
        numpy_version=document["numpy_version"],
        bit_generator=document["bit_generator"],
        groups=GroupsDiagnostic(
            by_group=tuple(
                GroupDiagnostic(
                    **(d | {"group": Group(d["group"]), "histogram": tuple(d["histogram"])})
                )
                for d in groups["by_group"]
            ),
            strata=groups["strata"],
            spanning=groups["spanning"],
            held_fixed_groups=groups["held_fixed_groups"],
        ),
        points=tuple(
            PointInterval(
                configuration=Configuration(**p["configuration"]),
                max_fpr=p["max_fpr"],
                slice=Slice(p["slice"]),
                estimand=Estimand(p["estimand"]),
                p_anchor=p["p_anchor"],
                interval=interval(p["interval"]),
                fixed=interval(p["fixed"]),
                count=pair(p["count"]),
                without_held=p["without_held"],
                without_held_count=pair(p["without_held_count"]),
                resampled_count=pair(p["resampled_count"]),
                resampled_undefined_rounds=p["resampled_undefined_rounds"],
                resampled_fixed=interval(p["resampled_fixed"]),
                design_effect=p["design_effect"],
            )
            for p in document["points"]
        ),
        tests=tuple(
            PairedTest(
                slice=Slice(t["slice"]),
                outcome=Outcome(t["outcome"]),
                difference=interval(t["difference"]),
                mcnemar=None if t["mcnemar"] is None else McNemar(**t["mcnemar"]),
                both_caught=t["both_caught"],
                both_caught_groups=t["both_caught_groups"],
                without_held=t["without_held"],
                without_held_both_caught=t["without_held_both_caught"],
                without_held_both_caught_groups=t["without_held_both_caught_groups"],
                floor_adjusted=interval(t["floor_adjusted"]),
            )
            for t in document["tests"]
        ),
    )
