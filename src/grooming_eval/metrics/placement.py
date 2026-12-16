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

import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from statistics import median

from grooming_eval.metrics._positions import check_positions, is_position, is_whole

_COUNTS = ("tp", "n_unmarked", "n_beyond_reach", "n_measured", "n_at_or_after", "n_forced")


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
        if not is_position(self.earliest_flag):
            raise ValueError(
                f"earliest_flag must be an integer of at least 1, got {self.earliest_flag!r}"
            )
        if self.prefix_cap is not None and not is_whole(
            self.prefix_cap, at_least=self.earliest_flag
        ):
            raise ValueError(
                f"prefix_cap must be None or an integer of at least earliest_flag "
                f"({self.earliest_flag}), got {self.prefix_cap!r}"
            )
        if bad := [name for name in _COUNTS if not is_whole(getattr(self, name), at_least=0)]:
            raise ValueError(f"counts must be integers of at least 0: {bad}")
        if self.n_unmarked + self.n_beyond_reach + self.n_measured != self.tp:
            raise ValueError("unmarked, beyond reach and measured do not add up to tp")
        if self.n_beyond_reach and self.prefix_cap is None:
            raise ValueError("beyond reach needs a prefix cap")
        if not self.n_forced <= self.n_at_or_after <= self.n_measured:
            raise ValueError("needs n_forced <= n_at_or_after <= n_measured")
        # A NaN fails the comparison too; isfinite also refuses an infinity.
        if not (
            math.isfinite(self.expected_at_or_after)
            and self.n_forced <= self.expected_at_or_after <= self.n_measured
        ):
            raise ValueError("needs a finite n_forced <= expected_at_or_after <= n_measured")
        if self.n_groups_measured is not None and not (
            is_whole(self.n_groups_measured, at_least=min(self.n_measured, 1))
            and self.n_groups_measured <= self.n_measured
        ):
            raise ValueError("n_groups_measured must lie between 1 and n_measured")
        self._check_medians()

    def _check_medians(self) -> None:
        flag, first = self.median_first_flag_measured, self.median_first_suspicious_measured
        if not self.n_measured:
            if flag is not None or first is not None:
                raise ValueError("medians over nothing measured must be None")
            return
        cap = math.inf if self.prefix_cap is None else self.prefix_cap
        if flag is None or first is None:
            raise ValueError("medians are needed when anything is measured")
        if not (self.earliest_flag <= flag <= cap and 1 <= first <= cap):
            raise ValueError("a median lies outside the messages it can fall on")

    @property
    def share(self) -> float | None:
        """``n_at_or_after / n_measured``, or ``None`` when nothing is measured."""
        return self.n_at_or_after / self.n_measured if self.n_measured else None

    @property
    def baseline(self) -> float | None:
        """``expected_at_or_after / n_measured``: the share under chance placement, or ``None``
        when nothing is measured."""
        return self.expected_at_or_after / self.n_measured if self.n_measured else None

    @property
    def unforced_share(self) -> float | None:
        """The share over the measured that are not forced, ``(n_at_or_after - n_forced) /
        (n_measured - n_forced)``, or ``None`` when every measured one is forced (decision-177)."""
        unforced = self.n_measured - self.n_forced
        return (self.n_at_or_after - self.n_forced) / unforced if unforced else None

    @property
    def unforced_baseline(self) -> float | None:
        """The baseline over the same conversations, ``(expected_at_or_after - n_forced) /
        (n_measured - n_forced)``, or ``None`` when every measured one is forced."""
        unforced = self.n_measured - self.n_forced
        return (self.expected_at_or_after - self.n_forced) / unforced if unforced else None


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
    if not is_position(earliest_flag):
        raise ValueError(f"earliest_flag must be an integer of at least 1, got {earliest_flag!r}")
    if prefix_cap is not None and not is_whole(prefix_cap, at_least=earliest_flag):
        raise ValueError(
            f"prefix_cap must be None or an integer of at least earliest_flag ({earliest_flag}), "
            f"got {prefix_cap!r}"
        )
    columns = {
        "labels": labels,
        "flagged_at": flagged_at,
        "first_suspicious": first_suspicious,
        "lengths": lengths,
    }
    if groups is not None:
        columns["groups"] = groups
    if len({len(column) for column in columns.values()}) > 1:
        sizes = ", ".join(f"{name} {len(column)}" for name, column in columns.items())
        raise ValueError(f"the sequences differ in length ({sizes})")
    check_positions(flagged_at)
    check_positions(first_suspicious, what="first-suspicious positions")
    if bad := [i for i, n in enumerate(lengths) if not is_whole(n, at_least=0)]:
        raise ValueError(f"lengths must be integers of at least 0; bad at index {bad[:5]}")
    _check_rows(flagged_at, first_suspicious, lengths, earliest_flag, prefix_cap)

    tp = unmarked = beyond_reach = at_or_after = forced = 0
    expected = Fraction(0)
    flags, firsts, measured_groups = [], [], set()
    keys = groups if groups is not None else [None] * len(labels)
    rows = zip(labels, flagged_at, first_suspicious, lengths, keys, strict=True)
    for label, flag, s, n, key in rows:
        if not label or flag is None:
            continue
        tp += 1
        if s is None:
            unmarked += 1
        elif s > n:  # only past the cap: _check_rows refused every other s > n
            beyond_reach += 1
        else:
            at_or_after += flag >= s
            forced += s <= earliest_flag
            # f <= flag <= n, so at least one message can flag, and s <= n keeps the count >= 1.
            expected += Fraction(n - max(s, earliest_flag) + 1, n - earliest_flag + 1)
            flags.append(flag)
            firsts.append(s)
            measured_groups.add(key)
    return FlagPlacement(
        tp=tp,
        n_unmarked=unmarked,
        n_beyond_reach=beyond_reach,
        n_measured=len(flags),
        n_at_or_after=at_or_after,
        n_forced=forced,
        expected_at_or_after=float(expected),
        n_groups_measured=None if groups is None else len(measured_groups),
        median_first_flag_measured=float(median(flags)) if flags else None,
        median_first_suspicious_measured=float(median(firsts)) if firsts else None,
        earliest_flag=earliest_flag,
        prefix_cap=prefix_cap,
    )


def _check_rows(
    flagged_at: Sequence[int | None],
    first_suspicious: Sequence[int | None],
    lengths: Sequence[int],
    earliest_flag: int,
    prefix_cap: int | None,
) -> None:
    """Refuse a row whose length, flag or first-suspicious position cannot fit its evaluation."""
    cap = math.inf if prefix_cap is None else prefix_cap
    for i, (flag, s, n) in enumerate(zip(flagged_at, first_suspicious, lengths, strict=True)):
        if n > cap:
            raise ValueError(f"row {i}: length {n} exceeds the prefix cap {prefix_cap}")
        if flag is not None and not earliest_flag <= flag <= n:
            raise ValueError(
                f"row {i}: flag at {flag} outside messages {earliest_flag}..{n} it could flag"
            )
        if s is not None and s > n and n != prefix_cap:
            raise ValueError(f"row {i}: first suspicious message {s} past its length {n}")
