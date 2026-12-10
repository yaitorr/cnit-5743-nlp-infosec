"""The shared PAN-2012 evaluation subset that d1 and Sentinel are compared on (decision-77).

d1 cannot score the whole test split before the deadline, so it scores every test positive plus
samples of test and validation negatives, in a fixed order, until the clock stops it. Sentinel's
comparison rows use the conversations d1 finished (decision-78).

The order is the design. Each group is ranked by ``hash_order``, the project's one salted hash
rule (decision-80), so any first k of a group are a uniform random sample of it, whatever k turns
out to be. The groups are then merged so they advance at the same share of their targets, so a run
stopped at any point leaves every group equally far along. Nothing here reads a score: where a run
stops can only depend on the clock.

Everything is pure: the same ids give the same order on any machine, in any input order. The
module reads only ids, splits and labels, never message text.
"""

import hashlib
from collections.abc import Iterable, Mapping, Sequence, Set
from enum import StrEnum
from fractions import Fraction
from itertools import pairwise
from types import MappingProxyType
from typing import Final

from grooming_eval.data.base import Conversation, Split
from grooming_eval.data.hash_order import hash_order

SUBSET_VERSION: Final = "pan2012-eval-subset-v1"
"""Part of every salt. A different sample needs a new version and a new decision."""

PREFIX_CAP: Final = 50
"""Only prefixes 1 to 50 are scored in the comparison, for both detectors (decision-77, item 5)."""

FLOOR: Final = 3_650
"""Fewest negatives in each negative group before anything is reported (decision-77, item 4).

Nothing here enforces it: below it, TASK-36 replans the run before any result is read."""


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
    if orders.keys() != targets.keys():
        raise ValueError(f"orders cover {sorted(orders)}, targets cover {sorted(targets)}")
    for group, target in targets.items():
        if target < 1:
            raise ValueError(f"{group}: target {target} is below 1")
        if len(orders[group]) < target:
            raise ValueError(f"{group}: {len(orders[group])} ids for a target of {target}")
    taken = dict.fromkeys(orders, 0)
    merged: list[tuple[Group, str]] = []
    for _ in range(sum(targets.values())):
        # Exact fractions, so equal shares tie exactly. min() keeps the first of equals, and the
        # candidates come in the order of `orders`, which is what breaks ties.
        group = min(
            (g for g in orders if taken[g] < targets[g]),
            key=lambda g: Fraction(taken[g], targets[g]),
        )
        merged.append((group, orders[group][taken[group]]))
        taken[group] += 1
    return merged


def group_of(conversation: Conversation) -> Group | None:
    """The group a conversation belongs to, by its split and label: test positives, test
    negatives or validation negatives. Validation positives belong to none (thresholds are set on
    negatives only), so this returns ``None`` for them.

    Raises ``ValueError`` on a train conversation, which should never reach an evaluation, and on
    a label that is not a bool.
    """
    match conversation.split, conversation.label:
        case Split.TEST, True:
            return Group.TEST_POSITIVES
        case Split.TEST, False:
            return Group.TEST_NEGATIVES
        case Split.VALIDATION, False:
            return Group.VALIDATION_NEGATIVES
        case Split.VALIDATION, True:
            return None
        case Split.TRAIN, _:
            raise ValueError(f"conversation {conversation.id}: train is never evaluated")
        case _:  # a label that is not a bool, which `case ..., True` would not match
            raise ValueError(
                f"conversation {conversation.id}: unexpected split {conversation.split!r} "
                f"or label {conversation.label!r}"
            )


def evaluation_order(conversations: Iterable[Conversation]) -> list[tuple[Group, str]]:
    """The whole decision-77 order, from the test and validation conversations.

    Each conversation goes to its group (``group_of``), validation positives to none. Each group
    is ranked with its own salt and the groups are merged with ``TARGETS``, in ``Group``'s order.

    Raises ``ValueError`` where ``group_of`` does, on an id that appears twice anywhere in the
    input (in one group or across two, which ``realized`` could not tell apart), when there are no
    test positives, and when a negative group has fewer conversations than its target.
    """
    ids: dict[Group, list[str]] = {group: [] for group in Group}
    seen: set[str] = set()
    for conversation in conversations:
        if conversation.id in seen:
            raise ValueError(f"conversation {conversation.id} appears twice")
        seen.add(conversation.id)
        if (group := group_of(conversation)) is not None:
            ids[group].append(conversation.id)
    if not ids[Group.TEST_POSITIVES]:
        raise ValueError(f"{Group.TEST_POSITIVES}: no conversations")
    targets = {g: len(ids[g]) if target is None else target for g, target in TARGETS.items()}
    return interleave({g: hash_order(g.salt, ids[g]) for g in Group}, targets)


def ids_sha256(ids: Iterable[str]) -> str:
    """One token that says which conversations a group's rows were computed on (decision-114).

    The lowercase hex SHA-256 over the ids sorted by code point (Python's ``sorted``), each
    UTF-8-encoded and followed by a NUL byte, so the input order does not matter and no id can run
    into the next. Two detectors' sweeps of the same group give the same token exactly when they
    cover the same conversations; a run hashes its realized ids (decision-122). For a group of
    thousands no id can be read back from it; for a group of one or two, an id could be guessed
    and checked, which is why it covers whole groups.
    Raises ``ValueError`` on an id given twice, which would hide a double count, and on an id
    holding a NUL byte, which could run into the next (``["a\\0b"]`` against ``["a", "b"]``).
    """
    ordered = sorted(ids)
    if (repeated := next((a for a, b in pairwise(ordered) if a == b), None)) is not None:
        raise ValueError(f"id {repeated!r} given twice")
    if (held := next((i for i in ordered if "\0" in i), None)) is not None:
        raise ValueError(f"id {held!r} holds a NUL byte, the separator")
    digest = hashlib.sha256()
    for cid in ordered:
        digest.update(cid.encode("utf-8") + b"\0")
    return digest.hexdigest()


def realized(order: Sequence[tuple[Group, str]], done: Set[str]) -> list[tuple[Group, str]]:
    """The part of ``order`` a run finished, which is what gets reported.

    ``done`` holds the ids the run has saved results for. They must be exactly the first
    ``len(done)`` items of ``order``; otherwise the run did not follow the order and its subset is
    not a random sample, so this raises ``ValueError``, as it does for an id not in ``order``.
    """
    done_ids = set(done)  # a list with a repeat must not inflate the count, nor make `in` slow
    if unknown := done_ids.difference(cid for _, cid in order):
        raise ValueError(f"ids not in the order: {sorted(unknown)[:5]}")
    finished = order[: len(done_ids)]
    if missing := [cid for _, cid in finished if cid not in done_ids]:
        raise ValueError(
            f"{len(missing)} of the first {len(done_ids)} ids in the order are not done, "
            f"first {missing[0]}"
        )
    return list(finished)
