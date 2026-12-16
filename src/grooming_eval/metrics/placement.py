"""Where first flags land: at or after the first labelled suspicious message, and chance (TASK-28).

Latency-weighted F1 credits any flag on a positive conversation, so a flag raised on harmless
opening messages counts as early detection (An et al., 2025). This module asks, of the true
positives, how many were first flagged at or after the first message labelled as suspicious, and
how many a flag placed by chance would put there (decision-174).

Like ``latency``, it takes plain values only: labels, flag positions, first-suspicious positions
and lengths, all 1-based message counts (decision-3), plus optional opaque group keys. No dataset,
id or text, so every result holds counts and values only and can be committed.

The first labelled message marks where judged-suspicious content starts, not where the harm
starts: unlabelled messages are not benign (decision-5). A flag before it is "before the first
marked message", not "on small talk".
"""

from collections.abc import Hashable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class FlagPlacement:
    """Where one detector's true positives were first flagged, at one threshold.

    Every true positive falls in exactly one of three groups, so ``tp == n_unmarked +
    n_beyond_reach + n_measured``. ``tp`` equals ``LatencyF1.tp`` and a sweep row's ``tp`` for the
    same flags.

    - ``n_unmarked``: no labelled suspicious message. The input does not tell an unjudged
      conversation from a judged one with none labelled, so both land here (criterion #2).
    - ``n_beyond_reach``: the first labelled message lies past the evaluation's prefix cap, so the
      detector could only flag before it. Left out of the share and the baseline (decision-177).
    - ``n_measured``: the rest. Every other count and value is over these only.

    Of the measured, ``n_at_or_after`` were first flagged at or after the first labelled message,
    and ``n_forced`` had that message at or before the detector's earliest possible flag, so landed
    at or after it whatever the detector read (decision-174, item 3). ``expected_at_or_after`` is
    how many a flag placed uniformly over the messages the detector can flag would put at or after
    it (decision-174): a sum of probabilities, computed exactly and rounded once. Each forced one
    adds exactly 1 to both counts.

    ``n_groups_measured`` is the number of distinct groups among the measured, when the caller
    passed group keys (decision-177: author groups), else ``None``.

    ``earliest_flag`` and ``prefix_cap`` are the inputs of that name, carried so a row read back
    from a file says what its baseline, forced count and beyond-reach count are relative to, as
    ``OperatingPoint`` carries its ``max_fpr``.

    ``median_first_flag_measured`` and ``median_first_suspicious_measured`` are over the measured,
    as ``statistics.median`` gives them (so they can end in .5), and ``None`` when nothing is
    measured. They are not ``report.median_first_flag``, which is the lower median over all true
    positives. The share is read beside them, since the baseline ignores the detector's timing
    above its earliest possible flag (decision-174).

    Construction raises ``ValueError`` unless:

    - every count is an integer (not a bool or a float) of at least 0, and the three groups add up
      to ``tp``;
    - ``n_forced <= n_at_or_after <= n_measured`` and ``n_forced <= expected_at_or_after <=
      n_measured``, with ``expected_at_or_after`` finite;
    - ``n_groups_measured`` is ``None`` or at most ``n_measured``, and at least 1 when anything is
      measured;
    - ``earliest_flag`` is an integer of at least 1, and ``prefix_cap`` is ``None`` or an integer
      of at least ``earliest_flag``; ``n_beyond_reach`` is 0 when ``prefix_cap`` is ``None``;
    - both medians are ``None`` exactly when nothing is measured; otherwise
      ``median_first_flag_measured`` lies between ``earliest_flag`` and ``prefix_cap`` (when set),
      and ``median_first_suspicious_measured`` is at least 1 and at most ``prefix_cap``.

    So a row read back from JSON is checked as one computed here is.
    """

    tp: int
    n_unmarked: int
    n_beyond_reach: int
    n_measured: int
    n_at_or_after: int
    n_forced: int
    expected_at_or_after: float
    n_groups_measured: int | None
    median_first_flag_measured: float | None
    median_first_suspicious_measured: float | None
    earliest_flag: int
    prefix_cap: int | None

    def __post_init__(self) -> None:
        raise NotImplementedError

    @property
    def share(self) -> float | None:
        """``n_at_or_after / n_measured``, or ``None`` when nothing is measured."""
        raise NotImplementedError

    @property
    def baseline(self) -> float | None:
        """``expected_at_or_after / n_measured``: the share under chance placement, or ``None``
        when nothing is measured."""
        raise NotImplementedError

    @property
    def unforced_share(self) -> float | None:
        """The share over the measured that are not forced, ``(n_at_or_after - n_forced) /
        (n_measured - n_forced)``, or ``None`` when every measured one is forced (decision-177)."""
        raise NotImplementedError

    @property
    def unforced_baseline(self) -> float | None:
        """The baseline over the same conversations, ``(expected_at_or_after - n_forced) /
        (n_measured - n_forced)``, or ``None`` when every measured one is forced."""
        raise NotImplementedError


def flag_placement(
    labels: Sequence[bool],
    flagged_at: Sequence[int | None],
    first_suspicious: Sequence[int | None],
    lengths: Sequence[int],
    *,
    earliest_flag: int,
    prefix_cap: int | None,
    groups: Sequence[Hashable] | None = None,
) -> FlagPlacement:
    """Where the true positives among these conversations were first flagged.

    The sequences describe the same conversations, index by index:

    - ``labels[i]``: the conversation-level truth, read by its truth value.
    - ``flagged_at[i]``: the message at which the detector first flagged it
      (``harness.first_flag``), ``None`` if never. A true positive is a positive with a flag.
    - ``first_suspicious[i]``: its lowest labelled suspicious message, ``None`` if none.
    - ``lengths[i]``: how many messages the detector read: the conversation's length, or
      ``prefix_cap`` if that is smaller. 0 for a conversation with no kept messages, which the
      loader keeps (decision-3); such a row can have neither a flag nor a first-suspicious
      position.
    - ``groups[i]`` (optional): an opaque key, equal for conversations in one group.

    ``earliest_flag`` is the first message at which the detector can flag at all, ``f``: Sentinel's
    skewness floor (``detectors.sentinel.DEFAULT_MIN_SIZE_OF_SCORES``, 10) or 1 for d1
    (decision-174). ``prefix_cap`` is the evaluation's cap on messages read (a sweep file's
    ``evaluation.prefix_cap``: ``None`` on the full split, 50 on the shared subset), required so a
    caller states it rather than leaving it implied by the lengths.

    For a measured true positive with ``n`` messages read and first labelled message ``s``, the
    chance that a flag placed uniformly over messages ``f..n`` lands at or after ``s`` is
    ``(n - max(s, f) + 1) / (n - f + 1)``; ``expected_at_or_after`` sums it.

    Every row is checked, not only true positives. Raises ``ValueError`` when the sequences
    (``groups`` included, when given) differ in length; when a length is not an integer of at least
    0; when a flag, a first-suspicious position, ``earliest_flag`` or ``prefix_cap`` is not an
    integer of at least 1 (``None`` allowed where the types say so); when ``prefix_cap`` is below
    ``earliest_flag``; when a length exceeds ``prefix_cap``; when a flag lies past its length or
    before ``earliest_flag``;
    or when a first-suspicious position lies past its length other than beyond the cap (``s >
    n`` is allowed only with ``prefix_cap`` set and ``n == prefix_cap``). Each means the wrong cap,
    length, detector or row alignment was passed. A negative with a first-suspicious position is
    not refused: whether labelled lines imply a positive is the dataset's rule, not this module's.
    """
    raise NotImplementedError
