"""The validation carve-out: a share of train, held out from the index, to choose thresholds on.

Loaders emit only ``Split.TRAIN`` and ``Split.TEST`` (decision-72). ``carve_out`` re-tags a share of
train as ``Split.VALIDATION``, so ``only(Split.TRAIN, ...)`` rejects those conversations when an
index is built, and every detector's operating threshold is chosen on conversations the index never
saw (TASK-11, reused by TASK-13, TASK-17 and TASK-18).

**Grouped by author.** PAN-2012 cuts long chats into segments, and one person writes many of them
(train's 142 predators average about 14 positive segments each). Conversations that share any author
are joined into one group, and whole groups go to one side, so validation shares no author with the
index, as test shares almost none with train.

**Stable.** Groups are ranked by ``hash_order``, the SHA-256 rule the evaluation subset also uses
(decision-80), not Python's ``hash()``, which is salted per process: the same train set gives the
same carve-out on every machine and in every run.
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace

from grooming_eval.data.base import Conversation, Split, only
from grooming_eval.data.hash_order import hash_order

VALIDATION_SHARE = 0.2
"""Share of train's author groups re-tagged as validation, within each label (decisions 72, 80)."""

SALT = "grooming-eval/validation/v2"
"""Mixed into every group's hash, so the carve-out is a fixed, named draw. Changing it is a new
carve-out and needs a decision. v2: ranked with ``hash_order`` (decision-80); v1 (decision-72's
unseparated hex digest) never drew a sample."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CarveOutCounts:
    """What a run records about the carve-out: counts only, safe to commit."""

    share: float
    salt: str
    n_groups: tuple[int, int]  # (negative groups, positive groups)
    n_validation_groups: tuple[int, int]
    n_index_side: tuple[int, int]  # conversations: (negatives, positives)
    n_validation: tuple[int, int]
    largest_group: tuple[int, int]  # conversations in the biggest (negative, positive) group


@dataclass(frozen=True, slots=True, kw_only=True)
class CarveOut:
    """Train split in two. ``index_side`` keeps ``Split.TRAIN``; ``validation`` is re-tagged
    ``Split.VALIDATION``. Both keep the input's order. The tuples are left out of ``repr`` (tens of
    thousands of records)."""

    index_side: tuple[Conversation, ...] = field(repr=False)
    validation: tuple[Conversation, ...] = field(repr=False)
    counts: CarveOutCounts


def carve_out(train: Iterable[Conversation], *, share: float = VALIDATION_SHARE) -> CarveOut:
    """Re-tag ``share`` of train's author groups, per label, as ``Split.VALIDATION`` (decision-80).

    1. Join conversations that share any author (union-find over author ids). A blank author id
       joins nothing: it means "unknown", not one person. (``has_multiple_authors`` counts a blank
       author as one; PAN-2012 has none in 2,952,959 messages, counted 2026-12-08, so the two
       rules agree there. Check before reusing this on another dataset.) A conversation with no
       messages is its own group.
    2. A group is positive if any of its conversations is positive.
    3. Within positive groups and within negative groups separately, rank groups by
       ``hash_order(SALT, keys)``, where a group's key is its smallest conversation id, and take
       the first ``floor(share * n + 0.5)`` (half rounds up; Python's ``round`` would round half
       to even).

    Which conversations go to validation depends only on the set of conversations, not their
    order; each side keeps the input order. Raises ``ValueError``
    unless every input is ``Split.TRAIN``, if ``share`` is not in (0, 1), or if train is empty:
    an empty train would give an empty index and an empty validation, and no threshold can be
    chosen on that (a loader such as CONDA serves train empty by design, TASK-15).
    """
    if not 0 < share < 1:  # also refuses NaN, which compares false
        raise ValueError(f"share must be between 0 and 1, exclusive, got {share}")
    conversations = tuple(only(Split.TRAIN, train))
    if not conversations:
        raise ValueError("train is empty: nothing to carve validation from or to index")
    groups_by_label: dict[bool, list[list[int]]] = {False: [], True: []}
    for members in author_groups(conversations):
        groups_by_label[any(conversations[i].label for i in members)].append(members)

    chosen: set[int] = set()
    n_taken = []
    for label in (False, True):
        by_key = {min(conversations[i].id for i in m): m for m in groups_by_label[label]}
        k = math.floor(share * len(by_key) + 0.5)
        n_taken.append(k)
        chosen.update(i for key in hash_order(SALT, by_key)[:k] for i in by_key[key])

    index_side = tuple(c for i, c in enumerate(conversations) if i not in chosen)
    validation = tuple(
        replace(c, split=Split.VALIDATION) for i, c in enumerate(conversations) if i in chosen
    )
    counts = CarveOutCounts(
        share=share,
        salt=SALT,
        n_groups=tuple(len(groups_by_label[label]) for label in (False, True)),
        n_validation_groups=tuple(n_taken),
        n_index_side=_by_label(index_side),
        n_validation=_by_label(validation),
        largest_group=tuple(
            max(map(len, groups_by_label[label]), default=0) for label in (False, True)
        ),
    )
    return CarveOut(index_side=index_side, validation=validation, counts=counts)


def author_groups(conversations: Sequence[Conversation]) -> list[list[int]]:
    """Positions of conversations joined through shared authors (union-find, path halving).

    The one rule for author groups: the carve-out (decision-72) and TASK-37's bootstrap
    (decision-152) both use it. A blank author joins nothing."""
    parent = list(range(len(conversations)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first_seen: dict[str, int] = {}
    for i, conversation in enumerate(conversations):
        for author in {m.author for m in conversation.messages if m.author.strip()}:
            parent[find(i)] = find(first_seen.setdefault(author, i))
    groups: defaultdict[int, list[int]] = defaultdict(list)
    for i in range(len(conversations)):
        groups[find(i)].append(i)
    return list(groups.values())


def _by_label(conversations: Iterable[Conversation]) -> tuple[int, int]:
    labels = [c.label for c in conversations]
    return labels.count(False), labels.count(True)
