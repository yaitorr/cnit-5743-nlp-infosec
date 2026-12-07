"""d1-omni-600M behind the ``Detector`` interface: typed questions over every prefix.

d1 reads a whole state and answers named questions about it, so the score after message ``n``
comes from asking the questions over messages ``1..n`` rendered as one state. Unlike Sentinel, no
work carries over from one prefix to the next: a conversation of ``n`` messages is ``n`` states of
growing length, quadratic in tokens, sent ``batch_size`` at a time through ``system_one_batch``.
Every state is rendered before the first call (the length check needs them all), so without a
window the rendered text is quadratic in memory too.

What this module leaves to others: the questions (TASK-12), the rule that turns their answers into
one alert score (TASK-13), and how a prefix becomes d1's state (``render``; ``transcript`` is one
option). The wrapper only wires them together.

Two settings bound what d1 reads:

* ``window``: the state after message ``n`` holds only the last ``window`` messages, not the whole
  prefix. The default, ``None``, is the whole prefix, the context Sentinel aggregates over
  (decision-34). A window makes cost linear in conversation length instead of quadratic, keeps
  states short, and limits dilution: d1 judges the state as a whole, so one on-topic message in a
  long history scores low (docs/early-detection-harness.md). Choosing it belongs to TASK-13.
* ``max_state_tokens``: d1 cuts a state longer than its context on the right, which in a chat
  removes the newest messages, silently. Before any model call, the wrapper counts every state's
  tokens with d1's own tokenizer and raises if one is over the limit, so a too-long conversation
  fails loudly instead of being scored on a cut state (and before any model time is spent on it).

This module does not import torch or transformers: the caller loads the model.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from itertools import batched
from typing import Any

from grooming_eval.data import Message

Answers = Mapping[str, Mapping[str, Any]]  # d1's "answers": question name -> that answer's fields

CONTEXT_POSITIONS = 16_384  # d1's max_length (config.json at the pinned revision)
# Positions left for one question and its options. d1 gives the options at most
# max(96, min(24 x options + 32, 8,192)) tokens, so a yes/no question takes under 200 positions
# and a 10-level score under 600; 1,024 leaves room for that and for d1's escaping of the state.
QUESTION_ROOM = 1_024
DEFAULT_MAX_STATE_TOKENS = CONTEXT_POSITIONS - QUESTION_ROOM


class D1Detector:
    """Scores every prefix of a conversation by asking d1 ``questions`` over it.

    ``render`` turns the messages of one state (the prefix ``1..n``, or its last ``window``
    messages) into d1's state: a string or any JSON value.
    ``combine`` turns one state's answers into the alert score, higher meaning more suspicious.
    ``batch_size`` is how many prefixes go into one ``system_one_batch`` call; batching changes
    padding, which moves answers by up to 7e-6 on CPU float32 and 6.5e-3 on MPS float16
    (docs/d1-environment.md), so fix and record it for a run. ``window`` and ``max_state_tokens``
    are described in the module docstring; ``max_state_tokens=None`` turns the length check off.
    """

    def __init__(
        self,
        model,
        *,
        questions: Mapping[str, Mapping[str, Any]],
        combine: Callable[[Answers], float],
        render: Callable[[Sequence[Message]], Any],
        name: str,
        batch_size: int = 16,
        window: int | None = None,
        max_state_tokens: int | None = DEFAULT_MAX_STATE_TOKENS,
    ) -> None:
        if not questions:
            raise ValueError("d1 needs at least one question")
        if batch_size < 1:
            raise ValueError(f"batch_size must be at least 1, not {batch_size}")
        if window is not None and window < 1:
            raise ValueError(f"window must be at least 1 message, or None, not {window}")
        self.model = model
        self.questions = questions
        self.combine = combine
        self.render = render
        self.name = name
        self.batch_size = batch_size
        self.window = window
        self.max_state_tokens = max_state_tokens

    def prefix_scores(self, messages: Sequence[Message]) -> list[float]:
        """The alert score after every message: ``combine`` applied to ``prefix_answers``."""
        return [float(self.combine(answers)) for answers in self.prefix_answers(messages)]

    def prefix_answers(self, messages: Sequence[Message]) -> list[Answers]:
        """d1's answers to every question after every message (the expensive step).

        This is what a run can save (TASK-13 keeps the per-question probabilities): a different
        ``combine`` can then be applied without running d1 again.
        """
        # The state after message n is rendered from messages before n+1 only: no look-ahead.
        states = [self.render(messages[self._start(n) : n]) for n in range(1, len(messages) + 1)]
        if self.max_state_tokens is not None:
            self._check_lengths(states)
        answers = []
        for chunk in batched(states, self.batch_size):
            results = self.model.system_one_batch([(state, self.questions) for state in chunk])
            answers.extend(result["answers"] for result in results)
        return answers

    def _start(self, n: int) -> int:
        """Where the state after message n begins: 0, or n - window."""
        return 0 if self.window is None else max(0, n - self.window)

    def state_tokens(self, state: Any) -> int:
        """How many tokens d1 reads for ``state``, without the question and its delimiters.

        Counted as d1 counts a state: serialised (a string as is, anything else as JSON) and
        tokenised by its own tokenizer, without the special tokens it adds around the state. The
        serialisation mirrors ``serialize`` in the snapshot's ``prompt.py``; d1 also escapes
        ``<|name|>`` before tokenising, which this count skips (a few tokens at most). Re-check
        both when the d1 pin moves; a test checks the count against d1's own ``input_tokens``.
        """
        text = state if isinstance(state, str) else json.dumps(state, ensure_ascii=False)
        return len(self.model.tokenizer(text, add_special_tokens=False)["input_ids"])

    def _check_lengths(self, states: Sequence[Any]) -> None:
        """Raise if any state is longer than ``max_state_tokens``, before any model call."""
        for n, state in enumerate(states, start=1):
            tokens = self.state_tokens(state)
            if tokens > self.max_state_tokens:
                # Counts and positions only: the state is chat.
                raise ValueError(
                    f"{self.name}: the state after message {n} is {tokens} tokens, over "
                    f"max_state_tokens={self.max_state_tokens}; d1 would cut its newest messages. "
                    "Set a window, or raise the limit if the questions are short."
                )


def transcript(messages: Sequence[Message]) -> str:
    """One line per message, ``Speaker k: text``, speakers numbered in order of first appearance.

    Numbering keeps who-said-what, which the questions may need, without passing the dataset's
    author ids to the model: PAN-2012's are opaque hashes that carry nothing and cost tokens. With a
    window, numbering starts again in each state, so "Speaker 1" can be a different person in two
    states; d1 judges each state on its own, so only consistency within a state matters.
    """
    speakers: dict[str, int] = {}
    return "\n".join(
        f"Speaker {speakers.setdefault(m.author, len(speakers) + 1)}: {m.text}" for m in messages
    )
