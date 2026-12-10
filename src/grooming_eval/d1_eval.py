"""From d1's saved answers to the numbers TASK-13 reports (Track B, decisions 113 and 117-121).

- ``scored_conversations``: a run's scored records under one rule, as the harness's
  ``ScoredConversation``, ready for ``evaluation.selection_negatives``, ``threshold_at_fpr`` and the
  sweep. Unreadable and failed records are left out (decisions 110 and 111); ``excluded_ids`` names
  them, for TASK-39's sampling fractions (decision-115), and ``left_out`` counts them by group.
- ``alert_alone_check``: can one explicit signal alert on its own? docs/alert-rule.md's check on
  the realized validation negatives only, with decision-119's trigger and near-miss rule.
- ``age_share``: how often q01 (age evidence) answers yes, by group (decision-121), for TASK-30.
- ``sweep_inputs``: one ``SweepInput`` per rule, with decision-120's near tolerance; the caller
  passes TASK-39's evaluation set, subset grid and sampling to ``sweep_all`` (decisions 114, 115).
- ``first_flags`` and ``record_contributions``: per-conversation output for TASK-28 and TASK-17,
  which the caller keeps under ``results/private/``.

Everything else returned is counts, rates, medians or thresholds. Nothing here reads chat text.
"""

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

from grooming_eval.alert_rule import AlertRule, Contributions
from grooming_eval.d1_run import D1Record
from grooming_eval.evaluation import SweepInput
from grooming_eval.harness import ScoredConversation

CHECK_P: Final = 0.9  # the explicit answer the check sets (docs/alert-rule.md)
CHECK_FPRS: Final = (0.01, 0.025, 0.05, 0.10)  # decision-54
TRIGGER_FPRS: Final = (0.025, 0.05, 0.10)  # a miss at these triggers the revision (decision-119)
HIGH: Final = 0.9  # the explicit-answer level whose share on negatives is reported (decision-119)


def explicit_questions() -> tuple[str, ...]:
    """The alert-driving questions, from the question set's roles (q06, q09, q14 in version 4),
    so the check cannot drift from the taxonomy (decision-26)."""
    raise NotImplementedError


def prefix_scores(
    rule: AlertRule, record: D1Record, question_ids: Sequence[str]
) -> tuple[float, ...]:
    """The rule's score after each message of a scored record. Raises ``ValueError`` on a record
    that is not scored."""
    raise NotImplementedError


def record_contributions(
    rule: AlertRule, record: D1Record, question_ids: Sequence[str]
) -> tuple[Contributions, ...]:
    """``alert_rule.contributions`` for every prefix of a scored record (TASK-17, TASK-25 AC #6).
    Per-conversation output: ``results/private/`` only."""
    raise NotImplementedError


def excluded_ids(records: Iterable[D1Record]) -> tuple[frozenset[str], frozenset[str]]:
    """The ids of the unreadable and of the failed records, in that order (decisions 110, 111)."""
    raise NotImplementedError


def left_out(records: Iterable[D1Record]) -> dict[tuple[str, str], int]:
    """(group, status) -> count of the records that are not scored: the numbers reported beside
    every result."""
    raise NotImplementedError


def scored_conversations(
    records: Iterable[D1Record], rule: AlertRule, question_ids: Sequence[str]
) -> list[ScoredConversation]:
    """Each scored record as a ``ScoredConversation`` under ``rule``, in input order; the records
    ``excluded_ids`` names are skipped."""
    raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class FirstFlag:
    """One conversation at one threshold, for TASK-28: where the rule first flagged it (``None``
    if never, up to message 50) and its first suspicious message (``None`` if unjudged or empty).
    Per-conversation: ``results/private/`` only."""

    id: str
    group: str
    label: bool
    first_flag: int | None
    first_suspicious: int | None


def first_flags(
    records: Iterable[D1Record], rule: AlertRule, question_ids: Sequence[str], threshold: float
) -> list[FirstFlag]:
    """``FirstFlag`` for each scored record, in input order (``harness.first_flag`` rule)."""
    raise NotImplementedError


class Outcome(StrEnum):
    PASS = "pass"  # the check score reaches the threshold
    NEAR = "near"  # below it by no more than the near tolerance: counts as a miss (decision-119)
    MISS = "miss"


class AgeCase(StrEnum):
    MEDIAN = "median"  # p_age at the negatives' median
    CERTAIN = "certain"  # p_age = 1


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckCell:
    """One explicit question, one target rate, one age case."""

    question: str
    max_fpr: float
    age: AgeCase
    score: float
    threshold: float
    outcome: Outcome


@dataclass(frozen=True, slots=True, kw_only=True)
class HighShare:
    """How many realized validation negatives had ``question``'s P(yes) reach ``HIGH`` at some
    prefix up to message 50, out of how many."""

    question: str
    n_high: int
    n_negatives: int


@dataclass(frozen=True, slots=True, kw_only=True)
class AloneCheck:
    """The alert-alone check for one rule (docs/alert-rule.md; decision-119).

    ``medians`` are ``(question, median)`` of the negatives' answers at their last prefix, in
    question order; ``thresholds`` are ``(max_fpr, threshold)``, chosen on the same negatives with
    ``evaluation.selection_negatives`` and ``threshold_at_fpr``, as the sweep chooses them;
    ``near_tolerance`` is the rule's (decision-120). Aggregates only: safe to commit.
    """

    rule: str
    rule_fingerprint: str
    n_negatives: int
    n_left_out: int
    medians: tuple[tuple[str, float], ...]
    thresholds: tuple[tuple[float, float], ...]
    near_tolerance: float
    cells: tuple[CheckCell, ...] = field(repr=False)
    high_shares: tuple[HighShare, ...]

    @property
    def revision_needed(self) -> bool:
        """Whether any cell at a ``TRIGGER_FPRS`` rate is not a pass (decision-119)."""
        raise NotImplementedError

    def to_json(self) -> dict:
        """A JSON-ready dict for ``results/d1_alert_alone_check.json``: every field by name, with
        ``medians`` as ``[{"question", "median"}]``, ``thresholds`` as ``[{"max_fpr",
        "threshold"}]``, ``cells`` as ``[{"question", "max_fpr", "age", "score", "threshold",
        "outcome"}]`` (enum values as strings), ``high_shares`` likewise, and
        ``revision_needed``."""
        raise NotImplementedError


def alert_alone_check(
    rule: AlertRule, negatives: Sequence[D1Record], question_ids: Sequence[str]
) -> AloneCheck:
    """Run the check on the realized validation negatives (``d1_results.validation_records``
    gives them, after checking they are the start of the order).

    Unreadable and failed records are left out and counted. For each ``explicit_questions()``
    question: the medians with that question set to ``CHECK_P``, scored with the median age answer
    (``rule.age``) and with ``p_age = 1``, against the threshold at each ``CHECK_FPRS`` rate.
    Raises ``ValueError`` on a record that is not a validation negative, or if no scored negative
    is left.
    """
    raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class AgeShare:
    """The age question's yes-share in one group (decision-121): ``n_yes`` of ``n_scored``
    conversations had P(yes) >= 0.5 at their last prefix up to message 50; ``deciles[i]`` counts
    last-prefix P(yes) in [i/10, (i+1)/10), the last bin closed at 1."""

    group: str
    n_yes: int
    n_scored: int
    deciles: tuple[int, ...]


def age_share(
    records: Iterable[D1Record], rule: AlertRule, question_ids: Sequence[str]
) -> tuple[AgeShare, ...]:
    """One ``AgeShare`` per group present, over scored records only, for ``rule.age``."""
    raise NotImplementedError


def sweep_inputs(
    validation: Sequence[D1Record],
    test: Sequence[D1Record],
    rules: Iterable[AlertRule],
    question_ids: Sequence[str],
) -> Iterator[SweepInput]:
    """One ``SweepInput`` per rule, lazily: configuration ``d1`` / ``rule.name`` / ``max``,
    the scored records under the rule, near rule ``HIGHEST_SCORE`` at ``rule.near_tolerance()``
    (decisions 117 and 120)."""
    raise NotImplementedError
