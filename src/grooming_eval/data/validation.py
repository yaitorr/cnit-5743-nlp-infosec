"""The validation carve-out: a share of train, held out from the index, to choose thresholds on.

Loaders emit only ``Split.TRAIN`` and ``Split.TEST`` (decision-72). ``carve_out`` re-tags a share of
train as ``Split.VALIDATION``, so ``only(Split.TRAIN, ...)`` rejects those conversations when an
index is built, and every detector's operating threshold is chosen on conversations the index never
saw (TASK-11, reused by TASK-13, TASK-17 and TASK-18).

**Grouped by author.** PAN-2012 cuts long chats into segments, and one person writes many of them
(train's 142 predators average about 14 positive segments each). Conversations that share any author
are joined into one group, and whole groups go to one side, so validation shares no author with the
index, as test shares almost none with train.

**Stable.** Groups are ranked by SHA-256, not Python's ``hash()``, which is salted per process: the
same train set gives the same carve-out on every machine and in every run.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from grooming_eval.data.base import Conversation

VALIDATION_SHARE = 0.2
"""Share of train's author groups re-tagged as validation, within each label (decision-72)."""

SALT = "grooming-eval/validation/v1"
"""Mixed into every group's hash, so the carve-out is a fixed, named draw. Changing it is a new
carve-out and needs a decision."""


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
    """Re-tag ``share`` of train's author groups, per label, as ``Split.VALIDATION`` (decision-72).

    1. Join conversations that share any author (union-find over author ids). A blank author id
       joins nothing: it means "unknown", not one person. A conversation with no messages is its
       own group.
    2. A group is positive if any of its conversations is positive.
    3. Within positive groups and within negative groups separately, rank groups by the hex digest
       of ``sha256((SALT + key).encode("utf-8"))``, where ``key`` is the group's smallest
       conversation id, and take the first ``floor(share * n + 0.5)`` (half rounds up; Python's
       ``round`` would round half to even).

    The result depends only on the set of conversations, not their order. Raises ``ValueError``
    unless every input is ``Split.TRAIN``, or if ``share`` is not in (0, 1).
    """
    raise NotImplementedError
