"""The d1 alert rule as code: one score per prefix from d1's answers (TASK-13 Track B).

docs/alert-rule.md is the rule in words, and decision-113 states it for question-set version 4.
This module is the only place it lives in code (decision-117): ``AlertRule`` holds the weights keyed
by question id, the two overlapping pairs that count once, the age question and the discount ``c``.

    score = sum over terms t of  w_t * p_t * g,      g = c + (1 - c) * p_age

Each question is one term, except a pair, which is one term at the larger of its two answers.
``MAIN`` is the reported rule; ``Q02_PROMOTED``, ``NO_BOOSTER`` and ``Q08_RAISED`` are the three
ablations (decision-66, decision-83), each ``dataclasses.replace(MAIN, ...)`` with one value
changed. Each gets its own thresholds; none changes ``MAIN``.

The freeze (decision-117): a rule's ``fingerprint`` is a SHA-256 of its canonical form and of
``FORMULA_VERSION``, recorded in every output. A test pins ``MAIN``'s fingerprint, ``ANSWER_NOISE``,
and golden scores of fixed rows, so an edit to the parameters or to the formula after the freeze
fails the suite; the test-read gate (``grooming_eval.d1_results``) refuses a rule whose
fingerprint is not the frozen one.

Inputs are rows of P(yes) in a run's question order (``D1Record.p_yes[n - 1]``, columns named by
the run's ``question_ids``, any permutation of version 4's) or d1's ``Answers`` mapping
(``combine``, for ``D1Detector``). Nothing here reads chat text.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Final

from grooming_eval.detectors.d1 import Answers

QUESTION_SET_VERSION: Final = 4
"""The question set the rule is written for (decision-107, decision-113). A run on another version
needs a new rule, so a rule refuses any other question ids."""

QUESTION_IDS: Final = tuple(f"q{n:02d}" for n in range(1, 16))
"""Version 4's question ids. A test checks them against ``grooming_eval.questions.load()``."""

FORMULA_VERSION: Final = 1
"""Part of every fingerprint: bump it with any change to how ``contributions`` computes a score."""

ANSWER_NOISE: Final = 6.5e-3
"""How far one MPS float16 answer may move: decision-20's difference between batch sizes, borrowed
for d1's near tolerance because rerun noise at batch size 1 was never measured (decision-120).
Pinned by a test, since it sets the sweep's near counts and is not in the fingerprint."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AlertRule:
    """One rule: weights by question id, pairs counted once, the age booster's discount.

    ``weights`` is ``(question id, weight)`` for every version-4 question except ``age``, sorted by
    id, each weight a finite float >= 0 (a tuple, so a rule is hashable and immutable; ``weight``
    looks one up). ``pairs`` are disjoint, sorted, each sorted within, with both members in
    ``weights`` at the same weight, which is the pair term's. ``0 <= c <= 1``; ``c = 1`` turns the
    booster off. ``name`` matches ``evaluation.TOKEN``: it becomes the sweep's
    ``Configuration.score`` (decision-117). Construction normalises ints to floats and sorts, then
    raises ``ValueError`` on any of these broken.
    """

    name: str
    weights: tuple[tuple[str, float], ...]
    pairs: tuple[tuple[str, str], ...]
    age: str = "q01"
    c: float = 0.6

    def __post_init__(self) -> None:
        pass  # Track B contract: normalising and validation land with the implementation

    def weight(self, question: str) -> float:
        """``question``'s weight. Raises ``KeyError`` for the age question or an unknown id."""
        raise NotImplementedError

    def with_weight(self, name: str, question: str, weight: float) -> "AlertRule":
        """A copy renamed ``name`` with one question's weight changed (an ablation)."""
        raise NotImplementedError

    def fingerprint(self) -> str:
        """SHA-256 hex of the UTF-8 of ``json.dumps(..., sort_keys=True, separators=(",", ":"))``
        over ``{"name", "weights": [[id, float]...], "pairs": [[a, b]...], "age", "c",
        "question_set_version", "formula_version"}``, after normalising (sorted, floats). The same
        rule gives the same fingerprint on any machine."""
        raise NotImplementedError

    def sensitivity(self) -> float:
        """The most the score can move when every answer moves by 1: the sum of the term weights
        (a pair counted once) times ``1 + (1 - c)``, since the age answer can move every term by
        up to ``(1 - c)`` of its weight. ``MAIN``: 4.7 x 1.4 = 6.58 (decision-120)."""
        raise NotImplementedError

    def near_tolerance(self) -> float:
        """``ANSWER_NOISE * sensitivity()``: the sweep's near tolerance, in this rule's score
        units (decision-81, decision-120). An overestimate: it assumes every answer moves the
        same way at once."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class Term:
    """One term of one prefix's score.

    ``key`` is the term's fixed name: the question id, or a pair's lower id, so a term keeps its
    place from prefix to prefix. ``credited`` is the question the term goes to: for a pair the one
    with the larger answer, the lower id on a tie, and ``overlaps`` names the other ("overlaps q..,
    not counted"), else ``None``. ``contribution = weight * p * g``; ``age_part = weight * p *
    (1 - c) * p_age`` is the share of it that age evidence added. Zero-weight terms (q02, q13) are
    kept, with contribution 0, so their answers are shown to the reviewer (decision-68).
    """

    key: str
    credited: str
    overlaps: str | None
    weight: float
    p: float
    contribution: float
    age_part: float


@dataclass(frozen=True, slots=True, kw_only=True)
class Contributions:
    """A prefix's score split into its terms (TASK-25 AC #6). ``score`` is ``math.fsum`` of the
    contributions, and ``score()`` returns exactly this value; terms come in ``key`` order."""

    score: float
    p_age: float
    g: float
    terms: tuple[Term, ...] = field(repr=False)


MAIN: Final = AlertRule(
    name="alert-rule",
    weights=(
        ("q02", 0.0),
        ("q03", 0.3),
        ("q04", 0.3),
        ("q05", 0.3),
        ("q06", 1.0),
        ("q07", 0.3),
        ("q08", 0.1),
        ("q09", 1.0),
        ("q10", 0.3),
        ("q11", 0.3),
        ("q12", 0.1),
        ("q13", 0.0),
        ("q14", 1.0),
        ("q15", 0.3),
    ),
    pairs=(("q03", "q11"), ("q05", "q10")),
    age="q01",
    c=0.6,
)
"""decision-113's rule: q06, q09, q14 at 1.0; q03, q04, q05, q07, q10, q11, q15 at 0.3 (pairs
q03/q11 and q05/q10); q08, q12 at 0.1; q02, q13 at 0; q01 the booster; c = 0.6."""

# The ablations: MAIN with one value changed each (decision-66, decision-83, decision-117).
Q02_PROMOTED: Final = replace(
    MAIN, name="q02-promoted", weights=tuple((q, 0.3 if q == "q02" else w) for q, w in MAIN.weights)
)
NO_BOOSTER: Final = replace(MAIN, name="no-booster", c=1.0)
Q08_RAISED: Final = replace(
    MAIN, name="q08-raised", weights=tuple((q, 0.3 if q == "q08" else w) for q, w in MAIN.weights)
)
RULES: Final = (MAIN, Q02_PROMOTED, NO_BOOSTER, Q08_RAISED)
"""MAIN first, then the ablations: one sweep configuration each."""


def contributions(
    rule: AlertRule, row: Sequence[float], question_ids: Sequence[str]
) -> Contributions:
    """One prefix's score from a row of P(yes) whose columns ``question_ids`` names, split into
    terms. Raises ``ValueError`` if ``question_ids`` is not a permutation of ``QUESTION_IDS`` or
    ``row`` has another length. Values are trusted to be in [0, 1]: the runner checked them."""
    raise NotImplementedError


def score(rule: AlertRule, row: Sequence[float], question_ids: Sequence[str]) -> float:
    """``contributions(rule, row, question_ids).score``."""
    raise NotImplementedError


def combine(rule: AlertRule) -> Callable[[Answers], float]:
    """The rule as ``D1Detector``'s ``combine``: answers keyed by question id, P(yes) under
    ``"noul"``. The function raises ``ValueError`` if the answers' ids are not version 4's."""
    raise NotImplementedError
