"""Latency-weighted F1 (Vogt et al., 2021) and detection-rate curves at a fixed false-positive rate.

Everything here takes plain values: a label per conversation and the position at which it was first
flagged (``harness.first_flag``'s return value, ``None`` if never). Scores appear only where a
threshold is chosen. No function needs a dataset, an id or any text, so Sentinel, d1 and the cascade
are scored the same way.

Latency follows Vogt et al. (2021), Sec. 3.2.2: a flag raised on message ``l`` (1-based, counting
non-empty messages, decision-3) has latency ``l``, so a flag on the first message has penalty 0.
"""

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import accumulate, groupby
from statistics import median

from grooming_eval.harness import nan_positions

DEFAULT_P = math.log(3) / 89
"""Vogt et al.'s penalty constant (Sec. 5.1): the penalty is 0.5 at message 90."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LatencyF1:
    """Conversation-level counts and scores for one threshold.

    A positive flagged at any message is a true positive; a negative flagged at any message is a
    false positive (Vogt et al., Def. 4). ``speed`` is ``None`` when there are no true positives,
    since a median of nothing is undefined; ``f_latency`` is then 0.0, as F1 is.
    """

    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float
    speed: float | None
    f_latency: float


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatingPoint:
    """A threshold chosen on negatives, with the false-positive rate it actually reaches there."""

    threshold: float
    fpr: float
    n_flagged: int
    n_negatives: int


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


def latency_penalty(latency: int, p: float = DEFAULT_P) -> float:
    """Vogt et al.'s penalty, ``-1 + 2 / (1 + exp(-p * (latency - 1)))``.

    0 for a flag on message 1, rising towards 1. ``latency`` must be at least 1 and ``p`` positive.
    The same curve is ``tanh(p * (latency - 1) / 2)``: the upper half of a logistic, so concave.
    """
    _check_p(p)
    if latency < 1:
        raise ValueError(f"latency must be at least 1 (a flag on the first message), got {latency}")
    return -1 + 2 / (1 + math.exp(-p * (latency - 1)))


def speed(latencies: Sequence[int], p: float = DEFAULT_P) -> float | None:
    """``1 - median(penalty)`` over the true positives' latencies, or ``None`` if there are none."""
    _check_p(p)
    if not latencies:
        return None
    return 1 - median(latency_penalty(latency, p) for latency in latencies)


def latency_f1(
    labels: Sequence[bool], flagged_at: Sequence[int | None], *, p: float = DEFAULT_P
) -> LatencyF1:
    """Precision, recall, F1, speed and ``F_latency = F1 * speed`` for one set of flags.

    ``labels[i]`` and ``flagged_at[i]`` describe the same conversation. Precision, recall and F1 are
    0.0 when their denominator is 0 (no flags, or no positives): a project convention, not Vogt's.
    """
    _check_pairs(labels, flagged_at)
    pairs = list(zip(labels, flagged_at, strict=True))
    tp_latencies = [flag for label, flag in pairs if label and flag is not None]
    tp = len(tp_latencies)
    fp = sum(1 for label, flag in pairs if not label and flag is not None)
    fn = sum(1 for label, flag in pairs if label and flag is None)
    f1 = _ratio(2 * tp, 2 * tp + fp + fn)
    latency_speed = speed(tp_latencies, p)
    return LatencyF1(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=_ratio(tp, tp + fp),
        recall=_ratio(tp, tp + fn),
        f1=f1,
        speed=latency_speed,
        f_latency=0.0 if latency_speed is None else f1 * latency_speed,
    )


def threshold_at_fpr(negative_scores: Sequence[Sequence[float]], max_fpr: float) -> OperatingPoint:
    """The lowest threshold at which at most ``max_fpr`` of the negatives are ever flagged.

    A negative is flagged at threshold ``t`` if any of its prefix scores is ``>= t``, the rule
    ``first_flag`` applies; one with no messages is never flagged. The threshold is always one of
    the negatives' maximum scores, or just above the highest one if even that one flags too many.
    Ties mean the rate reached can be well below ``max_fpr``; it is returned so the gap is visible.
    Choose it on training data only.
    """
    if not 0 <= max_fpr <= 1:  # also refuses NaN, which compares false
        raise ValueError(f"max_fpr must be between 0 and 1, got {max_fpr}")
    maxima = []
    for i, scores in enumerate(negative_scores):
        if nan_at := nan_positions(scores):
            raise ValueError(f"negative {i}: NaN score after message(s) {nan_at}")
        if len(scores):
            maxima.append(max(scores))
    if not maxima:
        raise ValueError("no negative has a score to set a threshold on")

    n_negatives = len(negative_scores)
    ordered = sorted(maxima, reverse=True)
    # Lower the threshold one distinct maximum at a time, taking a whole tie at once, and stop
    # before the share flagged passes the target.
    threshold, n_flagged = math.nextafter(ordered[0], math.inf), 0
    for value, tie in groupby(ordered):
        count = n_flagged + sum(1 for _ in tie)
        if count / n_negatives > max_fpr:
            break
        threshold, n_flagged = value, count
    if n_flagged == 0 and ordered[0] == math.inf:
        raise ValueError("a negative scores +inf, so no threshold keeps it from being flagged")
    return OperatingPoint(
        threshold=threshold,
        fpr=n_flagged / n_negatives,
        n_flagged=n_flagged,
        n_negatives=n_negatives,
    )


def flag_rate_by_k(flagged_at: Sequence[int | None], max_messages: int) -> FlagRates:
    """For one group of conversations, how many were flagged by each k = 1..max_messages.

    Works on any group, including one with no positives (benign chat for false-positive rates).
    Flags after ``max_messages`` are not counted in the range shown.
    """
    if not flagged_at:
        raise ValueError("the group is empty: a rate over no conversations is undefined")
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
    labels: Sequence[bool], flagged_at: Sequence[int | None], *, max_messages: int | None = None
) -> DetectionCurve:
    """``flag_rate_by_k`` for the positives and for the negatives, over the same k = 1..K.

    K defaults to the latest flag in either group. Raises if either group is empty, since a rate
    over no conversations is undefined.
    """
    _check_pairs(labels, flagged_at)
    pairs = list(zip(labels, flagged_at, strict=True))
    positives = [flag for label, flag in pairs if label]
    negatives = [flag for label, flag in pairs if not label]
    for name, group in (("positive", positives), ("negative", negatives)):
        if not group:
            raise ValueError(f"the {name} group is empty: its rate is undefined")
    if max_messages is None:
        max_messages = max((flag for flag in flagged_at if flag is not None), default=1)
    return DetectionCurve(
        positives=flag_rate_by_k(positives, max_messages),
        negatives=flag_rate_by_k(negatives, max_messages),
    )


def _ratio(numerator: int, denominator: int) -> float:
    """``numerator / denominator``, or 0.0 when the denominator is 0 (our zero-division rule)."""
    return numerator / denominator if denominator else 0.0


def _check_p(p: float) -> None:
    if not (p > 0 and math.isfinite(p)):  # NaN fails ``p > 0``
        raise ValueError(f"penalty constant p must be positive and finite, got {p}")


def _check_positions(flagged_at: Sequence[int | None]) -> None:
    if bad := [flag for flag in flagged_at if flag is not None and flag < 1]:
        raise ValueError(f"flag positions are 1-based message counts; got {bad[:5]}")


def _check_pairs(labels: Sequence[bool], flagged_at: Sequence[int | None]) -> None:
    if len(labels) != len(flagged_at):
        raise ValueError(
            f"labels and flagged_at differ in length ({len(labels)} vs {len(flagged_at)})"
        )
    _check_positions(flagged_at)
