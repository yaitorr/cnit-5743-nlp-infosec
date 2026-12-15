"""The d1 alert rule as code: one score per prefix from d1's answers (TASK-13 Track B).

docs/alert-rule.md is the rule in words, and decision-113 states it for question-set version 4,
with decision-154's one revision (q14 at 1.19).
This module is the only place it lives in code (decision-117): ``AlertRule`` holds the weights keyed
by question id, the two overlapping pairs that count once, the age question and the discount ``c``.

    score = sum over terms t of  w_t * p_t * g,      g = c + (1 - c) * p_age

Each question is one term, except a pair, which is one term at the larger of its two answers.
``MAIN`` is the reported rule; ``Q02_PROMOTED``, ``NO_BOOSTER`` and ``Q08_RAISED`` are the three
ablations (decision-66, decision-83), each a copy of ``MAIN`` with one value changed
(``with_weight``, or ``replace`` for ``c``). Each gets its own thresholds; none changes ``MAIN``.

The freeze (decision-117): a rule's ``fingerprint`` is a SHA-256 of its canonical form and of
``FORMULA_VERSION``, recorded in every output. A test pins ``MAIN``'s fingerprint, ``ANSWER_NOISE``,
and golden scores of fixed rows, so an edit to the parameters or to the formula after the freeze
fails the suite; the test-read gate (``grooming_eval.d1_results``) refuses a rule whose
fingerprint is not the frozen one.

Inputs are rows of P(yes) in a run's question order (``D1Record.p_yes[n - 1]``, columns named by
the run's ``question_ids``, any permutation of version 4's) or d1's ``Answers`` mapping
(``combine``, for ``D1Detector``). Nothing here reads chat text.
"""

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Final

from grooming_eval.detectors.d1 import Answers
from grooming_eval.evaluation import TOKEN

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
        if not TOKEN.fullmatch(self.name):
            raise ValueError(f"name {self.name!r} is not a sweep token")
        if self.age not in QUESTION_IDS:
            raise ValueError(f"age question {self.age!r} is not a version-4 question")
        if not 0.0 <= self.c <= 1.0:  # False for NaN too
            raise ValueError(f"c must be in [0, 1], not {self.c!r}")
        ids = [q for q, _ in self.weights]
        if twice := sorted({q for q in ids if ids.count(q) > 1}):
            raise ValueError(f"weights name {', '.join(twice)} more than once")
        expected = set(QUESTION_IDS) - {self.age}
        missing, extra = sorted(expected - set(ids)), sorted(set(ids) - expected)
        if missing or extra:
            raise ValueError(
                f"with age question {self.age}, weights must name every other version-4"
                f" question: missing {', '.join(missing) or 'none'},"
                f" not weighted {', '.join(extra) or 'none'}"
            )
        weights = tuple(sorted((q, float(w)) for q, w in self.weights))
        for q, w in weights:
            if not (math.isfinite(w) and w >= 0.0):
                raise ValueError(f"{q}'s weight must be finite and >= 0, not {w!r}")
        pairs = tuple(sorted(tuple(sorted(pair)) for pair in self.pairs))
        by_id = dict(weights)
        seen: set[str] = set()
        for a, b in pairs:
            if a == b:
                raise ValueError(f"pair ({a}, {b}) names {a} twice")
            for q in (a, b):
                if q not in by_id:
                    raise ValueError(f"pair ({a}, {b}) names {q}, not a weighted question")
                if q in seen:
                    raise ValueError(f"{q} is in more than one pair")
                seen.add(q)
            if by_id[a] != by_id[b]:
                raise ValueError(f"pair ({a}, {b}) has unequal weights {by_id[a]} and {by_id[b]}")
        # frozen: normalise through object.__setattr__, the documented way in __post_init__
        object.__setattr__(self, "weights", weights)
        object.__setattr__(self, "pairs", pairs)
        object.__setattr__(self, "c", float(self.c))

    def weight(self, question: str) -> float:
        """``question``'s weight. Raises ``KeyError`` for the age question or an unknown id."""
        return dict(self.weights)[question]

    def with_weight(self, name: str, question: str, weight: float) -> "AlertRule":
        """A copy renamed ``name`` with one question's weight changed (an ablation)."""
        self.weight(question)  # KeyError for a question the rule does not weight
        weights = tuple((q, weight if q == question else w) for q, w in self.weights)
        return replace(self, name=name, weights=weights)

    def _term_weights(self) -> dict[str, float]:
        """Each term's weight by key: a pair's second member is not a term of its own."""
        second = {b for _, b in self.pairs}
        return {q: w for q, w in self.weights if q not in second}

    def fingerprint(self) -> str:
        """SHA-256 hex of the UTF-8 of ``json.dumps(..., sort_keys=True, separators=(",", ":"))``
        over ``{"name", "weights": [[id, float]...], "pairs": [[a, b]...], "age", "c",
        "question_set_version", "formula_version"}``, after normalising (sorted, floats). The same
        rule gives the same fingerprint on any machine."""
        canonical = {
            "name": self.name,
            "weights": [list(item) for item in self.weights],
            "pairs": [list(pair) for pair in self.pairs],
            "age": self.age,
            "c": self.c,
            "question_set_version": QUESTION_SET_VERSION,
            "formula_version": FORMULA_VERSION,
        }
        text = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def sensitivity(self) -> float:
        """The most the score can move when every answer moves by 1: the sum of the term weights
        (a pair counted once) times ``1 + (1 - c)``, since the age answer can move every term by
        up to ``(1 - c)`` of its weight. ``MAIN``: 4.89 x 1.4 = 6.846 (decision-120 with
        decision-154's q14)."""
        return math.fsum(self._term_weights().values()) * (1.0 + (1.0 - self.c))

    def near_tolerance(self) -> float:
        """``ANSWER_NOISE * sensitivity()``: the sweep's near tolerance, in this rule's score
        units (decision-81, decision-120). An overestimate: it assumes every answer moves the
        same way at once."""
        return ANSWER_NOISE * self.sensitivity()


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
        ("q14", 1.19),
        ("q15", 0.3),
    ),
    pairs=(("q03", "q11"), ("q05", "q10")),
    age="q01",
    c=0.6,
)
"""decision-113's rule with decision-154's one revision: q06, q09 at 1.0, q14 at 1.19; q03, q04,
q05, q07, q10, q11, q15 at 0.3 (pairs q03/q11 and q05/q10); q08, q12 at 0.1; q02, q13 at 0; q01
the booster; c = 0.6."""

# The ablations: MAIN with one value changed each (decision-66, decision-83, decision-117).
Q02_PROMOTED: Final = MAIN.with_weight("q02-promoted", "q02", 0.3)
NO_BOOSTER: Final = replace(MAIN, name="no-booster", c=1.0)
Q08_RAISED: Final = MAIN.with_weight("q08-raised", "q08", 0.3)
RULES: Final = (MAIN, Q02_PROMOTED, NO_BOOSTER, Q08_RAISED)
"""MAIN first, then the ablations: one sweep configuration each."""


def contributions(
    rule: AlertRule, row: Sequence[float], question_ids: Sequence[str]
) -> Contributions:
    """One prefix's score from a row of P(yes) whose columns ``question_ids`` names, split into
    terms. Raises ``ValueError`` if ``question_ids`` is not a permutation of ``QUESTION_IDS`` or
    ``row`` has another length. Values are trusted to be in [0, 1]: the runner checked them."""
    if len(question_ids) != len(set(question_ids)) or set(question_ids) != set(QUESTION_IDS):
        raise ValueError("the columns are not a permutation of version 4's question ids")
    if len(row) != len(question_ids):
        raise ValueError(f"a row of {len(row)} answers for {len(question_ids)} questions")
    p = dict(zip(question_ids, map(float, row), strict=True))
    p_age = p[rule.age]
    g = rule.c + (1.0 - rule.c) * p_age
    partner = {a: b for a, b in rule.pairs}
    terms = []
    for key, weight in rule._term_weights().items():
        credited, overlaps = key, partner.get(key)
        if overlaps is not None and p[overlaps] > p[key]:  # a tie stays with the lower id
            credited, overlaps = overlaps, key
        answer = p[credited]
        terms.append(
            Term(
                key=key,
                credited=credited,
                overlaps=overlaps,
                weight=weight,
                p=answer,
                contribution=weight * answer * g,
                age_part=weight * answer * (1.0 - rule.c) * p_age,
            )
        )
    return Contributions(
        score=math.fsum(t.contribution for t in terms), p_age=p_age, g=g, terms=tuple(terms)
    )


def score(rule: AlertRule, row: Sequence[float], question_ids: Sequence[str]) -> float:
    """``contributions(rule, row, question_ids).score``."""
    return contributions(rule, row, question_ids).score


def combine(rule: AlertRule) -> Callable[[Answers], float]:
    """The rule as ``D1Detector``'s ``combine``: answers keyed by question id, P(yes) under
    ``"noul"``. The function raises ``ValueError`` if the answers' ids are not version 4's."""

    def combined(answers: Answers) -> float:
        ids = tuple(answers)
        return score(rule, [float(answers[q]["noul"]) for q in ids], ids)

    return combined
