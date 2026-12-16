"""Where first flags land: at or after the first labelled suspicious message, and chance (TASK-28).

Latency-weighted F1 credits any flag on a grooming conversation, so a flag raised on harmless
opening messages counts as early detection (An et al., 2025). This module asks, of the true
positives, how many were first flagged at or after the first message the annotators marked as
suspicious (decision-173), and how many a flag placed by chance would put there (decision-174).

Like ``latency``, it takes plain values only: labels, first-flag positions, first-suspicious
positions and lengths, all 1-based message counts (decision-3). No dataset, id or text, so every
result holds counts and values only and can be committed.

The first labelled line marks where judged-suspicious content starts, not where grooming starts:
unlabelled lines are not benign (decision-5). A flag before it is "before the first marked line",
not "on small talk".
"""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class FlagPlacement:
    """Where one detector's true positives were first flagged, at one threshold.

    Every true positive falls in exactly one of three groups, so ``n_true_positives ==
    n_unmarked + n_beyond_reach + n_measured``:

    - ``n_unmarked``: no labelled suspicious message (on PAN-2012's test split, no line was
      submitted for it). Counted, never dropped (criterion #2).
    - ``n_beyond_reach``: the first labelled message lies past the messages read, which only a
      prefix cap allows. The detector could only flag before it, so it is left out of the share and
      the baseline (decision-175).
    - ``n_measured``: the rest. The share and the baseline are over these only.

    Of the measured, ``n_at_or_after`` were first flagged at or after the first labelled message,
    and ``n_forced`` had that message at or before the detector's earliest possible flag, so landed
    at or after it whatever the detector read (decision-174, item 3). Every forced one is also at
    or after: ``n_forced <= n_at_or_after``.

    ``expected_at_or_after`` is the number of measured true positives a flag placed uniformly at
    random over the messages the detector can flag would put at or after the first labelled message
    (decision-174). It is a sum of probabilities, so not a whole number.

    ``median_first_flag`` and ``median_first_suspicious`` are over the measured true positives,
    so the share can be read beside the detector's timing (the baseline's limit, decision-174).
    Both are ``None`` when nothing is measured, and can end in .5, as ``statistics.median`` gives.
    """

    n_true_positives: int
    n_unmarked: int
    n_beyond_reach: int
    n_measured: int
    n_at_or_after: int
    n_forced: int
    expected_at_or_after: float
    median_first_flag: float | None
    median_first_suspicious: float | None

    @property
    def share(self) -> float | None:
        """``n_at_or_after / n_measured``, or ``None`` when nothing is measured."""
        raise NotImplementedError

    @property
    def baseline(self) -> float | None:
        """``expected_at_or_after / n_measured``: the share under chance placement, or ``None``
        when nothing is measured."""
        raise NotImplementedError


def flag_placement(
    labels: Sequence[bool],
    first_flags: Sequence[int | None],
    first_suspicious: Sequence[int | None],
    lengths: Sequence[int],
    *,
    earliest_flag: int,
) -> FlagPlacement:
    """Where the true positives among these conversations were first flagged.

    The four sequences describe the same conversations, index by index:

    - ``labels[i]``: the conversation-level truth, read by its truth value.
    - ``first_flags[i]``: the message at which the detector first flagged it
      (``harness.first_flag``), ``None`` if never. A true positive is a positive with a flag.
    - ``first_suspicious[i]``: its lowest labelled suspicious message, ``None`` if none.
    - ``lengths[i]``: how many messages the detector read: the conversation's length, already capped
      by the caller where the evaluation caps prefixes (50 on the shared subset).

    ``earliest_flag`` is the first message at which the detector can flag at all, ``f``: 10 for
    Sentinel, whose skewness is 0 below ten scores, and 1 for d1 (decision-174). It comes from the
    detector's configuration, never from the data.

    For a measured true positive with ``n`` messages read and first labelled message ``s``, the
    chance that a flag placed uniformly over messages ``f..n`` lands at or after ``s`` is
    ``(n - max(s, f) + 1) / (n - f + 1)``; ``expected_at_or_after`` sums it.

    Negatives and missed positives are ignored. Raises ``ValueError`` when the sequences differ in
    length, when a position or length is not an integer of at least 1, when ``earliest_flag`` is
    not, or when a flag lies past its conversation's length or before ``earliest_flag``: either
    means the wrong cap, length or detector was passed.
    """
    raise NotImplementedError
