"""The detector contract: what the harness asks of every detector (Sentinel, d1, a test fake).

A detector is given a conversation's messages and returns its score after each one: entry ``i - 1``
is the score after messages ``1..i``. The harness stores those scores once and applies thresholds
afterwards, so a threshold can be chosen or swept without running a model again (decision-33).

Two rules come with that shape:

* **No look-ahead.** A detector receives the whole conversation, so nothing in the shape stops the
  score after message ``i`` from using message ``i + 1``. It must not: a detector that reads ahead
  would flag earlier than it could in deployment, which is the one bias this project cannot
  afford. The rule is enforced by a prefix-consistency test applied to every detector.
* **Messages only.** A detector sees ``Message`` records, never the ``Conversation``, so it cannot
  read the label, the split or the annotators' ``suspicious`` set.
"""

from collections.abc import Sequence
from typing import Protocol

from grooming_eval.data import Message


class Detector(Protocol):
    """Structural interface, like ``DatasetLoader``: wrappers need not import or subclass it."""

    @property
    def name(self) -> str:
        """A short label for results, e.g. ``"sentinel-skewness"``."""
        ...

    def prefix_scores(self, messages: Sequence[Message]) -> Sequence[float]:
        """Score every prefix of ``messages``: one score per message, higher is more suspicious.

        Entry ``i - 1`` is the score after messages ``1..i`` and depends on those messages only.
        The result has exactly ``len(messages)`` entries (none for an empty conversation). Scores
        may be infinite but never NaN: a NaN compares false with every threshold, so it would turn
        "cannot score" into a silent "not flagged".
        """
        ...
