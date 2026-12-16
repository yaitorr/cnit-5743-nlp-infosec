"""Numbers as the results page shows them: a rate with its count, its 95% interval and whether it
rests on too few conversations to read (TASK-11 AC #7), and what a detection curve says about
timing. Every detector's section uses these, so every detector's reads the same way.

Everything here works from committed aggregates (``evaluation.SweepCurve``, row counts), never from
per-conversation data.
"""

import math
from dataclasses import dataclass

from grooming_eval.evaluation import (
    EARLY_ANCHOR,
    Configuration,
    EvaluationSet,
    Slice,
    SweepCurve,
    SweepFile,
    SweepRow,
)

MIN_N = 10
"""A rate over fewer conversations is greyed out on the page and marked ``UNRELIABLE``."""

UNRELIABLE = "†"

Z_95 = 1.959963984540054  # the standard normal's 97.5th percentile

SCORE_NAMES = {"clipped": "clipped (as shipped)", "unclipped": "unclipped log ratio"}
AGGREGATOR_NAMES = {"skewness": "skewness", "top3_mean": "top-3 mean"}
"""Reader-facing names of a ``Configuration``'s score and aggregator, for tables and figures."""
DETECTOR_NAMES = {"sentinel": "Sentinel", "d1": "d1"}
"""Reader-facing names of the detectors, for tables and figures."""


def target_name(max_fpr: float) -> str:
    """``"5%"`` for a target false-positive rate of 0.05."""
    return f"{100 * max_fpr:g}%"


@dataclass(frozen=True, slots=True)
class Rate:
    """``k`` of ``n`` conversations."""

    k: int
    n: int

    def __post_init__(self) -> None:
        if not 0 <= self.k <= self.n:
            raise ValueError(f"a rate needs 0 <= k <= n, got {self.k} of {self.n}")

    @property
    def value(self) -> float | None:
        return self.k / self.n if self.n else None

    @property
    def reliable(self) -> bool:
        return self.n >= MIN_N

    def wilson(self, z: float = Z_95) -> tuple[float, float] | None:
        """The Wilson score interval: stays inside [0, 1] and behaves near 0 and 1, where most
        of these rates sit. Treats the conversations as independent and the threshold as fixed."""
        if not self.n:
            return None
        p, n = self.k / self.n, self.n
        centre = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        # At k = 0 or k = n a bound is exactly 0 or 1; set it, as rounding leaves it a hair off.
        low = 0.0 if self.k == 0 else centre - half
        high = 1.0 if self.k == self.n else centre + half
        return low, high

    def percent(self, digits: int = 1) -> str:
        """``"29.2%"``, with ``UNRELIABLE`` appended under ``MIN_N``, or ``"–"`` for no
        conversations."""
        return self._scaled(100, digits) + ("%" if self.n else "") + self._mark()

    def per_thousand(self, digits: int = 1) -> str:
        """``"58.3"`` per 1,000 conversations, marked as ``percent`` is."""
        return self._scaled(1000, digits) + self._mark()

    def _scaled(self, per: int, digits: int) -> str:
        return "–" if self.value is None else f"{per * self.value:.{digits}f}"

    def _mark(self) -> str:
        return "" if self.reliable or not self.n else UNRELIABLE

    def interval(self, digits: int = 1, *, per: int = 100, z: float = Z_95) -> str:
        """``"27.8–30.7"`` in percent (or per ``per``), or ``""`` for no conversations, at width
        ``z`` (95% by default). Adds decimals, up to three, until the two bounds read differently,
        so a narrow interval such as ``"0.66–0.75"`` does not show as ``"0.7–0.7"``. An interval
        narrower than that (rates around one in a million) still reads alike at three decimals."""
        bounds = self.wilson(z)
        if bounds is None:
            return ""
        for places in range(digits, max(digits, 3) + 1):
            low, high = (f"{per * b:.{places}f}" for b in bounds)
            if low != high:
                break
        return f"{low}–{high}"

    def counts(self) -> str:
        return f"{self.k:,} / {self.n:,}"


def caught(row: SweepRow) -> Rate:
    """Grooming conversations flagged, of all grooming conversations (recall)."""
    return Rate(row.tp, row.tp + row.fn)


def false_alarms(row: SweepRow) -> Rate:
    """Harmless conversations flagged on test, of all harmless test conversations."""
    return Rate(row.fp, row.fp + row.tn)


def validation_false_alarms(row: SweepRow) -> Rate:
    """Harmless validation conversations the threshold flags, in the row's slice."""
    return Rate(row.validation_n_flagged, row.validation_n_negatives)


def precision(row: SweepRow) -> Rate:
    """Grooming conversations among those flagged, on a full-split row. Raises ``ValueError`` on a
    subset row, where this count would be uncorrected, naming ``row.precision``, which holds the
    estimate (decision-115). Rates within one label (``caught``, ``false_alarms``, ``missed``)
    need no correction and take subset rows as they are."""
    _full_split_only(row, "row.precision")
    return Rate(row.tp, row.tp + row.fp)


def _full_split_only(row: SweepRow, estimate: str) -> None:
    """Refuse a subset row, whose counts would show the subset's prevalence, not the platform's
    (decision-115), and name what to use instead."""
    if row.evaluation.evaluation_set is not EvaluationSet.FULL_SPLIT:
        raise ValueError(f"a subset row's counts are uncorrected here; use {estimate}")


def targets_by_threshold(
    sweep: SweepFile, configuration: Configuration, slice_: Slice
) -> list[tuple[tuple[float, ...], SweepRow]]:
    """The grid's target rates grouped by the threshold each chose, in grid order, with the
    group's row at ``EARLY_ANCHOR``. Targets that share a threshold flag the same conversations,
    so the page shows them as one row ("5% = 10%")."""
    groups: dict[float, list[float]] = {}
    for max_fpr in sweep.grid.max_fprs:
        row = sweep.row(configuration, max_fpr=max_fpr, p_anchor=EARLY_ANCHOR, slice_=slice_)
        groups.setdefault(row.threshold, []).append(max_fpr)
    return [
        (tuple(fs), sweep.row(configuration, max_fpr=fs[0], p_anchor=EARLY_ANCHOR, slice_=slice_))
        for fs in groups.values()
    ]


# --- What review costs at the reported operating points (docs/review-burden.md) -----------------

REVIEW_BUDGET = 25
"""Reviews per 1,000 conversations a platform can plausibly absorb: the working value of
decision-57's range, ``REVIEW_BUDGET_RANGE``."""
REVIEW_BUDGET_RANGE = (10, 50)


def first_reviews(row: SweepRow) -> Rate:
    """Conversations flagged, each reviewed by a person before any action (decision-92), of all
    the row's test conversations. Raises ``ValueError`` on a subset row, like ``precision``,
    naming ``evaluation.first_reviews_per_thousand``."""
    _full_split_only(row, "evaluation.first_reviews_per_thousand")
    return Rate(row.tp + row.fp, _conversations(row))


def second_reviews(row: SweepRow) -> Rate:
    """Independent second reviews before a report to NCMEC (decision-92), of all the row's test
    conversations: one per grooming conversation caught, taking the first reviewer to confirm every
    catch and clear every false alarm. Raises ``ValueError`` on a subset row, naming
    ``evaluation.second_reviews_per_thousand``."""
    _full_split_only(row, "evaluation.second_reviews_per_thousand")
    return Rate(row.tp, _conversations(row))


def reviews_per_thousand(row: SweepRow) -> float:
    """First and second reviews per 1,000 test conversations, at the test split's own prevalence.
    Raises ``ValueError`` on a subset row, naming ``evaluation.first_reviews_per_thousand`` and
    ``evaluation.second_reviews_per_thousand``, whose sum is the estimate."""
    _full_split_only(
        row, "evaluation.first_reviews_per_thousand plus evaluation.second_reviews_per_thousand"
    )
    return 1000 * (first_reviews(row).k + second_reviews(row).k) / _conversations(row)


def missed(row: SweepRow) -> Rate:
    """Grooming conversations never flagged, of all grooming conversations."""
    return Rate(row.fn, row.tp + row.fn)


def _conversations(row: SweepRow) -> int:
    return row.tp + row.fp + row.fn + row.tn


def flags_any_positive_score(threshold: float) -> bool:
    """Whether ``threshold`` is the smallest float above 0, which ``threshold_at_fpr`` returns when
    the scores tied at 0 must stay unflagged: the threshold then flags any score above 0."""
    return threshold == math.nextafter(0.0, math.inf)


def one_step_below(lower: float, higher: float) -> bool:
    """Whether ``lower`` is the float just below ``higher``: no score lies strictly between them,
    so a threshold moved from one to the other flags exactly the scores equal to ``lower`` too."""
    return lower == math.nextafter(higher, -math.inf)


def share_caught_by(curve: SweepCurve, message: int) -> Rate:
    """Positives first flagged at or before ``message``, of all the curve's positives."""
    return Rate(curve.positives_flagged[_position(curve, message)], curve.n_positives)


def share_flagged_by(curve: SweepCurve, message: int) -> Rate:
    """Negatives first flagged at or before ``message``, of all the curve's negatives."""
    return Rate(curve.negatives_flagged[_position(curve, message)], curve.n_negatives)


def median_first_flag(curve: SweepCurve, n_caught: int) -> int | None:
    """The message by which half of the ``n_caught`` caught positives were first flagged: the
    smallest message with at least ``ceil(n_caught / 2)`` of them (the lower median when
    ``n_caught`` is even). ``None`` when that point lies past the curve's end, or when nothing was
    caught; tell the two apart by ``n_caught``. ``n_caught`` is the row's ``tp``, which also counts
    flags after the curve's last message, so it lies between the curve's last count and its
    positives."""
    if not curve.positives_flagged[-1] <= n_caught <= curve.n_positives:
        raise ValueError(
            f"n_caught must lie between the curve's last count {curve.positives_flagged[-1]} and "
            f"its {curve.n_positives} positives, got {n_caught}"
        )
    if n_caught < 1:
        return None
    half = math.ceil(n_caught / 2)
    return next(
        (m for m, k in zip(curve.messages_seen, curve.positives_flagged, strict=True) if k >= half),
        None,
    )


def _position(curve: SweepCurve, message: int) -> int:
    try:
        return curve.messages_seen.index(message)
    except ValueError:
        raise ValueError(f"the curve has no point at message {message}") from None
