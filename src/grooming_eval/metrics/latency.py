"""Latency-weighted F1 (Vogt et al., 2021) and detection-rate curves at a fixed false-positive rate.

The scoring functions take plain values: a label per conversation and the position at which it was
first flagged (``harness.first_flag``'s return value, ``None`` if never). Only ``threshold_at_fpr``
takes scores. No function needs a dataset, an id or any text, so Sentinel, d1 and the cascade are
scored the same way, and every result holds counts and values only.

Latency follows Vogt et al. (2021), Sec. 3.2.2: a flag raised on message ``l`` (1-based, counting
non-empty messages, decision-3) has latency ``l``, so a flag on the first message has penalty 0.

Inputs are sequences (lists, tuples or arrays), not one-shot iterators.
"""

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate

from grooming_eval.scores import nan_positions

DEFAULT_P = math.log(3) / 89
"""Vogt et al.'s penalty constant (Sec. 5.1): the penalty is 0.5 at message 90."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LatencyF1:
    """Conversation-level counts and scores for one threshold.

    A positive flagged at any message is a true positive; a negative flagged at any message is a
    false positive (Vogt et al., Def. 4). The four counts give every denominator: ``tp + fn``
    positives, ``fp + tn`` negatives, and ``tp`` true positives behind ``speed``. ``speed`` is
    ``None`` when there are no true positives, since a median of nothing is undefined;
    ``f_latency`` is then 0.0, as F1 is.
    """

    tp: int
    fp: int
    fn: int
    tn: int
    precision: float
    recall: float
    f1: float
    speed: float | None
    f_latency: float


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatingPoint:
    """A threshold chosen on negatives, with the false-positive rate it reaches there.

    ``max_fpr`` is the target asked for; ``fpr`` can be well below it when scores tie.
    """

    threshold: float
    max_fpr: float
    n_flagged: int
    n_negatives: int

    @property
    def fpr(self) -> float:
        """``n_flagged / n_negatives``: the false-positive rate reached on these negatives."""
        return self.n_flagged / self.n_negatives


@dataclass(frozen=True, slots=True, kw_only=True)
class FlagRates:
    """How many of one group were flagged by each message count k = 1..K.

    ``n_flagged[k - 1]`` counts conversations flagged at or before message ``k``. The denominator is
    the whole group, ``n_total``, at every k: a conversation that ended unflagged stays unflagged.
    """

    messages_seen: tuple[int, ...]
    n_flagged: tuple[int, ...]
    n_total: int

    @property
    def rate(self) -> tuple[float, ...]:
        """``n_flagged / n_total`` at each k."""
        return tuple(n / self.n_total for n in self.n_flagged)


@dataclass(frozen=True, slots=True, kw_only=True)
class DetectionCurve:
    """Detection rate (positives) and false-positive rate (negatives) by messages seen."""

    positives: FlagRates
    negatives: FlagRates


def p_from_anchor(m: int) -> float:
    """The penalty constant that puts the penalty at 0.5 on message ``m``: ``ln(3) / (m - 1)``.

    ``m`` must be at least 2: at ``m = 1`` the penalty is 0 whatever ``p`` is.
    """
    if m < 2:
        raise ValueError(f"anchor m must be at least 2, got {m}")
    return math.log(3) / (m - 1)


def latency_penalty(latency: int, *, p: float = DEFAULT_P) -> float:
    """Vogt et al.'s penalty, ``-1 + 2 / (1 + exp(-p * (latency - 1)))``, written as in the paper.

    0 for a flag on message 1, rising towards 1. ``latency`` must be an integer of at least 1 and
    ``p`` positive and finite, so the exponent is never positive and ``exp`` cannot overflow. The
    same curve is ``tanh(p * (latency - 1) / 2)``: the upper half of a logistic, so concave.
    """
    _check_p(p)
    if not _is_position(latency):
        raise ValueError(f"latency must be an integer of at least 1, got {latency!r}")
    return _penalty(latency, p)


def speed(latencies: Sequence[int], *, p: float = DEFAULT_P) -> float | None:
    """``1 - median(penalty)`` over the true positives' latencies, or ``None`` if there are none."""
    return speed_from_counts(Counter(latencies), p=p)


def speed_from_counts(latency_counts: Mapping[int, int], *, p: float = DEFAULT_P) -> float | None:
    """``speed`` over a multiset of latencies given as ``{latency: count}``: ``speed`` calls it,
    and TASK-37's bootstrap calls it with weighted counts (decision-152), so both take one median.

    The penalty rises with latency, so the median penalty is the penalty of the median latency, or
    the mean of the two middle ones' penalties when the count is even, as ``statistics.median``
    takes it. Counts of 0 are ignored; a negative count raises ``ValueError``.
    """
    _check_p(p)
    if any(count < 0 for count in latency_counts.values()):
        raise ValueError("a latency count cannot be below 0")
    ordered = sorted((latency, count) for latency, count in latency_counts.items() if count)
    _check_positions([latency for latency, _ in ordered])
    n = sum(count for _, count in ordered)
    if not n:
        return None
    # The two middle values of the sorted multiset (one and the same when n is odd), averaged as
    # statistics.median averages them.
    low, high = _at(ordered, (n - 1) // 2), _at(ordered, n // 2)
    if low == high:
        return 1 - _penalty(low, p)
    return 1 - (_penalty(low, p) + _penalty(high, p)) / 2


def _at(ordered: Sequence[tuple[int, int]], index: int) -> int:
    """The value at 0-based ``index`` of the sorted multiset ``ordered`` (value, count) pairs."""
    for value, seen in zip((v for v, _ in ordered), accumulate(c for _, c in ordered), strict=True):
        if index < seen:
            return value
    raise IndexError(index)


def latency_f1(
    labels: Sequence[bool], flagged_at: Sequence[int | None], *, p: float = DEFAULT_P
) -> LatencyF1:
    """Precision, recall, F1, speed and ``F_latency = F1 * speed`` for one set of flags.

    ``labels[i]`` and ``flagged_at[i]`` describe the same conversation; a label is read by its truth
    value. Precision, recall and F1 are 0.0 when their denominator is 0 (no flags, or no positives):
    a project convention, not Vogt's (decision-43). The counts show when that happened, so a row
    over no positives is never mistaken for a measured zero.
    """
    positives, negatives = _split_by_label(labels, flagged_at)
    tp_latencies = [flag for flag in positives if flag is not None]
    tp, fn = len(tp_latencies), positives.count(None)
    tn = negatives.count(None)
    fp = len(negatives) - tn
    f1 = _ratio(2 * tp, 2 * tp + fp + fn)
    latency_speed = speed(tp_latencies, p=p)
    return LatencyF1(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=_ratio(tp, tp + fp),
        recall=_ratio(tp, tp + fn),
        f1=f1,
        speed=latency_speed,
        f_latency=0.0 if latency_speed is None else f1 * latency_speed,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PopulationEstimate:
    """Precision, F1 and ``F_latency`` estimated for a population from a sample that took each
    label at its own rate (decision-115). Not counts: no numerator or denominator goes with them."""

    precision: float
    f1: float
    f_latency: float


def population_estimate(
    metrics: LatencyF1, *, negatives: int, positives: int
) -> PopulationEstimate:
    """``metrics``' precision, F1 and ``F_latency`` for a population of ``negatives`` and
    ``positives``, of which ``metrics`` counted a uniform sample of each label.

    Each label is weighted by population over scored (``negatives / (fp + tn)``, ``positives /
    (tp + fn)``), so precision is ``R·N_pos / (R·N_pos + FPR·N_neg)``; F1 is from the weighted
    counts, the harmonic mean of that and the unweighted recall; ``F_latency`` is the float F1
    times ``metrics.speed`` (true positives only, so no weight), as ``latency_f1`` computes it.
    Precision and F1 are computed in exact fractions and rounded once, so a population equal to
    the counts gives ``metrics``' own three values bit for bit. As in
    ``latency_f1`` (decision-43): precision is 0.0 with no flags, F1 0.0 with no true positives,
    ``F_latency`` 0.0 when ``speed`` is ``None``. Raises ``ValueError`` when a population is below
    its scored count, or a label has a population but no scored conversation to stand for it.
    """
    return population_estimate_from_counts(
        tp=metrics.tp,
        fp=metrics.fp,
        fn=metrics.fn,
        tn=metrics.tn,
        speed=metrics.speed,
        negatives=negatives,
        positives=positives,
    )


def population_estimate_from_counts(
    *,
    tp: int,
    fp: int,
    fn: int,
    tn: int,
    speed: float | None,
    negatives: int,
    positives: int,
    resampled: bool = False,
) -> PopulationEstimate:
    """``population_estimate`` from the counts and speed alone, for callers that have no
    ``LatencyF1`` (TASK-37's bootstrap rounds). Same arithmetic, same errors, except that
    ``resampled`` counts (a bootstrap round's weights) may exceed the population: the round is
    still weighted back to the known sizes (decision-163)."""
    w_pos = _weight("positives", positives, tp + fn, resampled=resampled)
    w_neg = _weight("negatives", negatives, fp + tn, resampled=resampled)
    tp_w, fp_w, fn_w = tp * w_pos, fp * w_neg, fn * w_pos
    precision = _exact_ratio(tp_w, tp_w + fp_w)
    f1 = _exact_ratio(2 * tp_w, 2 * tp_w + fp_w + fn_w)
    return PopulationEstimate(
        precision=precision,
        f1=f1,
        f_latency=0.0 if speed is None else f1 * speed,
    )


def reviews_per_thousand(
    *,
    tp: int,
    fp: int,
    fn: int,
    tn: int,
    negatives: int,
    positives: int,
    resampled: bool = False,
) -> tuple[float, float]:
    """First and second reviews per 1,000 population conversations (decisions 92 and 115):
    ``1000 · (tp / f_pos + fp / f_neg) / (N_pos + N_neg)`` and ``1000 · (tp / f_pos) / (N_pos +
    N_neg)``, with ``f = scored / population`` per label (``tp + fn`` positives and ``fp + tn``
    negatives scored), in exact fractions rounded once. ``resampled`` counts (a bootstrap round's
    weights) may exceed the population (decision-163).
    ``evaluation``'s row helpers and TASK-37's bootstrap both call it. Raises ``ValueError`` when
    a label has no scored conversation or, unless ``resampled``, a population below its scored
    count."""
    scored_positives, scored_negatives = tp + fn, fp + tn
    for label, scored, population in (
        ("positives", scored_positives, positives),
        ("negatives", scored_negatives, negatives),
    ):
        if scored <= 0 or (scored > population and not resampled):
            raise ValueError(f"{label}: {scored} scored of a population of {population}")
    f_pos = Fraction(scored_positives, positives)
    f_neg = Fraction(scored_negatives, negatives)
    total = negatives + positives
    second = tp / f_pos
    return float(1000 * (second + fp / f_neg) / total), float(1000 * second / total)


def _weight(label: str, population: int, scored: int, *, resampled: bool = False) -> Fraction:
    """How many of the population each scored conversation of one label stands for; below 1
    only for ``resampled`` counts (decision-163)."""
    if population < scored and not resampled:
        raise ValueError(f"{label}: population {population} is below the {scored} scored")
    if scored == 0:
        if population:
            raise ValueError(f"{label}: a population of {population} but none scored")
        return Fraction(0)
    return Fraction(population, scored)


def _exact_ratio(numerator: Fraction, denominator: Fraction) -> float:
    """``numerator / denominator`` rounded once, 0.0 when the denominator is 0 (decision-43)."""
    return float(numerator / denominator) if denominator else 0.0


def threshold_at_fpr(negative_scores: Sequence[Sequence[float]], max_fpr: float) -> OperatingPoint:
    """The lowest threshold at which at most ``max_fpr`` of the negatives are ever flagged.

    A negative is flagged at threshold ``t`` if any of its prefix scores is ``>= t``, the rule
    ``first_flag`` applies, so exactly when its maximum score is ``>= t``. One with no messages is
    never flagged but counts in the denominator. The rate is compared as ``n_flagged / n_negatives
    <= max_fpr``, in floating point.

    Every threshold between two neighbouring maxima flags the same negatives, so the function
    returns the lowest of that range (decision-48): just above the highest maximum that would push
    the rate past ``max_fpr`` (``math.nextafter``). If every scored negative fits, it returns the
    lowest maximum itself, which is ``-inf`` if a negative's highest score is ``-inf``. Ties mean
    the rate reached can be well below ``max_fpr``; ``fpr`` shows the gap. Raises if a negative
    scores ``+inf`` and must not be flagged, since no threshold excludes it.

    Choose it on negatives the detector was not built from (for Sentinel, validation, since its
    index is built from train), never on test.
    """
    maxima = []
    for i, scores in enumerate(negative_scores):
        if nan_at := nan_positions(scores):
            raise ValueError(f"negative at index {i}: NaN score after message(s) {nan_at}")
        if len(scores):  # len, not truthiness, so NumPy arrays work as they do in first_flag
            maxima.append(max(scores))

    return threshold_from_maxima(
        sorted(Counter(maxima).items(), reverse=True), len(negative_scores), max_fpr
    )


def threshold_from_maxima(
    descending: Iterable[tuple[float, int]], n_negatives: int, max_fpr: float
) -> OperatingPoint:
    """``threshold_at_fpr``'s rule from the negatives' maxima as ``(value, count)`` pairs, highest
    value first, each value once; ``n_negatives`` also counts negatives with no score, which are
    never flagged. ``threshold_at_fpr`` calls it, and TASK-37's bootstrap calls it with each
    round's drawn counts (decision-152), so both choose thresholds by one rule.

    Pairs with a count of 0 are skipped. Raises ``ValueError`` when no pair has a count, when
    ``max_fpr`` is outside [0, 1], or when a negative scores +inf and must not be flagged.
    """
    if not 0 <= max_fpr <= 1:  # also refuses NaN, which compares false
        raise ValueError(f"max_fpr must be between 0 and 1, got {max_fpr}")
    # Lower the threshold one distinct maximum at a time, taking a whole tie at once. The first
    # maximum that would flag too many sets the threshold just above it.
    flagged, lowest = 0, None
    for value, ties in descending:
        if not ties:
            continue
        if (flagged + ties) / n_negatives > max_fpr:
            if value == math.inf:
                raise ValueError(
                    "a negative scores +inf, so no threshold keeps it from being flagged"
                )
            return OperatingPoint(
                threshold=math.nextafter(float(value), math.inf),
                max_fpr=max_fpr,
                n_flagged=flagged,
                n_negatives=n_negatives,
            )
        flagged += int(ties)
        lowest = value
    if lowest is None:
        raise ValueError("no negative has a score to set a threshold on")
    return OperatingPoint(
        threshold=float(lowest), max_fpr=max_fpr, n_flagged=flagged, n_negatives=n_negatives
    )


def flag_rate_by_k(flagged_at: Sequence[int | None], max_messages: int) -> FlagRates:
    """For one group of conversations, how many were flagged by each k = 1..max_messages.

    Works on any group, including one with no positives (benign chat for false-positive rates). A
    flag later than ``max_messages`` falls outside the curve, so the last point then sits below the
    group's full-length rate.
    """
    if not len(flagged_at):
        raise ValueError("the group is empty, so its rate is undefined")
    if max_messages < 1:
        raise ValueError(f"max_messages must be at least 1, got {max_messages}")
    _check_positions(flagged_at)
    new_flags = Counter(flag for flag in flagged_at if flag is not None)
    messages_seen = range(1, max_messages + 1)
    return FlagRates(
        messages_seen=tuple(messages_seen),
        n_flagged=tuple(accumulate(new_flags[k] for k in messages_seen)),
        n_total=len(flagged_at),
    )


def detection_curve(
    labels: Sequence[bool], flagged_at: Sequence[int | None], *, max_messages: int
) -> DetectionCurve:
    """``flag_rate_by_k`` for the positives and for the negatives, over k = 1..max_messages.

    ``max_messages`` has no default, so every curve in a sweep spans a range fixed in advance, not
    one read off the data (decision-49). Raises if either group is empty, since a curve over no
    conversations is undefined; the empty class almost always means the wrong conversations were
    passed. ``latency_f1`` instead returns 0.0 for an empty denominator, so that one sweep row over
    a small slice does not stop a whole run.
    """
    positives, negatives = _split_by_label(labels, flagged_at)
    for name, group in (("positive", positives), ("negative", negatives)):
        if not group:
            raise ValueError(f"the {name} group is empty, so its rate is undefined")
    return DetectionCurve(
        positives=flag_rate_by_k(positives, max_messages),
        negatives=flag_rate_by_k(negatives, max_messages),
    )


def _penalty(latency: int, p: float) -> float:
    return -1 + 2 / (1 + math.exp(-p * (latency - 1)))


def _ratio(numerator: int, denominator: int) -> float:
    """``numerator / denominator``, or 0.0 when the denominator is 0 (decision-43)."""
    return numerator / denominator if denominator else 0.0


def _check_p(p: float) -> None:
    if not (p > 0 and math.isfinite(p)):  # NaN fails ``p > 0``
        raise ValueError(f"penalty constant p must be positive and finite, got {p}")


def _is_position(value: object) -> bool:
    """A 1-based message count: an integer of at least 1, not a bool or a float."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _check_positions(flagged_at: Sequence[int | None]) -> None:
    if bad := [i for i, flag in enumerate(flagged_at) if not (flag is None or _is_position(flag))]:
        raise ValueError(
            f"flag positions must be integers of at least 1 or None; bad at index {bad[:5]}"
        )


def _split_by_label(
    labels: Sequence[bool], flagged_at: Sequence[int | None]
) -> tuple[list[int | None], list[int | None]]:
    """Check the inputs and return (positives' flags, negatives' flags)."""
    if len(labels) != len(flagged_at):
        raise ValueError(
            f"labels and flagged_at differ in length ({len(labels)} vs {len(flagged_at)})"
        )
    _check_positions(flagged_at)
    # The check above gives the readable message; strict=True is the project's zip rule (B905).
    pairs = list(zip(labels, flagged_at, strict=True))
    positives = [flag for label, flag in pairs if label]
    negatives = [flag for label, flag in pairs if not label]
    return positives, negatives
