"""The shared PAN-2012 evaluation subset that d1 and Sentinel are compared on (decision-77).

d1 cannot score the whole test split before the deadline, so it scores every test positive plus
samples of test and validation negatives, in a fixed order, until the clock stops it. Sentinel's
comparison rows use the conversations d1 finished (decision-78).

The order is the design. Each group is ranked by a salted hash of the conversation id, so any
first k of a group are a uniform random sample of it, whatever k turns out to be. The groups are
then merged so they advance at the same share of their targets, so a run stopped at any point
leaves every group equally far along. Nothing here reads a score: where a run stops can only
depend on the clock.

Everything is pure: the same ids give the same order on any machine, in any input order. The
module reads only ids, splits and labels, never message text.
"""

from collections.abc import Iterable, Mapping, Sequence, Set
from enum import StrEnum
from types import MappingProxyType
from typing import Final

from grooming_eval.data.base import Conversation

SUBSET_VERSION: Final = "pan2012-eval-subset-v1"
"""Part of every salt. A different sample needs a new version and a new decision."""

PREFIX_CAP: Final = 50
"""Only prefixes 1 to 50 are scored in the comparison, for both detectors (decision-77, item 5)."""

FLOOR: Final = 3_650
"""Fewest negatives in each negative group before anything is reported (decision-77, item 4)."""


class Group(StrEnum):
    """The three groups of decision-77, in its tie-breaking order."""

    TEST_POSITIVES = "test-positives"
    TEST_NEGATIVES = "test-negatives"
    VALIDATION_NEGATIVES = "validation-negatives"

    @property
    def salt(self) -> str:
        return f"{SUBSET_VERSION}/{self.value}"


TARGETS: Final[Mapping[Group, int | None]] = MappingProxyType(
    {
        Group.TEST_POSITIVES: None,  # None: every conversation in the group
        Group.TEST_NEGATIVES: 7_300,
        Group.VALIDATION_NEGATIVES: 7_300,
    }
)


def hash_order(salt: str, ids: Iterable[str]) -> list[str]:
    """Rank ids by the first 8 bytes (big-endian) of SHA-256 over salt, a NUL byte and the id.

    Both strings are encoded as UTF-8. Ties, which need a 64-bit collision, are broken by the id.
    The result does not depend on the input order. Raises ``ValueError`` on a repeated id, since a
    conversation counted twice would bias the sample.
    """
    raise NotImplementedError


def interleave(
    orders: Mapping[Group, Sequence[str]], targets: Mapping[Group, int]
) -> list[tuple[Group, str]]:
    """Merge ranked groups so each advances at the same share of its target.

    The next item comes from the group with the smallest share done (taken so far divided by its
    target), ties in the order of ``orders``. A group stops at its target. The result has
    ``sum(targets.values())`` items, each paired with its group. Raises ``ValueError`` if the two
    mappings have different groups, a target is below 1, or a group has fewer ids than its target;
    the message names the group.
    """
    raise NotImplementedError


def evaluation_order(conversations: Iterable[Conversation]) -> list[tuple[Group, str]]:
    """The whole decision-77 order, from the test and validation conversations.

    Each conversation goes to a group by its split and label: test positives, test negatives,
    validation negatives. Validation positives belong to no group and are skipped. Each group is
    ranked with its own salt and the groups are merged with ``TARGETS``, in ``Group``'s order.

    Raises ``ValueError`` on a train conversation (it should never reach an evaluation), on an id
    that appears twice anywhere in the input (in one group or across two, which ``realized`` could
    not tell apart), when there are no test positives, and when a negative group has fewer
    conversations than its target.
    """
    raise NotImplementedError


def realized(order: Sequence[tuple[Group, str]], done: Set[str]) -> list[tuple[Group, str]]:
    """The part of ``order`` a run finished, which is what gets reported.

    ``done`` holds the ids the run has saved results for. They must be exactly the first
    ``len(done)`` items of ``order``; otherwise the run did not follow the order and its subset is
    not a random sample, so this raises ``ValueError``, as it does for an id not in ``order``.
    """
    raise NotImplementedError
