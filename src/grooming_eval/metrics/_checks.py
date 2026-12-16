"""Input checks shared by the metrics (TASK-10, TASK-28): positions, lengths and counts.

Positions are 1-based counts of kept messages (decision-3). A bool is an ``int`` in Python and a
float can hold a whole number, so both are refused explicitly rather than read as integers.
"""

from collections.abc import Sequence


def is_int_at_least(value: object, minimum: int) -> bool:
    """An integer of at least ``minimum``, not a bool or a float."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def is_position(value: object) -> bool:
    """A 1-based message count: an integer of at least 1, not a bool or a float."""
    return is_int_at_least(value, 1)


def check_ints(values: Sequence[int | None], *, minimum: int, what: str, allow_none: bool) -> None:
    """Raise ``ValueError`` naming the first indices that are not integers of at least
    ``minimum`` (or ``None``, when ``allow_none``)."""
    if bad := [
        i
        for i, value in enumerate(values)
        if not ((allow_none and value is None) or is_int_at_least(value, minimum))
    ]:
        or_none = " or None" if allow_none else ""
        raise ValueError(
            f"{what} must be integers of at least {minimum}{or_none}; bad at index {bad[:5]}"
        )


def check_positions(values: Sequence[int | None], *, what: str) -> None:
    """``check_ints`` for 1-based positions, ``None`` allowed."""
    check_ints(values, minimum=1, what=what, allow_none=True)
