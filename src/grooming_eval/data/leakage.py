"""Duplicates between the conversations an index is built from and held-out ones (decision-73).

A test chat copied, or cut into segments, into the index side would let a detector match its own
answer. ``leakage`` finds index-side conversations to drop and counts verbatim text overlap, which
is only reported. Test text is used to exclude whole conversations, never to tune. Matching ignores
authors (ids differ across splits) and compares cleaned message texts in order.

The ids to drop stay in the run; only ``LeakageCounts`` is written anywhere (decision-40).
"""

from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from grooming_eval.data.base import MIN_MESSAGES, Conversation, Split, only

Codes = tuple[int, ...]
"""A chat as its message texts, each replaced by a small integer: equal texts, equal codes."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LeakageCounts:
    """Counts only, safe to commit. Drop counts are (negatives, positives) of the index side.

    Each index-side chat is counted once: in ``n_equal`` if it equals any test chat, else in
    ``n_containing`` if it contains one, else in ``n_contained``; ``n_below_min_length`` only if
    it matches nothing long enough. An empty chat counts nowhere.
    """

    min_length: int
    n_equal: tuple[int, int]  # sequence equals a test chat's
    n_containing: tuple[int, int]  # contains a test chat's sequence, not equal
    n_contained: tuple[int, int]  # is contained in a test chat's sequence, not equal
    n_below_min_length: tuple[int, int]  # would match, but the shorter has < min_length messages
    # Distinct message texts of the index-side chats kept after the drop (decision-73), before
    # index_texts drops decoys' lines and Sentinel downsamples negatives: an upper bound on what
    # the index itself shares.
    n_texts_shared_validation: int  # ... that also occur in validation
    n_texts_shared_test: int  # ... that also occur in test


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
    messages, so a one-line "hi" or an empty chat matches nothing. Runs are found from each chat's
    rarest message, not by comparing all pairs (see ``_runs``). Shared-text counts are over the
    distinct texts left on the index side after the drop. Raises ``ValueError`` unless the three
    inputs are ``Split.TRAIN``, ``Split.VALIDATION`` and ``Split.TEST`` respectively.
    """
    index_side = tuple(only(Split.TRAIN, index_side))
    validation = tuple(only(Split.VALIDATION, validation))
    test = tuple(only(Split.TEST, test))

    code_of: dict[str, int] = {}
    index_codes = [_encode(c, code_of) for c in index_side]
    test_codes = [_encode(c, code_of) for c in test]

    # For each index chat, the length of every test chat it shares a contiguous run with.
    partners: defaultdict[int, list[int]] = defaultdict(list)
    for i, t in _runs(index_codes, test_codes):  # index chat inside (or equal to) a test chat
        partners[i].append(len(test_codes[t]))
    for t, i in _runs(test_codes, index_codes):  # test chat inside an index chat
        partners[i].append(len(test_codes[t]))

    tallies: Counter[tuple[str, bool]] = Counter()  # (bucket, label) -> index-side chats
    drop = set()
    for i, lengths in partners.items():
        n = len(index_codes[i])
        long_enough = [m for m in lengths if min(n, m) >= min_length]
        # A run of the same length as the chat it sits in is the whole chat: equal.
        if not long_enough:
            bucket = "below"
        elif n in long_enough:
            bucket = "equal"
        elif min(long_enough) < n:
            bucket = "containing"
        else:
            bucket = "contained"
        if bucket != "below":
            drop.add(index_side[i].id)
        tallies[bucket, index_side[i].label] += 1

    kept = {m.text for c in index_side if c.id not in drop for m in c.messages}
    return frozenset(drop), LeakageCounts(
        min_length=min_length,
        n_equal=(tallies["equal", False], tallies["equal", True]),
        n_containing=(tallies["containing", False], tallies["containing", True]),
        n_contained=(tallies["contained", False], tallies["contained", True]),
        n_below_min_length=(tallies["below", False], tallies["below", True]),
        n_texts_shared_validation=len(kept & _texts(validation)),
        n_texts_shared_test=len(kept & _texts(test)),
    )


def _encode(conversation: Conversation, code_of: dict[str, int]) -> Codes:
    return tuple(code_of.setdefault(m.text, len(code_of)) for m in conversation.messages)


def _texts(conversations: Sequence[Conversation]) -> set[str]:
    return {m.text for c in conversations for m in c.messages}


def _runs(needles: Sequence[Codes], haystacks: Sequence[Codes]) -> Iterator[tuple[int, int]]:
    """Every ``(needle, haystack)`` pair where the needle is a contiguous run of the haystack
    (equal included), each pair once. Empty needles match nothing.

    Each needle is looked up from its rarest message: a needle with a message no haystack has is
    ruled out at once, and otherwise only the places holding that message are checked. On
    PAN-2012 most chats have a line no other chat has, so this stays near linear, where hashing
    every window of every length would pass over the test side once per distinct chat length.
    """
    places: defaultdict[int, list[tuple[int, int]]] = defaultdict(list)
    for h, codes in enumerate(haystacks):
        for position, code in enumerate(codes):
            places[code].append((h, position))
    for n, needle in enumerate(needles):
        if not needle or any(code not in places for code in needle):
            continue
        offset = min(range(len(needle)), key=lambda k: len(places[needle[k]]))
        found = set()
        for h, position in places[needle[offset]]:
            start = position - offset
            if (
                h not in found
                and start >= 0
                and haystacks[h][start : start + len(needle)] == needle
            ):
                found.add(h)
                yield n, h
