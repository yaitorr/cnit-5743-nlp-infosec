"""The early-detection harness: how many messages into a conversation a detector first flags it.

Scoring and deciding are separate steps (decision-33):

1. ``score_conversations`` runs a detector once over a stream of conversations and keeps, per
   conversation, its id, split, label, whether it has two or more authors, and the score after
   each message. This is the slow step; its
   output is what a run saves (per-conversation outputs only under ``results/private/``).
2. ``first_flag`` turns one conversation's scores and a threshold into the index of the first
   message at which the score reaches the threshold, or ``None``. It is cheap, so a threshold can be
   chosen (TASK-11) or swept (TASK-10, TASK-17) without scoring again.

Positions are ``Message.index`` values: 1-based counts of non-empty messages, so "flagged at 7"
means "after seven messages had been seen" (decision-3).
"""

import math
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

from grooming_eval.data import Conversation, Split
from grooming_eval.detectors.base import Detector


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoredConversation:
    """One conversation's per-prefix scores, with what the metrics need and no chat text.

    ``scores[i - 1]`` is the detector's score after message ``i``. ``split`` travels with the scores
    so a threshold can be checked to come from held-out data: train conversations scored against
    an index built from train score too high (TASK-11). ``has_multiple_authors`` is TASK-10's slice
    flag; the message count, the other one, is ``len(scores)``.
    """

    id: str
    split: Split
    label: bool
    has_multiple_authors: bool
    scores: tuple[float, ...]


def score_conversations(
    detector: Detector, conversations: Iterable[Conversation]
) -> Iterator[ScoredConversation]:
    """Score each conversation with ``detector``, lazily, in input order.

    Only the messages reach the detector. Raises ``ValueError``, naming the conversation id, if the
    detector returns a different number of scores than there are messages, or a NaN score.
    """
    for conversation in conversations:
        n = len(conversation.messages)
        # float() turns NumPy scalars into built-in floats, so results do not depend on NumPy.
        scores = tuple(float(s) for s in detector.prefix_scores(conversation.messages))
        if len(scores) != n:
            raise ValueError(
                f"conversation {conversation.id}: {detector.name} returned {len(scores)} scores "
                f"for {n} messages"
            )
        if nan_at := nan_positions(scores):
            raise ValueError(
                f"conversation {conversation.id}: {detector.name} returned NaN after message(s) "
                f"{nan_at}"
            )
        yield ScoredConversation(
            id=conversation.id,
            split=conversation.split,
            label=conversation.label,
            has_multiple_authors=conversation.has_multiple_authors,
            scores=scores,
        )


def first_flag(scores: Sequence[float], threshold: float) -> int | None:
    """The 1-based index of the first score at or above ``threshold``, or ``None`` if none is.

    "At or above" is inclusive (a score equal to the threshold flags). The first crossing is final:
    a later drop below the threshold does not undo it. A NaN threshold or score raises
    ``ValueError``, since NaN compares false with everything and would read as "never flagged".
    """
    if math.isnan(threshold):
        raise ValueError("threshold is NaN")
    if nan_at := nan_positions(scores):
        raise ValueError(f"NaN score after message(s) {nan_at}")
    return next((i for i, s in enumerate(scores, start=1) if s >= threshold), None)


def nan_positions(scores: Iterable[float]) -> list[int]:
    """The 1-based positions of NaN scores.

    A value check: NaN is not equal to itself, so ``in`` or ``==`` would miss every NaN but the one
    object they were given.
    """
    return [i for i, s in enumerate(scores, start=1) if math.isnan(s)]
