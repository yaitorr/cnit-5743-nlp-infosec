"""Keeps chat content out of pytest's comparison output.

The repository is public and AGENTS.md forbids raw chat text in test output. ``field(repr=False)``
keeps text out of ``repr`` but not out of pytest's assertion diff, which drills into dataclass
fields. ``explain`` replaces that explanation for our record types, so a failing comparison
reports *that* two records differ, never *what* the text was.

Redaction is the default everywhere. CI never holds real data, so the risk is local: real chat on
this machine ending up in a pasted log, a PR description, or an AI assistant's session. A person
debugging in their own terminal can opt out explicitly:

    GROOMING_SHOW_CHAT=1 uv run pytest ...

Coding agents must not set it.
"""

from grooming_eval.data import Conversation, Message
from grooming_eval.data.validation import CarveOut
from grooming_eval.sentinel_run import IndexTexts
from grooming_eval.show_chat import show_chat

CHAT_TYPES = (Message, Conversation, CarveOut, IndexTexts)
"""Record types that hold chat text or authors, directly or through the records they contain."""

REDACTED = "<chat content redacted; GROOMING_SHOW_CHAT=1 shows it, for people at a terminal only>"


def explain(op: str, left: object, right: object) -> list[str] | None:
    if show_chat():
        return None
    if op == "==" and isinstance(left, CHAT_TYPES) and type(left) is type(right):
        return [f"{type(left).__name__} == {type(right).__name__}: records differ", REDACTED]
    return None
