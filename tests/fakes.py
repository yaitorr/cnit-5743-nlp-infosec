"""Fakes that satisfy the project's protocols without inheriting from them.

An in-memory loader for the DatasetLoader contract: if it passes the contract tests, a PANC or
CONDA loader can too, since the contract does not depend on anything PAN-2012-specific. And fake
detectors for the harness, some honest and some wrong on purpose.
"""

from collections.abc import Iterator, Sequence
from itertools import accumulate

from grooming_eval.data import Conversation, Message, Split


class InMemoryLoader:
    name = "in-memory"

    def __init__(self, by_split: dict[Split, list[Conversation]]) -> None:
        self._by_split = by_split

    def conversations(self, split: Split) -> Iterator[Conversation]:
        if split not in (Split.TRAIN, Split.TEST):
            raise ValueError(f"loaders serve only train and test, not {split.value}")
        return iter(self._by_split.get(split, []))


def make_conversation(
    cid: str,
    split: Split,
    texts: list[str],
    *,
    label: bool = False,
    authors: tuple[str, ...] = ("a", "b"),
    suspicious: frozenset[int] | None = None,
) -> Conversation:
    messages = tuple(
        Message(index=i, line=i, author=authors[(i - 1) % len(authors)], text=text)
        for i, text in enumerate(texts, start=1)
    )
    return Conversation(id=cid, split=split, messages=messages, label=label, suspicious=suspicious)


def make_messages(texts: list[str], authors: tuple[str, ...] = ("a", "b")) -> tuple[Message, ...]:
    """The messages of a synthetic conversation, for code that takes messages only (detectors)."""
    return make_conversation("c", Split.TEST, texts, authors=authors).messages


def sample_loader() -> InMemoryLoader:
    return InMemoryLoader(
        {
            Split.TRAIN: [
                make_conversation("m-1", Split.TRAIN, ["x"] * 7, label=True),
                make_conversation("m-2", Split.TRAIN, ["y"] * 2),
            ],
            Split.TEST: [
                make_conversation("m-3", Split.TEST, ["z"] * 3, suspicious=frozenset({2})),
            ],
        }
    )


# --- Detectors -----------------------------------------------------------------------------------
# Fakes shared by more than one test module. Each satisfies the Detector protocol without importing
# it. The flag points are known by construction: the score after message i counts the marked
# messages so far. Fakes used by one module only live in that module.


class MarkerDetector:
    """Honest: the score after message i is how many of messages 1..i contain ``marker``."""

    def __init__(self, marker: str = "flag") -> None:
        self.marker = marker
        self.name = f"marker-{marker}"

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        return list(accumulate(float(self.marker in m.text) for m in messages))


class PeekingDetector(MarkerDetector):
    """Wrong on purpose: the score after message i also counts message i + 1 (look-ahead)."""

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        honest = super().prefix_scores(messages)
        return [*honest[1:], honest[-1]] if honest else []


class LengthNormalisedDetector(MarkerDetector):
    """Wrong on purpose: divides by the whole conversation's length, known only at its end.

    A subtler look-ahead than peeking: every score depends on how many messages follow.
    """

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        return [s / len(messages) for s in super().prefix_scores(messages)]


class SignFlippedDetector(MarkerDetector):
    """Wrong on purpose: lower means more suspicious. Structurally valid, behaviourally wrong."""

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        return [-s for s in super().prefix_scores(messages)]
