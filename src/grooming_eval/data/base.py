"""The dataset contract: what every loader (PAN-2012, later PANC and CONDA) must provide.

The harness, metrics and detectors depend only on this module, never on a particular corpus.

Two rules are built into the shape of the contract rather than left to convention:

* **Train/test separation.** A loader hands out conversations one split at a time
  (``conversations(Split.TRAIN)``); nothing returns both. Every ``Conversation`` also
  carries its split, so code that builds an index can wrap its input in ``only`` and fail
  loudly if a test conversation ever reaches it.
* **Position is counted in non-empty messages.** ``Message.index`` is 1-based among the
  messages a loader kept, so a metric can treat ``index`` as "messages seen so far".
  ``Message.line`` is the message's position in the source (PAN-2012: its line number in the
  file; CONDA: its row ``Id``). Together with the
  conversation ``id`` it addresses the raw message for troubleshooting, and a gap in a
  conversation's ``line`` sequence may be a message dropped as blank.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import pairwise
from typing import Protocol

# VTPAN-style conditions (TASK-2): exposed as flags on each conversation, never as deletions.
MIN_MESSAGES = 6
MIN_AUTHORS = 2


class Split(StrEnum):
    """Which part of a corpus a conversation belongs to.

    Loaders emit only ``TRAIN`` and ``TEST``, usually the corpus's own division; a corpus used only
    for evaluation, such as CONDA, may be served whole as ``TEST``. ``VALIDATION`` is
    never emitted by a loader: ``validation.carve_out`` (TASK-11, decision-72) carves it out of
    train by author group and re-tags those conversations, so ``only(Split.TRAIN, ...)`` rejects
    them when an index is built and a threshold fixed on them cannot be scored on data the
    index holds.
    Detectors never see this tag; it is for the harness and the guard.
    """

    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"


@dataclass(frozen=True, slots=True, kw_only=True)
class Message:
    """One non-empty message, with cleaned text.

    Keyword-only, because ``author`` and ``text`` are both ``str`` and a positional swap
    would silently corrupt the author flags and the text a detector reads.

    ``author`` and ``text`` are excluded from ``repr`` so a log line or a failing assertion
    cannot print chat content (AGENTS.md: the repository is public). pytest's own
    comparison diff ignores ``repr``; ``tests/conftest.py`` redacts that path.
    """

    index: int  # 1-based position among kept (non-empty) messages
    line: int  # source position (PAN-2012: line number; CONDA: row Id); address into the raw data
    author: str = field(repr=False)
    text: str = field(repr=False)

    def __post_init__(self) -> None:
        # Emptiness is defined here, not by each loader or cleaner: a message that is blank
        # after cleaning is never kept, so `index` means the same thing for every dataset.
        # A loader's own filter must use the same rule (`not text.strip()`).
        if not self.text.strip():
            raise ValueError(f"message {self.index} (line {self.line}) has no text")


@dataclass(frozen=True, slots=True, kw_only=True)
class Conversation:
    """An ordered chat with its labels and the split it belongs to.

    ``label`` is the conversation-level truth (True = positive). ``suspicious`` holds the
    ``Message.index`` values a dataset's annotators flagged, or ``None`` when the dataset
    has no message-level labels. It means "judged suspicious", not "everything else is
    benign": PAN-2012's labels are partial, so absence from the set says nothing.
    """

    id: str
    split: Split
    messages: tuple[Message, ...]
    label: bool
    suspicious: frozenset[int] | None = None

    def __post_init__(self) -> None:
        # Metrics read `index` as "messages seen", so a loader that breaks the numbering
        # must fail here, not skew a result later.
        # The id is in every message so one bad conversation among ~220k can be found.
        if any(m.index != i for i, m in enumerate(self.messages, start=1)):
            raise ValueError(f"conversation {self.id}: message indices must run 1..n in order")
        if any(a.line >= b.line for a, b in pairwise(self.messages)):
            raise ValueError(f"conversation {self.id}: message lines must be strictly increasing")
        n = len(self.messages)
        if self.suspicious is not None and not all(1 <= i <= n for i in self.suspicious):
            raise ValueError(f"conversation {self.id}: suspicious index outside 1..{n}")

    @property
    def has_min_messages(self) -> bool:
        return len(self.messages) >= MIN_MESSAGES

    @property
    def has_multiple_authors(self) -> bool:
        return len({m.author for m in self.messages}) >= MIN_AUTHORS


class DatasetLoader(Protocol):
    """Structural interface: a dataset needs these members and nothing else.

    A Protocol rather than a base class, so PANC and CONDA loaders need not import or
    subclass anything from here to be accepted by the harness.
    """

    @property
    def name(self) -> str: ...

    def conversations(self, split: Split) -> Iterator[Conversation]:
        """Stream the conversations of one split, in a deterministic order.

        A conversation's ``split`` is the requested split, and ids are unique within the
        dataset. A split the loader does not serve raises ``ValueError`` at this call, not
        on the first ``next()``; a missing file raises ``FileNotFoundError`` there, and other
        problems with the dataset's files ``ValueError``. Loaders serve only ``TRAIN`` and
        ``TEST``. An empty split is allowed, but a loader whose ``TRAIN`` is empty is for
        evaluation only: ``splits.evaluation_split`` refuses it.
        """
        ...


class HasSplit(Protocol):
    """Anything tagged with a split: a ``Conversation``, or a scored record built from one."""

    @property
    def split(self) -> Split: ...


def only[T: HasSplit](split: Split, conversations: Iterable[T]) -> Iterator[T]:
    """Pass records through, raising the moment one belongs to another split.

    Works on any ``HasSplit`` record, so choosing a threshold on scored records uses the same guard.

    Wrap the input of anything that learns from data (building an index, choosing a
    threshold) in ``only(Split.TRAIN, ...)``. It checks as the stream is consumed, so
    nothing is buffered. It cannot detect near-duplicate chats that sit in different splits.
    """
    for conversation in conversations:
        if conversation.split is not split:
            raise ValueError(
                f"expected only {split.value} conversations, got {conversation.split.value}"
            )
        yield conversation
