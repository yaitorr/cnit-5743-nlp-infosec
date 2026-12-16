"""What counts as a message position or a count, shared by the metrics (TASK-10, TASK-28).

Positions are 1-based counts of kept messages (decision-3). A bool is an ``int`` in Python and a
float can hold a whole number, so both are refused explicitly rather than read as positions.
"""

from collections.abc import Sequence


def is_whole(value: object, *, at_least: int) -> bool:
    """An integer of at least ``at_least``, not a bool or a float."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= at_least


def is_position(value: object) -> bool:
    """A 1-based message count: an integer of at least 1, not a bool or a float."""
    return is_whole(value, at_least=1)


def check_positions(values: Sequence[int | None], *, what: str = "flag positions") -> None:
    """Raise ``ValueError`` naming the first indices that are neither ``None`` nor a position."""
    if bad := [i for i, value in enumerate(values) if not (value is None or is_position(value))]:
        raise ValueError(f"{what} must be integers of at least 1 or None; bad at index {bad[:5]}")
