"""From d1's saved answers to the numbers TASK-13 reports (Track B, decisions 113 and 117-121).

- ``scored_conversations``: a run's scored records under one rule, as the harness's
  ``ScoredConversation``, ready for ``evaluation.selection_negatives``, ``threshold_at_fpr`` and the
  sweep. Unreadable and failed records are left out (decisions 110 and 111); ``left_out``
  counts them by group. Their ids, for TASK-39's sampling fractions, come from
  ``d1_results.left_out_ids`` (decision-129).
- ``alert_alone_check``: can one explicit signal alert on its own? docs/alert-rule.md's check on
  the realized validation negatives only, with decision-119's trigger and near-miss rule.
- ``age_share``: how often q01 (age evidence) answers yes, by group (decision-121), for TASK-30.
- ``sweep_inputs``: one ``SweepInput`` per rule, with decision-120's near tolerance; the caller
  passes TASK-39's evaluation set, subset grid and sampling to ``sweep_all`` (decisions 114, 115).
- ``first_flags`` and ``record_contributions``: per-conversation output for TASK-28 and TASK-17,
  which the caller keeps under ``results/private/``.

Everything else returned is counts, rates, medians or thresholds. Nothing here reads chat text.
"""

import statistics
from bisect import bisect_right
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Final

from grooming_eval import questions
from grooming_eval.alert_rule import AlertRule, Contributions, contributions, score
from grooming_eval.d1_run import D1Record, Status
from grooming_eval.data import Split
from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import HIGHEST_SCORE, Configuration, SweepInput, selection_negatives
from grooming_eval.harness import ScoredConversation, first_flag
from grooming_eval.metrics import threshold_at_fpr

CHECK_P: Final = 0.9  # the explicit answer the check sets (docs/alert-rule.md)
CHECK_FPRS: Final = (0.01, 0.025, 0.05, 0.10)  # decision-54
TRIGGER_FPRS: Final = (0.025, 0.05, 0.10)  # a miss at these triggers the revision (decision-119)
AGE_YES: Final = 0.5  # q01 answers yes at or above this P(yes) (decision-121)
HIGH: Final = 0.9  # the explicit-answer level whose share on negatives is reported (decision-119)
DECILE_EDGES: Final = tuple(i / 10 for i in range(1, 10))
"""age_share's bin edges, compared directly: int(p * 10) would put 0.8999999999999999 at 0.9."""


def explicit_questions() -> tuple[str, ...]:
    """The alert-driving questions, from the question set's roles (q06, q09, q14 in version 4),
    so the check cannot drift from the taxonomy (decision-26)."""
    return tuple(q.id for q in questions.load().questions if q.role == "alert-driving")


def prefix_scores(
    rule: AlertRule, record: D1Record, question_ids: Sequence[str]
) -> tuple[float, ...]:
    """The rule's score after each message of a scored record. Raises ``ValueError`` on a record
    that is not scored."""
    return tuple(c.score for c in record_contributions(rule, record, question_ids))


def record_contributions(
    rule: AlertRule, record: D1Record, question_ids: Sequence[str]
) -> tuple[Contributions, ...]:
    """``alert_rule.contributions`` for every prefix of a scored record (TASK-17, TASK-25 AC #6).
    Per-conversation output: ``results/private/`` only."""
    if record.status is not Status.SCORED:
        raise ValueError(f"a {record.status} record has no answers to score")
    return tuple(contributions(rule, row, question_ids) for row in record.p_yes)


def left_out(records: Iterable[D1Record]) -> dict[tuple[str, str], int]:
    """(group, status) -> count of the records that are not scored: the numbers reported beside
    every result."""
    return dict(Counter((r.group, str(r.status)) for r in records if r.status is not Status.SCORED))


def scored_conversations(
    records: Iterable[D1Record], rule: AlertRule, question_ids: Sequence[str]
) -> list[ScoredConversation]:
    """Each scored record as a ``ScoredConversation`` under ``rule``, in input order; unreadable
    and failed records are skipped."""
    return [
        ScoredConversation(
            id=r.id,
            split=r.split,
            label=r.label,
            has_multiple_authors=r.has_multiple_authors,
            scores=prefix_scores(rule, r, question_ids),
        )
        for r in records
        if r.status is Status.SCORED
    ]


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
    return [
        FirstFlag(
            id=r.id,
            group=r.group,
            label=r.label,
            first_flag=first_flag(prefix_scores(rule, r, question_ids), threshold),
            first_suspicious=r.first_suspicious,
        )
        for r in records
        if r.status is Status.SCORED
    ]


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
    ``near_tolerance`` is the rule's (decision-120). ``n_negatives`` counts the scored negatives
    the thresholds are chosen on; ``n_no_messages`` of them have no non-empty message, so no last
    prefix: they are left out of the medians and high shares and counted here, and stay in the
    thresholds' negatives as never flagged, as in the sweep (decision-150).
    Aggregates only: safe to commit.
    """

    rule: str
    rule_fingerprint: str
    n_negatives: int
    n_left_out: int
    n_no_messages: int
    medians: tuple[tuple[str, float], ...]
    thresholds: tuple[tuple[float, float], ...]
    near_tolerance: float
    cells: tuple[CheckCell, ...] = field(repr=False)
    high_shares: tuple[HighShare, ...]

    @property
    def revision_needed(self) -> bool:
        """Whether any cell at a ``TRIGGER_FPRS`` rate is not a pass (decision-119)."""
        return any(c.outcome is not Outcome.PASS and c.max_fpr in TRIGGER_FPRS for c in self.cells)

    def to_json(self) -> dict:
        """A JSON-ready dict for ``results/d1_alert_alone_check.json``: every field by name, with
        ``medians`` as ``[{"question", "median"}]``, ``thresholds`` as ``[{"max_fpr",
        "threshold"}]``, ``cells`` as ``[{"question", "max_fpr", "age", "score", "threshold",
        "outcome"}]`` (enum values as strings), ``high_shares`` likewise, and
        ``revision_needed``."""
        return {
            "rule": self.rule,
            "rule_fingerprint": self.rule_fingerprint,
            "n_negatives": self.n_negatives,
            "n_left_out": self.n_left_out,
            "n_no_messages": self.n_no_messages,
            "medians": [{"question": q, "median": m} for q, m in self.medians],
            "thresholds": [{"max_fpr": f, "threshold": t} for f, t in self.thresholds],
            "near_tolerance": self.near_tolerance,
            "cells": [
                asdict(c) | {"age": str(c.age), "outcome": str(c.outcome)} for c in self.cells
            ],
            "high_shares": [asdict(h) for h in self.high_shares],
            "revision_needed": self.revision_needed,
        }


def alert_alone_check(
    rule: AlertRule, negatives: Sequence[D1Record], question_ids: Sequence[str]
) -> AloneCheck:
    """Run the check on the realized validation negatives (``d1_results.validation_records``
    gives them, after checking they are the start of the order).

    Unreadable and failed records are left out and counted; so are scored ones with no message,
    from the medians and high shares only. For each ``explicit_questions()``
    question: the medians with that question set to ``CHECK_P``, scored with the median age answer
    (``rule.age``) and with ``p_age = 1``, against the threshold at each ``CHECK_FPRS`` rate.
    Raises ``ValueError`` on a record that is not a validation negative, or if no scored negative
    is left.
    """
    for r in negatives:
        if r.group != Group.VALIDATION_NEGATIVES or r.split is not Split.VALIDATION or r.label:
            raise ValueError("the check runs on validation negatives only")
    scored = [r for r in negatives if r.status is Status.SCORED]
    answered = [r for r in scored if r.p_yes]
    if not answered:
        raise ValueError("no scored validation negative with a message is left for the check")
    column = {q: j for j, q in enumerate(question_ids)}
    medians = {q: statistics.median(r.p_yes[-1][column[q]] for r in answered) for q in question_ids}
    selection = selection_negatives(scored_conversations(scored, rule, question_ids))
    thresholds = {f: threshold_at_fpr(selection, f).threshold for f in CHECK_FPRS}
    tolerance = rule.near_tolerance()
    explicit = explicit_questions()
    cells = []
    for question in explicit:
        for age in AgeCase:
            answers = medians | {question: CHECK_P}
            if age is AgeCase.CERTAIN:
                answers[rule.age] = 1.0
            check_score = score(rule, [answers[q] for q in question_ids], question_ids)
            cells.extend(
                CheckCell(
                    question=question,
                    max_fpr=max_fpr,
                    age=age,
                    score=check_score,
                    threshold=threshold,
                    outcome=_outcome(check_score, threshold, tolerance),
                )
                for max_fpr, threshold in thresholds.items()
            )
    high_shares = tuple(
        HighShare(
            question=q,
            n_high=sum(any(row[column[q]] >= HIGH for row in r.p_yes) for r in answered),
            n_negatives=len(answered),
        )
        for q in explicit
    )
    return AloneCheck(
        rule=rule.name,
        rule_fingerprint=rule.fingerprint(),
        n_negatives=len(scored),
        n_left_out=len(negatives) - len(scored),
        n_no_messages=len(scored) - len(answered),
        medians=tuple(medians.items()),
        thresholds=tuple(thresholds.items()),
        near_tolerance=tolerance,
        cells=tuple(cells),
        high_shares=high_shares,
    )


def _outcome(check_score: float, threshold: float, tolerance: float) -> Outcome:
    """decision-119: a check score below the threshold by no more than the tolerance is near."""
    if check_score >= threshold:
        return Outcome.PASS
    return Outcome.NEAR if threshold - check_score <= tolerance else Outcome.MISS


@dataclass(frozen=True, slots=True, kw_only=True)
class AgeShare:
    """The age question's yes-share in one group (decision-121): ``n_yes`` of ``n_scored``
    conversations had P(yes) >= 0.5 at their last prefix up to message 50; ``deciles[i]`` counts
    last-prefix P(yes) in [i/10, (i+1)/10), the last bin closed at 1. ``n_no_messages`` scored
    conversations have no non-empty message, so no last prefix: counted, and not in ``n_scored``."""

    group: str
    n_yes: int
    n_scored: int
    n_no_messages: int
    deciles: tuple[int, ...]


def age_share(
    records: Iterable[D1Record], rule: AlertRule, question_ids: Sequence[str]
) -> tuple[AgeShare, ...]:
    """One ``AgeShare`` per group present, counting scored records only (a group whose records are
    all unreadable or failed shows ``n_scored`` 0), for ``rule.age``."""
    column = list(question_ids).index(rule.age)
    last: dict[str, list[float]] = {}  # group -> last-prefix P(yes), groups in order of first sight
    no_messages: Counter[str] = Counter()
    for r in records:
        values = last.setdefault(r.group, [])  # a group with nothing scored still shows, at 0
        if r.status is Status.SCORED and r.p_yes:
            values.append(r.p_yes[-1][column])
        elif r.status is Status.SCORED:
            no_messages[r.group] += 1
    shares = []
    for group, values in last.items():
        deciles = Counter(min(bisect_right(DECILE_EDGES, p), 9) for p in values)  # 1.0: last bin
        shares.append(
            AgeShare(
                group=group,
                n_yes=sum(p >= AGE_YES for p in values),
                n_scored=len(values),
                n_no_messages=no_messages[group],
                deciles=tuple(deciles[i] for i in range(10)),
            )
        )
    return tuple(shares)


def sweep_inputs(
    validation: Sequence[D1Record],
    test: Sequence[D1Record],
    rules: Iterable[AlertRule],
    question_ids: Sequence[str],
) -> Iterator[SweepInput]:
    """One ``SweepInput`` per rule, lazily: configuration ``d1`` / ``rule.name`` / ``max``,
    the scored records under the rule, near rule ``HIGHEST_SCORE`` at ``rule.near_tolerance()``
    (decisions 117 and 120)."""
    for rule in rules:
        yield SweepInput(
            configuration=Configuration(detector="d1", score=rule.name, aggregator="max"),
            validation=scored_conversations(validation, rule, question_ids),
            test=scored_conversations(test, rule, question_ids),
            near_tolerance=rule.near_tolerance(),
            near=HIGHEST_SCORE,
        )
