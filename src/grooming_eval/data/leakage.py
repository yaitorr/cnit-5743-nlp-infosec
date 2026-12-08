"""Duplicates between the conversations an index is built from and held-out ones (decision-73).

A test chat copied, or cut into segments, into the index side would let a detector match its own
answer. ``leakage`` finds index-side conversations to drop and counts verbatim text overlap, which
is only reported. Test text is used to exclude whole conversations, never to tune. Matching ignores
authors (ids differ across splits) and compares cleaned message texts in order.

The ids to drop stay in the run; only ``LeakageCounts`` is written anywhere (decision-40).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from grooming_eval.data.base import MIN_MESSAGES, Conversation


@dataclass(frozen=True, slots=True, kw_only=True)
class LeakageCounts:
    """Counts only, safe to commit. Drop counts are (negatives, positives) of the index side."""

    min_length: int
    n_equal: tuple[int, int]  # sequence equals a test chat's
    n_containing: tuple[int, int]  # contains a test chat's sequence, not equal
    n_contained: tuple[int, int]  # is contained in a test chat's sequence, not equal
    n_texts_shared_validation: int  # distinct indexed texts also in validation
    n_texts_shared_test: int  # distinct indexed texts also in test


def leakage(
    index_side: Sequence[Conversation],
    validation: Sequence[Conversation],
    test: Sequence[Conversation],
    *,
    min_length: int = MIN_MESSAGES,
) -> tuple[frozenset[str], LeakageCounts]:
    """The ids of index-side conversations to drop, and the counts.

    An index-side chat is dropped when its message-text sequence equals, contains, or is contained
    in a test chat's as a contiguous run, and the shorter of the two has at least ``min_length``
    messages, so a one-line "hi" or an empty chat matches nothing. Found by grouping test chats'
    windows by length and hashing them, not by comparing all pairs. Shared-text counts are over the
    distinct texts left on the index side after the drop.
    """
    raise NotImplementedError
